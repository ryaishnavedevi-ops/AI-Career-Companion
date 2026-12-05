
import hashlib
import re
from copy import deepcopy

from app.application_evidence import (
    normalize_text,
    unique_texts,
)

from app.interview_schema import InterviewEvidence

from app.skill_gap_agent import analyze_skill_gaps

from app.skill_gap_schema import SkillGapResponse


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

PRIORITY_ORDER = {
    "high": 0,
    "medium": 1,
    "low": 2,
}

GAP_PRIORITY_MAP = {
    "critical": "high",
    "high": "high",
    "medium": "medium",
    "low": "low",
}

RESUME_SECTIONS = (
    "skills",
    "education",
    "experience",
    "projects",
    "certifications",
    "awards",
    "languages",
)


# ---------------------------------------------------------
# Input validation
# ---------------------------------------------------------

def validate_context_inputs(profile, extracted_data, job):
    """Validate the primary interview preparation inputs."""

    if not isinstance(profile, dict):
        raise ValueError("Profile must be a dictionary.")

    if not isinstance(extracted_data, dict):
        raise ValueError(
            "Extracted resume data must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError("Job must be a dictionary.")

    for field in ("candidate_id", "resume_id"):
        if not normalize_text(profile.get(field)):
            raise ValueError(
                f"Profile must contain a valid {field}."
            )

    for field in ("job_id", "company"):
        if not normalize_text(job.get(field)):
            raise ValueError(
                f"Job must contain a valid {field}."
            )

    if not (
        normalize_text(job.get("job_title"))
        or normalize_text(job.get("title"))
    ):
        raise ValueError("Job must contain a valid title.")

    for section in RESUME_SECTIONS:
        values = extracted_data.get(section, [])

        if not isinstance(values, list):
            raise ValueError(
                f"Resume section {section} must be a list."
            )

        if any(not isinstance(value, str) for value in values):
            raise ValueError(
                f"Resume section {section} must contain strings."
            )


# ---------------------------------------------------------
# Evidence management
# ---------------------------------------------------------

def build_interview_evidence_id(
    source,
    text,
    reference=None,
):
    """Generate a stable identifier for supporting evidence."""

    payload = "|".join([
        source,
        normalize_text(text).casefold(),
        normalize_text(reference).casefold(),
    ])

    digest = hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()[:24]

    return f"interview_evidence_{digest}"


def add_evidence(
    evidence_store,
    source,
    text,
    reference=None,
):
    """Add normalized evidence without duplicate records."""

    text = normalize_text(text)
    reference = normalize_text(reference) or None

    if not text:
        return None

    evidence_id = build_interview_evidence_id(
        source,
        text,
        reference,
    )

    if evidence_id not in evidence_store:
        evidence_store[evidence_id] = InterviewEvidence(
            evidence_id=evidence_id,
            source=source,
            text=text,
            reference=reference,
        )

    return evidence_id


# ---------------------------------------------------------
# Student skill context
# ---------------------------------------------------------

def collect_student_skills(profile, evidence_store):
    """Collect skills without assuming verified proficiency."""

    explicit_skills = {
        skill.casefold()
        for skill in unique_texts(
            profile.get("explicit_skills", [])
        )
    }

    evidence_lookup = {}

    for record in profile.get("skill_evidence", []):
        if not isinstance(record, dict):
            continue

        skill = normalize_text(record.get("skill"))

        if skill:
            evidence_lookup.setdefault(
                skill.casefold(),
                [],
            ).extend(record.get("sources") or [])

    student_skills = []

    for skill in unique_texts(profile.get("skills", [])):
        key = skill.casefold()

        sources = evidence_lookup.get(key, [])

        evidence_ids = []

        for source in sources:
            if not isinstance(source, dict):
                continue

            source_name = normalize_text(
                source.get("source")
            )

            detail = normalize_text(
                source.get("detail")
            )

            evidence_id = add_evidence(
                evidence_store,
                "student_profile",
                f"{skill}: {source_name} - {detail}",
                "skill_evidence",
            )

            if evidence_id:
                evidence_ids.append(evidence_id)

        if not evidence_ids:
            evidence_id = add_evidence(
                evidence_store,
                "student_profile",
                f"Profile lists {skill}.",
                "skills",
            )

            evidence_ids.append(evidence_id)

        student_skills.append({
            "skill": skill,
            "explicitly_listed": key in explicit_skills,
            "practical_support": any(isinstance(s, dict) and s.get("source") in {"project_technology", "project_description", "experience"} and s.get("detail") for s in sources),
            "evidence_ids": list(
                dict.fromkeys(evidence_ids)
            ),
        })

    return student_skills


# ---------------------------------------------------------
# Student project context
# ---------------------------------------------------------

def collect_student_projects(profile, evidence_store):
    """Collect documented project information."""

    projects = []

    for project in profile.get("projects", []):
        if not isinstance(project, dict):
            continue

        title = normalize_text(project.get("title"))

        if not title:
            continue

        technologies = project.get("technologies") or []
        descriptions = project.get("description") or []

        if isinstance(technologies, str):
            technologies = [technologies]

        if isinstance(descriptions, str):
            descriptions = [descriptions]

        technologies = unique_texts(technologies)
        descriptions = unique_texts(descriptions)

        evidence_ids = []

        title_id = add_evidence(
            evidence_store,
            "student_profile",
            title,
            "project_title",
        )

        evidence_ids.append(title_id)

        for technology in technologies:
            evidence_id = add_evidence(
                evidence_store,
                "student_profile",
                f"{title}: {technology}",
                "project_technology",
            )

            evidence_ids.append(evidence_id)

        for description in descriptions:
            evidence_id = add_evidence(
                evidence_store,
                "student_profile",
                f"{title}: {description}",
                "project_description",
            )

            evidence_ids.append(evidence_id)

        projects.append({
            "title": title,
            "technologies": technologies,
            "description": descriptions,
            "evidence_ids": list(
                dict.fromkeys(evidence_ids)
            ),
        })

    return projects


# ---------------------------------------------------------
# Student experience context
# ---------------------------------------------------------

def collect_student_experience(profile, evidence_store):
    """Collect documented roles and responsibilities."""

    experiences = []

    for experience in profile.get("experience", []):
        if not isinstance(experience, dict):
            continue

        company = normalize_text(
            experience.get("company")
        )

        role = normalize_text(
            experience.get("role")
        )

        responsibilities = (
            experience.get("responsibilities") or []
        )

        if isinstance(responsibilities, str):
            responsibilities = [responsibilities]

        responsibilities = unique_texts(
            responsibilities
        )

        if not company and not role and not responsibilities:
            continue

        label = " - ".join(
            value
            for value in (company, role)
            if value
        )

        evidence_ids = []

        if label:
            evidence_ids.append(
                add_evidence(
                    evidence_store,
                    "student_profile",
                    label,
                    "experience_role",
                )
            )

        for responsibility in responsibilities:
            text = (
                f"{label}: {responsibility}"
                if label
                else responsibility
            )

            evidence_ids.append(
                add_evidence(
                    evidence_store,
                    "student_profile",
                    text,
                    "experience_responsibility",
                )
            )

        experiences.append({
            "company": company,
            "role": role,
            "responsibilities": responsibilities,
            "evidence_ids": list(
                dict.fromkeys(evidence_ids)
            ),
        })

    return experiences


# ---------------------------------------------------------
# Raw resume evidence
# ---------------------------------------------------------

def collect_resume_context(
    profile,
    extracted_data,
    evidence_store,
):
    """Preserve original extracted resume statements."""

    resume_context = {}

    for section in RESUME_SECTIONS:
        records = []

        for text in unique_texts(
            extracted_data.get(section, [])
        ):
            evidence_id = add_evidence(
                evidence_store,
                "resume",
                text,
                section,
            )

            records.append({
                "text": text,
                "evidence_id": evidence_id,
            })

        resume_context[section] = records

    summary = normalize_text(
        profile.get("professional_summary")
    )

    resume_context["professional_summary"] = []

    if summary:
        evidence_id = add_evidence(
            evidence_store,
            "student_profile",
            summary,
            "professional_summary",
        )

        resume_context["professional_summary"].append({
            "text": summary,
            "evidence_id": evidence_id,
        })

    return resume_context


# ---------------------------------------------------------
# Job requirements
# ---------------------------------------------------------

def collect_job_context(job, evidence_store):
    """Collect relevant requirements and responsibilities."""

    job_context = {}

    for field in (
        "required_skills",
        "preferred_skills",
        "qualifications",
        "responsibilities",
        "education_requirements",
        "experience_requirements",
    ):
        values = job.get(field) or []

        if isinstance(values, str):
            values = [values]

        records = []

        source = (
            "job_responsibility"
            if field == "responsibilities"
            else "job_requirement"
        )

        for text in unique_texts(values):
            evidence_id = add_evidence(
                evidence_store,
                source,
                text,
                field,
            )

            records.append({
                "text": text,
                "evidence_id": evidence_id,
            })

        job_context[field] = records

    description = normalize_text(
        job.get("job_description")
    )

    job_context["job_description"] = description

    if description:
        job_context["description_evidence_id"] = (
            add_evidence(
                evidence_store,
                "job_requirement",
                description,
                "job_description",
            )
        )
    else:
        job_context["description_evidence_id"] = None

    return job_context


# ---------------------------------------------------------
# Skill gap context
# ---------------------------------------------------------

def collect_gap_context(gap_report, evidence_store):
    """Convert existing gaps into preparation priorities."""

    gaps = []

    for gap in gap_report.gaps:
        evidence_ids = []

        gap_text = (
            f"{gap.requirement}. "
            f"Evidence status: {gap.evidence_status}. "
            f"{gap.explanation}"
        )

        evidence_ids.append(
            add_evidence(
                evidence_store,
                "skill_gap",
                gap_text,
                gap.gap_id,
            )
        )

        for text in gap.job_evidence:
            evidence_id = add_evidence(
                evidence_store,
                "job_requirement",
                text,
                gap.gap_id,
            )

            if evidence_id:
                evidence_ids.append(evidence_id)

        gaps.append({
            "gap_id": gap.gap_id,
            "category": gap.category,
            "component": gap.component,
            "skill_type": gap.skill_type,
            "requirement": gap.requirement,
            "requirement_level": gap.requirement_level,
            "evidence_status": gap.evidence_status,
            "priority": GAP_PRIORITY_MAP[gap.priority],
            "original_priority": gap.priority,
            "alternative_options": list(
                gap.alternative_options
            ),
            "matched_options": list(
                gap.matched_options
            ),
            "explanation": gap.explanation,
            "role_importance": gap.role_importance,
            "unresolved_constraints": list(
                gap.unresolved_constraints
            ),
            "student_evidence": deepcopy(
                gap.student_evidence
            ),
            "recommendations": [
                recommendation.model_dump()
                for recommendation in gap.recommendations
            ],
            "evidence_ids": list(
                dict.fromkeys(evidence_ids)
            ),
        })

    return sorted(
        gaps,
        key=lambda item: PRIORITY_ORDER[
            item["priority"]
        ],
    )


# ---------------------------------------------------------
# Skill gap report validation
# ---------------------------------------------------------

def resolve_gap_report(
    profile,
    job,
    gap_report=None,
    reference_year=None,
):
    """Reuse a supplied report or execute the existing agent."""

    if gap_report is None:
        gap_report = analyze_skill_gaps(
            profile,
            job,
            reference_year=reference_year,
        )

    elif isinstance(gap_report, dict):
        gap_report = SkillGapResponse.model_validate(
            gap_report
        )

    if not isinstance(gap_report, SkillGapResponse):
        raise ValueError(
            "Invalid skill gap report."
        )

    expected_ids = (
        normalize_text(profile["candidate_id"]),
        normalize_text(profile["resume_id"]),
        normalize_text(job["job_id"]),
    )

    actual_ids = (
        gap_report.candidate_id,
        gap_report.resume_id,
        gap_report.job_id,
    )

    if actual_ids != expected_ids:
        raise ValueError(
            "Skill gap report does not match "
            "the selected student, resume and internship."
        )

    return gap_report


# ---------------------------------------------------------
# Technical preparation topics
# ---------------------------------------------------------

def collect_preparation_topics(
    job_context,
    gap_context,
    student_skills,
):
    """Build prioritized topics from job skills and skill gaps."""

    topics = {}

    def add_topic(
        topic,
        priority,
        reason,
        evidence_ids,
        evidence_status=None,
        alternatives=None,
    ):
        topic = normalize_text(topic)

        if not topic:
            return

        key = topic.casefold()

        if key not in topics:
            topics[key] = {
                "topic": topic,
                "priority": priority,
                "reasons": [],
                "evidence_ids": [],
                "evidence_status": evidence_status,
                "alternative_options": [],
            }

        record = topics[key]

        if (
            PRIORITY_ORDER[priority]
            < PRIORITY_ORDER[record["priority"]]
        ):
            record["priority"] = priority

        if reason not in record["reasons"]:
            record["reasons"].append(reason)

        record["evidence_ids"] = list(
            dict.fromkeys(
                record["evidence_ids"]
                + evidence_ids
            )
        )

        if evidence_status:
            record["evidence_status"] = evidence_status

        record["alternative_options"] = unique_texts(
            record["alternative_options"]
            + (alternatives or [])
        )

    alternative_members = {
        option.casefold()
        for gap in gap_context
        if len(gap["alternative_options"]) > 1
        for option in gap["alternative_options"]
    }

    for field, priority in (
        ("required_skills", "high"),
        ("preferred_skills", "medium"),
    ):
        for record in job_context[field]:
            topic = record["text"]

            if topic.casefold() in alternative_members:
                continue

            add_topic(
                topic,
                priority,
                f"Listed in internship {field}.",
                [record["evidence_id"]],
            )

    for gap in gap_context:
        if gap["component"] not in {
            "required_skills",
            "preferred_skills",
        }:
            continue

        add_topic(
            gap["requirement"],
            gap["priority"],
            gap["role_importance"],
            gap["evidence_ids"],
            evidence_status=gap["evidence_status"],
            alternatives=gap["alternative_options"],
        )

    # Handle explicitly worded alternatives even when no gap was emitted.
    # Restrict recognition to a complete, comma-separated skill list.
    for record in job_context["qualifications"]:
        match = re.search(
            r"(?:at least one or more|at least one|one or more) of the following:\s*(.+?)\s*[.;]?\s*$",
            record["text"], re.IGNORECASE,
        )
        if not match:
            continue
        options = unique_texts(re.split(r",\s*|\s+or\s+", match.group(1)))
        keys = [option.casefold() for option in options]
        if len(keys) < 2 or not all(key in topics for key in keys):
            continue
        # Do not collapse a group with separate reported skill gaps.
        if any(gap["component"] in {"required_skills", "preferred_skills"}
               and gap["requirement"].casefold() in keys for gap in gap_context):
            continue
        supported = {item["skill"].casefold() for item in student_skills}
        explicit = {item["skill"].casefold() for item in student_skills
                    if item["explicitly_listed"]}
        practical = {item["skill"].casefold() for item in student_skills if item.get("practical_support")}
        selected = min(keys, key=lambda key: (key not in practical, key not in explicit, key not in supported, keys.index(key)))
        members = [topics[key] for key in keys]
        priority = min((item["priority"] for item in members), key=PRIORITY_ORDER.get)
        ids = [record["evidence_id"]] + [eid for item in members for eid in item["evidence_ids"]]
        for key in keys:
            del topics[key]
        name = options[keys.index(selected)]
        add_topic(name, priority, "Selected option from an explicitly stated alternative skill group: " + ", ".join(options), ids)
        topics[selected]["selected_alternatives"] = options

    for skill in student_skills:
        key = skill["skill"].casefold()

        if key not in topics:
            continue

        add_topic(
            skill["skill"],
            topics[key]["priority"],
            "Relevant skill appears in the student profile.",
            skill["evidence_ids"],
        )

    return sorted(
        topics.values(),
        key=lambda item: (
            PRIORITY_ORDER[item["priority"]],
            item["topic"].casefold(),
        ),
    )


# ---------------------------------------------------------
# Complete interview context builder
# ---------------------------------------------------------

def build_interview_context(
    profile,
    extracted_data,
    job,
    gap_report=None,
    reference_year=None,
):
    """Build grounded context for interview preparation."""

    validate_context_inputs(
        profile,
        extracted_data,
        job,
    )

    gap_report = resolve_gap_report(
        profile,
        job,
        gap_report=gap_report,
        reference_year=reference_year,
    )

    evidence_store = {}

    student_skills = collect_student_skills(
        profile,
        evidence_store,
    )

    projects = collect_student_projects(
        profile,
        evidence_store,
    )

    experiences = collect_student_experience(
        profile,
        evidence_store,
    )

    resume_context = collect_resume_context(
        profile,
        extracted_data,
        evidence_store,
    )

    # Preserve unstructured evidence when format-specific
    # project or experience extraction is unavailable.
    unstructured_projects = (
        deepcopy(resume_context["projects"])
        if not projects
        else []
    )

    unstructured_experience = (
        deepcopy(resume_context["experience"])
        if not experiences
        else []
    )

    job_context = collect_job_context(
        job,
        evidence_store,
    )

    gap_context = collect_gap_context(
        gap_report,
        evidence_store,
    )

    preparation_topics = collect_preparation_topics(
        job_context,
        gap_context,
        student_skills,
    )

    limitations = [
        (
            "Interview preparation is based on the available "
            "student profile, resume and internship posting."
        ),
        (
            "Missing evidence does not establish that "
            "a student lacks a particular skill."
        ),
        (
            "Resume statements and skill proficiency "
            "have not been independently verified."
        ),
        (
            "Generated questions are practice suggestions, "
            "not verified employer interview questions."
        ),
        (
            "Internship availability and current employer "
            "requirements have not been independently verified."
        ),
    ]

    if not projects:
        if unstructured_projects:
            limitations.append(
                "Structured project extraction was unavailable. "
                "Original project statements are retained "
                "for evidence-based preparation."
            )
        else:
            limitations.append(
                "No student project evidence was available."
            )

    if not experiences:
        if unstructured_experience:
            limitations.append(
                "Structured experience extraction was unavailable. "
                "Original experience statements are retained "
                "for evidence-based preparation."
            )
        else:
            limitations.append(
                "No student experience evidence was available."
            )

    if gap_report.summary.eligibility_review_required:
        limitations.append(
            "Review unresolved eligibility requirements "
            "before making application decisions."
        )

    return {
        "candidate_id": normalize_text(
            profile["candidate_id"]
        ),
        "resume_id": normalize_text(
            profile["resume_id"]
        ),
        "job_id": normalize_text(
            job["job_id"]
        ),
        "job_title": (
            normalize_text(job.get("job_title"))
            or normalize_text(job.get("title"))
        ),
        "company": normalize_text(
            job["company"]
        ),
        "domain": normalize_text(
            job.get("domain")
        ),
        "reference_year": gap_report.reference_year,
        "student_skills": student_skills,
        "projects": projects,
        "experience": experiences,
        "unstructured_projects": unstructured_projects,
        "unstructured_experience": unstructured_experience,
        "resume_context": resume_context,
        "job_context": job_context,
        "skill_gaps": gap_context,
        "preparation_topics": preparation_topics,
        "strengths": list(gap_report.strengths),
        "gap_summary": gap_report.summary.model_dump(),
        "evidence": list(evidence_store.values()),
        "limitations": unique_texts(limitations),
    }
