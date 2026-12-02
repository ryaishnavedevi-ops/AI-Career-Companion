import re

from copy import deepcopy

from app.skill_gap_classifier import (
    normalize_text,
    unique_texts,
    collect_student_skill_evidence,
)


CERTIFICATION_ALIASES = {
    "CCNA": (
        "CCNA",
        "Cisco Certified Network Associate",
    ),
    "CompTIA Security+": (
        "CompTIA Security+",
        "Security+",
        "Security +",
        "Security Plus",
    ),
    "CompTIA Network+": (
        "CompTIA Network+",
        "Network+",
        "Network +",
        "Network Plus",
    ),
    "CompTIA A+": (
        "CompTIA A+",
        "CompTIA A Plus",
        "CompTIA A +",
    ),
    "CISSP": (
        "CISSP",
        "Certified Information Systems Security Professional",
    ),
}


IN_PROGRESS_PATTERN = re.compile(
    r"\b(?:in progress|currently pursuing|"
    r"pursuing|working towards?|"
    r"pending|expected completion)\b",
    re.IGNORECASE,
)


EXPIRED_PATTERN = re.compile(
    r"\b(?:expired|lapsed|revoked|"
    r"no longer valid)\b",
    re.IGNORECASE,
)


AMBIGUOUS_CREDENTIAL_PATTERN = re.compile(
    r"\b(?:training|preparation|preparing|"
    r"practice|coursework|course|"
    r"studying|study materials|"
    r"planning to|interested in|"
    r"not certified|not yet certified|"
    r"not earned|not obtained|"
    r"not completed|not passed|"
    r"failed|exam scheduled|"
    r"renewal pending)\b",
    re.IGNORECASE,
)


def extract_named_certifications(text):
    """Recognize supported credential names and aliases."""

    text = normalize_text(text)

    if not text:
        return []

    matches = []

    for canonical, aliases in (
        CERTIFICATION_ALIASES.items()
    ):

        positions = []

        for alias in aliases:

            pattern = (
                r"(?<![\w])"
                + re.escape(alias)
                + r"(?![\w+])"
            )

            for match in re.finditer(
                pattern,
                text,
                re.IGNORECASE,
            ):

                positions.append(match.start())

        if positions:

            matches.append(
                (min(positions), canonical)
            )

    matches.sort(
        key=lambda item: (
            item[0],
            item[1].casefold(),
        )
    )

    return [
        canonical
        for _, canonical in matches
    ]


def assess_certification_record(record):
    """Assess the wording of a credential record."""

    text = normalize_text(record)

    if not text:

        raise ValueError(
            "Certification record must be non-empty text."
        )

    if EXPIRED_PATTERN.search(text):

        return "expired"

    if AMBIGUOUS_CREDENTIAL_PATTERN.search(text):

        return "unverified"

    if IN_PROGRESS_PATTERN.search(text):

        return "in_progress"

    return "documented"


