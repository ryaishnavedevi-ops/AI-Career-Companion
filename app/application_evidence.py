import hashlib
import re

from app.application_schema import (
    ApplicationEvidence,
    ApplicationEvidenceReport,
    ApplicationKeyword,
)

from app.skill_vocabulary import extract_skills


RESUME_SECTIONS = (
    "skills",
    "education",
    "experience",
    "projects",
    "certifications",
    "awards",
    "languages",
)


def normalize_text(value):
    if not isinstance(value, str):
        return ""

    return " ".join(value.split())


def unique_texts(values):
    if not isinstance(values, (list, tuple)):
        return []

    result = []
    seen = set()

    for value in values:
        text = normalize_text(value)

        if not text:
            continue

        key = text.casefold()

        if key not in seen:
            seen.add(key)
            result.append(text)

    return result


def validate_inputs(profile, extracted_data, job):
    for name, value in (
        ("profile", profile),
        ("extracted_data", extracted_data),
        ("job", job),
    ):
        if not isinstance(value, dict):
            raise ValueError(
                f"{name} must be a dictionary."
            )

    for field in ("candidate_id", "resume_id"):
        if not normalize_text(profile.get(field)):
            raise ValueError(
                f"Missing profile field: {field}"
            )

    if not normalize_text(job.get("job_id")):
        raise ValueError("Missing job_id.")

    for section in RESUME_SECTIONS:
        values = extracted_data.get(section, [])

        if not isinstance(values, list):
            raise ValueError(
                f"Invalid resume section: {section}"
            )

        if any(
            not isinstance(value, str)
            for value in values
        ):
            raise ValueError(
                f"Invalid resume statement in {section}"
            )


def build_evidence_id(section, text):
    source = (
        f"{section}|{normalize_text(text).casefold()}"
    )

    digest = hashlib.sha256(
        source.encode("utf-8")
    ).hexdigest()[:24]

    return f"evidence_{digest}"


def collect_job_keywords(job):
    required = unique_texts(
        job.get("required_skills", [])
    )

    required_keys = {
        skill.casefold()
        for skill in required
    }

    preferred = [
        skill
        for skill in unique_texts(
            job.get("preferred_skills", [])
        )
        if skill.casefold() not in required_keys
    ]

    return required, preferred


def keyword_is_present(keyword, text):
    keyword = normalize_text(keyword)
    text = normalize_text(text)

    if not keyword or not text:
        return False

    recognized_skills = {
        skill.casefold()
        for skill in extract_skills(text)
    }

    if keyword.casefold() in recognized_skills:
        return True

    pattern = (
        r"(?<![\w+#])"
        + re.escape(keyword)
        + r"(?![\w+#])"
    )

    return bool(
        re.search(
            pattern,
            text,
            flags=re.IGNORECASE,
        )
    )


def has_uncertain_skill_context(text):
    """
    Conservatively identify statements that may
    describe missing or aspirational skills.
    """

    pattern = (
        r"\b(?:"
        r"no experience"
        r"|not familiar"
        r"|not proficient"
        r"|lack experience"
        r"|lack knowledge"
        r"|currently learning"
        r"|planning to learn"
        r"|interested in learning"
        r"|want to learn"
        r"|not yet"
        r"|in progress"
        r")\b"
    )

    return bool(
        re.search(
            pattern,
            text,
            flags=re.IGNORECASE,
        )
    )


def collect_matching_keywords(text, keywords):
    if has_uncertain_skill_context(text):
        return []

    return [
        keyword
        for keyword in keywords
        if keyword_is_present(keyword, text)
    ]


def calculate_relevance(
    required_matches,
    preferred_matches,
):
    return (
        3 * len(required_matches)
        + len(preferred_matches)
    )


def create_evidence(
    section,
    text,
    required_keywords,
    preferred_keywords,
):
    text = normalize_text(text)

    if not text:
        raise ValueError(
            "Evidence text cannot be empty."
        )

    required_matches = collect_matching_keywords(
        text,
        required_keywords,
    )

    preferred_matches = collect_matching_keywords(
        text,
        preferred_keywords,
    )

    return ApplicationEvidence(
        evidence_id=build_evidence_id(
            section,
            text,
        ),
        section=section,
        text=text,
        matched_required_skills=required_matches,
        matched_preferred_skills=preferred_matches,
        relevance_score=calculate_relevance(
            required_matches,
            preferred_matches,
        ),
    )


def collect_resume_evidence(
    profile,
    extracted_data,
    required_keywords,
    preferred_keywords,
):
    evidence = []

    for section in RESUME_SECTIONS:
        statements = unique_texts(
            extracted_data.get(section, [])
        )

        for statement in statements:
            evidence.append(
                create_evidence(
                    section,
                    statement,
                    required_keywords,
                    preferred_keywords,
                )
            )

    summary = normalize_text(
        profile.get("professional_summary")
    )

    if summary:
        evidence.append(
            create_evidence(
                "professional_summary",
                summary,
                required_keywords,
                preferred_keywords,
            )
        )

    return evidence


def build_keyword_report(
    required_keywords,
    preferred_keywords,
    evidence,
):
    results = []

    for level, keywords in (
        ("required", required_keywords),
        ("preferred", preferred_keywords),
    ):
        for keyword in keywords:
            evidence_ids = []

            for item in evidence:
                matches = (
                    item.matched_required_skills
                    if level == "required"
                    else item.matched_preferred_skills
                )

                if keyword.casefold() in {
                    match.casefold()
                    for match in matches
                }:
                    evidence_ids.append(
                        item.evidence_id
                    )

            results.append(
                ApplicationKeyword(
                    keyword=keyword,
                    requirement_level=level,
                    supported=bool(evidence_ids),
                    evidence_ids=evidence_ids,
                )
            )

    return results


def select_application_evidence(
    profile,
    extracted_data,
    job,
):
    validate_inputs(
        profile,
        extracted_data,
        job,
    )

    required, preferred = collect_job_keywords(job)

    evidence = collect_resume_evidence(
        profile,
        extracted_data,
        required,
        preferred,
    )

    # Prioritize relevance without discarding
    # unrelated resume facts.
    evidence = sorted(
        evidence,
        key=lambda item: -item.relevance_score,
    )

    keywords = build_keyword_report(
        required,
        preferred,
        evidence,
    )

    supported = [
        item.keyword
        for item in keywords
        if item.supported
    ]

    unsupported = [
        item.keyword
        for item in keywords
        if not item.supported
    ]

    return ApplicationEvidenceReport(
        candidate_id=profile["candidate_id"],
        resume_id=profile["resume_id"],
        job_id=job["job_id"],
        evidence=evidence,
        keywords=keywords,
        supported_keywords=supported,
        unsupported_keywords=unsupported,
        limitations=[
            "Evidence is derived from extracted resume "
            "statements and the student-provided summary.",

            "Keyword support indicates documented mentions, "
            "not independently verified proficiency.",

            "Inferred profile skills are not automatically "
            "promoted to resume claims.",

            "Unsupported keywords must not be inserted "
            "as existing student qualifications.",

            "Uncertain or aspirational skill statements "
            "require student review.",

            "All generated application materials require "
            "student review before submission.",
        ],
    )