def assess_student_certification(
    profile,
    certification,
):
    """Assess documented evidence of a named credential."""

    if not isinstance(profile, dict):

        raise ValueError(
            "Profile must be a dictionary."
        )

    certification = normalize_text(
        certification
    )

    if not certification:

        raise ValueError(
            "Certification must be non-empty text."
        )

    recognized = extract_named_certifications(
        certification
    )

    if len(recognized) != 1:

        raise ValueError(
            "Exactly one supported certification "
            "must be specified."
        )

    canonical = recognized[0]

    aliases = CERTIFICATION_ALIASES[
        canonical
    ]

    if certification.casefold() not in {
        alias.casefold()
        for alias in aliases
    }:

        raise ValueError(
            "Expected an individual certification name."
        )

    records = profile.get(
        "certifications",
        [],
    )

    if not isinstance(records, list):

        raise ValueError(
            "Student certifications must be a list."
        )

    if any(
        not normalize_text(record)
        for record in records
    ):

        raise ValueError(
            "Certification records must be non-empty strings."
        )

    skills = profile.get("skills", [])

    if not isinstance(skills, list):

        raise ValueError(
            "Student skills must be a list."
        )

    matched_records = []

    for record in unique_texts(records):

        credentials = extract_named_certifications(
            record
        )

        if canonical not in credentials:

            continue

        status = assess_certification_record(
            record
        )

        # A combined credential statement may describe
        # alternatives or different completion statuses.

        if len(credentials) > 1:

            status = "unverified"

        matched_records.append({
            "source": "certification",
            "detail": record,
            "record_status": status,
        })

    skill_mentions = [
        skill
        for skill in unique_texts(skills)
        if canonical in extract_named_certifications(
            skill
        )
    ]

    skill_evidence = collect_student_skill_evidence(
        profile,
        list(aliases),
    )

    evidence = deepcopy(matched_records)

    for record in skill_evidence:

        if record not in evidence:

            evidence.append(record)

    for skill in skill_mentions:

        record = {
            "source": "profile_skill",
            "detail": skill,
        }

        if record not in evidence:

            evidence.append(record)

    statuses = {
        record["record_status"]
        for record in matched_records
    }

    constraints = []

    if len(statuses) > 1:

        status = "unverified"

        constraints.append(
            "conflicting_certification_records"
        )

        reason = (
            "Credential records contain conflicting "
            "completion or validity information."
        )

    elif statuses == {"documented"}:

        status = "documented"

        constraints.append(
            "credential_validity_not_independently_verified"
        )

        reason = (
            "The credential is documented in the "
            "certification section, but its authenticity "
            "and current validity are not independently "
            "verified."
        )

    elif statuses == {"in_progress"}:

        status = "in_progress"

        constraints.append(
            "certification_completion_unconfirmed"
        )

        reason = (
            "The credential is described as being pursued "
            "rather than confirmed as completed."
        )

    elif statuses == {"expired"}:

        status = "expired"

        constraints.append(
            "credential_current_validity_unconfirmed"
        )

        reason = (
            "The credential record indicates expired "
            "or otherwise invalid status."
        )

    elif evidence:

        status = "unverified"

        constraints.append(
            "credential_ownership_unverified"
        )

        reason = (
            "Credential-related evidence exists, but "
            "it does not establish that the certification "
            "has been earned."
        )

    else:

        status = "missing_evidence"

        constraints.append(
            "certification_evidence_missing"
        )

        reason = (
            "No matching credential evidence was found "
            "in the available student profile. This does "
            "not establish that the student lacks the "
            "certification."
        )

    return {
        "certification": canonical,
        "status": status,
        "matched_records": deepcopy(matched_records),
        "student_evidence": evidence,
        "unresolved_constraints": constraints,
        "independently_verified": False,
        "reason": reason,
    }

from app.job_skill_requirement_resolver import (
    resolve_skill_requirements,
)

from app.skill_gap_classifier import (
    create_gap,
    sort_gaps,
)


GENERIC_CERTIFICATION_PATTERN = re.compile(
    r"\b(?:certifications?|credentials?|certified|"
    r"professional licen[cs]es?|certs)\b",
    re.IGNORECASE,
)

CURRENT_CERTIFICATION_REQUIRED_PATTERN = re.compile(
    r"\b(?:required|mandatory|must|prerequisite|"
    r"currently hold|minimum requirement)\b",
    re.IGNORECASE,
)

PREFERRED_CERTIFICATION_PATTERN = re.compile(
    r"\b(?:preferred|desirable|optional|"
    r"a plus|an advantage|nice to have|"
    r"beneficial|ideally)\b",
    re.IGNORECASE,
)

FUTURE_CREDENTIAL_REQUIREMENT_PATTERN = re.compile(
    r"\b(?:willing(?:ness)? to|expected to|"
    r"opportunity to)\s+"
    r"(?:work towards?|pursue|obtain|earn)\b",
    re.IGNORECASE,
)

NEGATED_CREDENTIAL_REQUIREMENT_PATTERN = re.compile(
    r"\b(?:not required|not mandatory|"
    r"not necessary|"
    r"no certifications? required|"
    r"no certifications? necessary)\b",
    re.IGNORECASE,
)

CREDENTIAL_ALTERNATIVE_PATTERN = re.compile(
    r"\b(?:or|either|one of|any of|"
    r"such as|including|equivalent)\b"
    r"|e\.g\.",
    re.IGNORECASE,
)

MIXED_CREDENTIAL_REQUIREMENT_PATTERN = re.compile(
    r"\b(?:degree|education|coursework|"
    r"experience|academic|enrolled|"
    r"knowledge|training|skills)\b",
    re.IGNORECASE,
)

NON_APPLICANT_CERTIFICATION_PATTERN = re.compile(
    r"\b(?:compensation|salary|"
    r"individual pay|pay depends|"
    r"pay rate|headquarters|"
    r"LEED|building certification)\b",
    re.IGNORECASE,
)


def collect_certification_requirements(job):
    """Resolve credential requirements without modifying M2."""

    if not isinstance(job, dict):

        raise ValueError(
            "Job must be a dictionary."
        )

    fields = (
        "required_skills",
        "preferred_skills",
        "qualifications",
        "responsibilities",
        "education_requirements",
        "experience_requirements",
    )

    for field in fields:

        value = job.get(field)

        if value is None:

            continue

        if field in {
            "required_skills",
            "preferred_skills",
            "qualifications",
        }:

            if not isinstance(value, list):

                raise ValueError(
                    f"{field} must be a list."
                )

        elif not isinstance(value, (str, list)):

            raise ValueError(
                f"Invalid requirement field: {field}"
            )

        if isinstance(value, list) and any(
            not normalize_text(item)
            for item in value
        ):

            raise ValueError(
                f"Invalid requirement text in {field}."
            )

    resolved = resolve_skill_requirements(job)

    requirements = []
    future_requirements = []
    ignored_statements = []
    covered_credentials = set()

    statements = unique_texts([
        statement
        for field in (
            "qualifications",
            "education_requirements",
            "experience_requirements",
            "responsibilities",
        )
        for statement in unique_texts(
            job.get(field)
        )
    ])

    def add_requirement(
        requirement,
        credentials,
        level,
        kind,
        evidence,
    ):

        requirements.append({
            "requirement": requirement,
            "certifications": list(credentials),
            "requirement_level": level,
            "kind": kind,
            "job_evidence": unique_texts(evidence),
        })

    for statement in statements:

        credentials = extract_named_certifications(
            statement
        )

        if not credentials and not (
            GENERIC_CERTIFICATION_PATTERN.search(
                statement
            )
        ):

            continue

        if NON_APPLICANT_CERTIFICATION_PATTERN.search(
            statement
        ):

            ignored_statements.append(statement)
            continue

        covered_credentials.update(credentials)

        negated = bool(
            NEGATED_CREDENTIAL_REQUIREMENT_PATTERN.search(
                statement
            )
        )

        future = bool(
            FUTURE_CREDENTIAL_REQUIREMENT_PATTERN.search(
                statement
            )
        )

        credential_context = statement

        # A trailing mandatory citizenship condition
        # must not turn a future credential objective
        # into a current credential requirement.
        if future:

            citizenship_suffix = re.search(
                r"\b(?:U\.?S\.?|United States)"
                r"\s+citizenship\s+"
                r"(?:(?:is|are)\s+)?required"
                r"\s*[.!]?\s*$",
                statement,
                re.IGNORECASE,
            )

            if citizenship_suffix:

                prefix = statement[
                    :citizenship_suffix.start()
                ].strip()

                if (
                    prefix
                    and FUTURE_CREDENTIAL_REQUIREMENT_PATTERN.search(
                        prefix
                    )
                ):

                    credential_context = prefix


        required = bool(
            CURRENT_CERTIFICATION_REQUIRED_PATTERN.search(
                credential_context
            )
        )

        preferred = bool(
            PREFERRED_CERTIFICATION_PATTERN.search(
                statement
            )
        )

        alternative = bool(
            CREDENTIAL_ALTERNATIVE_PATTERN.search(
                statement
            )
        )

        mixed = bool(
            MIXED_CREDENTIAL_REQUIREMENT_PATTERN.search(
                statement
            )
        )

        compound = bool(
            re.search(
                r"\b(?:but|however|whereas)\b",
                statement,
                re.IGNORECASE,
            )
        )

        if negated and not compound:

            ignored_statements.append(statement)
            continue

        if future and not required and not compound:

            future_requirements.append({
                "statement": statement,
                "certifications": credentials,
            })

            continue

        if required and not preferred and not negated:

            level = "required"

        elif preferred and not required:

            level = "preferred"

        else:

            level = "unknown"

        if (
            compound
            or negated
            or future
            or (required and preferred)
            or mixed
        ):

            add_requirement(
                statement,
                credentials,
                level,
                "mixed",
                [statement],
            )

            continue

        if alternative:

            # Examples and equivalent credentials are
            # open-ended, not exhaustive named options.

            open_ended = bool(
                re.search(
                    r"\b(?:such as|including|equivalent)\b"
                    r"|e\.g\.",
                    statement,
                    re.IGNORECASE,
                )
            )

            add_requirement(
                statement,
                credentials,
                level,
                (
                    "any_of"
                    if len(credentials) >= 2
                    and not open_ended
                    else "open_alternative"
                ),
                [statement],
            )

            continue

        if len(credentials) == 1:

            add_requirement(
                credentials[0],
                credentials,
                level,
                "individual",
                [statement],
            )

        elif len(credentials) > 1:

            # Avoid assuming that every credential in a
            # combined statement is independently mandatory.

            add_requirement(
                statement,
                credentials,
                level,
                "mixed",
                [statement],
            )

        else:

            add_requirement(
                statement,
                [],
                level,
                "generic",
                [statement],
            )

    # Structured skills are fallback evidence only.
    # Original contextual statements take precedence.

    for field, level in (
        ("required_skills", "required"),
        ("preferred_skills", "preferred"),
    ):

        for skill in resolved[field]:

            credentials = extract_named_certifications(
                skill
            )

            if len(credentials) != 1:

                continue

            credential = credentials[0]

            if credential in covered_credentials:

                continue

            aliases = CERTIFICATION_ALIASES[credential]

            if normalize_text(skill).casefold() not in {
                alias.casefold()
                for alias in aliases
            }:

                continue

            add_requirement(
                credential,
                [credential],
                level,
                "individual",
                [skill],
            )

    # Consolidate duplicate individual requirements.

    consolidated = {}

    for item in requirements:

        key = (
            item["kind"],
            item["requirement"].casefold(),
        )

        if key not in consolidated:

            consolidated[key] = deepcopy(item)
            continue

        existing = consolidated[key]

        existing["job_evidence"] = unique_texts(
            existing["job_evidence"]
            + item["job_evidence"]
        )

        if (
            existing["requirement_level"]
            != item["requirement_level"]
        ):

            existing["requirement_level"] = "unknown"

    return {
        "requirements": list(consolidated.values()),
        "future_requirements": future_requirements,
        "ignored_statements": unique_texts(
            ignored_statements
        ),
        "requirement_adjustments": deepcopy(
            resolved["adjustments"]
        ),
    }


def classify_certification_gaps(profile, job):
    """Generate conservative credential evidence gaps."""

    if not isinstance(profile, dict):

        raise ValueError(
            "Profile must be a dictionary."
        )

    collected = collect_certification_requirements(
        job
    )

    title = (
        normalize_text(job.get("title"))
        or normalize_text(job.get("job_title"))
        or "the selected role"
    )

    records = profile.get("certifications", [])

    if not isinstance(records, list) or any(
        not normalize_text(record)
        for record in records
    ):

        raise ValueError(
            "Invalid student certification records."
        )

    gaps = []

    for item in collected["requirements"]:

        kind = item["kind"]
        level = item["requirement_level"]

        assessments = [
            assess_student_certification(
                profile,
                credential,
            )
            for credential in item["certifications"]
        ]

        documented = [
            assessment["certification"]
            for assessment in assessments
            if assessment["status"] == "documented"
        ]

        if documented and kind in {
            "individual",
            "any_of",
        }:

            continue

        student_evidence = []
        constraints = []

        for assessment in assessments:

            for evidence in assessment["student_evidence"]:

                if evidence not in student_evidence:

                    student_evidence.append(
                        deepcopy(evidence)
                    )

            constraints.extend(
                assessment["unresolved_constraints"]
            )

        if kind in {
            "mixed",
            "generic",
            "open_alternative",
        }:

            status = "unverified"

            constraints.append(
                "certification_requirement_scope_unverified"
            )

            for record in unique_texts(records):

                evidence = {
                    "source": "certification",
                    "detail": record,
                }

                if evidence not in student_evidence:

                    student_evidence.append(evidence)

            explanation = (
                "The posting contains a credential-related "
                "requirement whose scope, alternatives or "
                "acceptable evidence cannot be fully "
                "established automatically."
            )

        elif assessments and all(
            assessment["status"] == "missing_evidence"
            for assessment in assessments
        ):

            status = "missing_evidence"

            explanation = (
                "No matching credential evidence was "
                "found in the available student profile. "
                "This does not establish that the student "
                "lacks the certification."
            )

        elif any(
            assessment["status"] == "in_progress"
            for assessment in assessments
        ):

            status = "partial_evidence"

            explanation = (
                "The student profile indicates progress "
                "towards a relevant credential, but "
                "completion has not been established."
            )

        else:

            status = "unverified"

            explanation = (
                "Credential-related evidence is available, "
                "but ownership, completion or current "
                "validity requires verification."
            )

        if level == "preferred":

            priority = "low"

        elif (
            level == "required"
            and status == "missing_evidence"
            and kind in {"individual", "any_of"}
        ):

            priority = "high"

        else:

            priority = "medium"

        gaps.append(
            create_gap(
                category="certification_gap",
                component="certifications",
                requirement=item["requirement"],
                requirement_level=level,
                evidence_status=status,
                priority=priority,
                skill_type="certification",
                alternative_options=(
                    item["certifications"]
                    if kind in {
                        "any_of",
                        "open_alternative",
                    }
                    else []
                ),
                matched_options=(
                    documented
                    if kind in {
                        "any_of",
                        "open_alternative",
                    }
                    else []
                ),
                job_evidence=item["job_evidence"],
                student_evidence=student_evidence,
                unresolved_constraints=unique_texts(
                    constraints
                ),
                explanation=explanation,
                role_importance=(
                    "Clarifying or documenting relevant "
                    "credentials may help demonstrate "
                    f"alignment with {title}."
                ),
            )
        )

    return sort_gaps(gaps)
