import re

from app.job_matching_refinement import (
    ELIGIBILITY_PATTERNS,
)

from app.skill_gap_classifier import (
    normalize_text,
    unique_texts,
    create_gap,
    sort_gaps,
)


ELIGIBILITY_REQUIREMENT_PATTERNS = {
    "citizenship_requirement": (
        ELIGIBILITY_PATTERNS["citizenship_requirement"]
        + r"|\b(?:U\.?S\.?|United States)\s+"
        r"(?:citizenship|citizens?)\b"
    ),

    "work_authorization_mention": (
        r"\b(?:work authorization|"
        r"authorized to work|"
        r"authorization to work|"
        r"eligible to work|"
        r"right to work)\b"
    ),

    "visa_sponsorship": (
        r"\b(?:visa sponsorship|"
        r"employment sponsorship|"
        r"immigration sponsorship|"
        r"sponsorship for employment)\b"
    ),

    "security_clearance_mention": (
        ELIGIBILITY_PATTERNS[
            "security_clearance_mention"
        ]
    ),

    "opt_eligibility": (
        r"\b(?:OPT|optional practical training)\b"
    ),

    "cpt_eligibility": (
        r"\b(?:CPT|curricular practical training)\b"
    ),

    "internship_commitment": (
        r"\b(?:available to work|"
        r"available to commit|"
        r"availability for|"
        r"commit to (?:the |a )?internship|"
        r"available for (?:a |the )?"
        r"\d+[- ](?:week|month)s?|"
        r"\d+\s*(?:hours|hrs)\s+per week|"
        r"\d+\s*(?:hours|hrs)\s*/\s*week)\b"
    ),

    "minimum_age": (
        r"\b(?:minimum age|"
        r"at least \d+ years (?:of age|old)|"
        r"must be \d+ years (?:of age|old)|"
        r"\d+ years of age or older)\b"
    ),

    "onsite_commitment": (
        r"\b(?:full[- ]time\s+on[- ]?site|"
        r"must work on[- ]?site|"
        r"required to work on[- ]?site|"
        r"available to work on[- ]?site|"
        r"commit to (?:a )?full[- ]time\s+"
        r"on[- ]?site)\b"
    ),
}


ELIGIBILITY_LABELS = {
    "citizenship_requirement":
        "Citizenship requirement",

    "work_authorization_mention":
        "Work authorization",

    "visa_sponsorship":
        "Visa sponsorship conditions",

    "security_clearance_mention":
        "Security clearance",

    "opt_eligibility":
        "Optional Practical Training eligibility",

    "cpt_eligibility":
        "Curricular Practical Training eligibility",

    "internship_commitment":
        "Internship availability and commitment",

    "minimum_age":
        "Minimum age requirement",

    "onsite_commitment":
        "Onsite internship commitment",
}


MANDATORY_ELIGIBILITY_PATTERN = re.compile(
    r"\b(?:must|required|mandatory|"
    r"minimum age|prerequisite|"
    r"only eligible|at least)\b",
    re.IGNORECASE,
)


PREFERRED_ELIGIBILITY_PATTERN = re.compile(
    r"\b(?:preferred|desirable|optional|"
    r"a plus|ideally|nice to have)\b",
    re.IGNORECASE,
)


COMPOUND_STATEMENT_PATTERN = re.compile(
    r"\b(?:and|or|but|however|whereas|unless)\b",
    re.IGNORECASE,
)


SPONSORSHIP_RESTRICTION_PATTERN = re.compile(
    r"\b(?:"
    r"(?:visa|employment|immigration)\s+"
    r"sponsorship\s+(?:is\s+)?"
    r"(?:not available|unavailable|not provided|"
    r"not offered|not supported)"
    r"|no\s+(?:visa|employment|immigration)\s+"
    r"sponsorship"
    r"|(?:cannot|will not|unable to)\s+"
    r"(?:provide\s+)?(?:visa\s+)?sponsor"
    r")\b",
    re.IGNORECASE,
)


SPONSORSHIP_AVAILABLE_PATTERN = re.compile(
    r"(?:visa|employment|immigration)\s+"
    r"sponsorship\s+(?:is\s+)?"
    r"(?:available|provided|offered|supported)"
    r"\s*[.!]?",
    re.IGNORECASE,
)


CURRENT_CLEARANCE_PATTERN = re.compile(
    r"\b(?:active|current|existing)\s+"
    r"security clearance\b",
    re.IGNORECASE,
)


FUTURE_CLEARANCE_PATTERN = re.compile(
    r"\b(?:ability|eligible|eligibility|"
    r"able|required|willing)\s+to\s+"
    r"obtain\s+(?:an?\s+)?security clearance\b",
    re.IGNORECASE,
)


def collect_eligibility_statements(job):
    """Collect contextual job evidence without modifying M2."""

    if not isinstance(job, dict):

        raise ValueError(
            "Job must be a dictionary."
        )

    statements = []

    for field in (
        "qualifications",
        "responsibilities",
        "education_requirements",
        "experience_requirements",
        "job_description",
    ):

        value = job.get(field)

        if value is None:

            continue

        if isinstance(value, str):

            values = [value]

        elif isinstance(value, list):

            values = value

        else:

            raise ValueError(
                f"Invalid eligibility source: {field}"
            )

        if any(
            not isinstance(item, str)
            for item in values
        ):

            raise ValueError(
                f"Invalid eligibility statement in {field}."
            )

        for text in values:

            # Avoid splitting abbreviations such as U.S.
            # Preserve merged or ambiguous clauses.

            parts = re.split(
                r"\n+|;\s*|(?<=[a-z][.!?])\s+",
                text,
            )

            statements.extend(
                normalize_text(part)
                for part in parts
                if normalize_text(part)
            )

    return unique_texts(statements)


def is_explicit_eligibility_exclusion(
    constraint,
    statement,
):
    """Exclude narrowly defined non-requirements."""

    if COMPOUND_STATEMENT_PATTERN.search(statement):

        return False

    if constraint == "visa_sponsorship":

        return bool(
            SPONSORSHIP_AVAILABLE_PATTERN.fullmatch(
                statement
            )
        )

    pattern = (
        ELIGIBILITY_REQUIREMENT_PATTERNS[
            constraint
        ]
    )

    return bool(
        re.fullmatch(
            r"(?:"
            + pattern
            + r")\s+(?:is\s+)?"
            r"(?:not required|not mandatory|"
            r"not necessary)\s*[.!]?",
            statement,
            re.IGNORECASE,
        )
    )


def assess_eligibility_statement(
    constraint,
    statement,
):
    """Assess requirement wording conservatively."""

    if constraint not in ELIGIBILITY_REQUIREMENT_PATTERNS:

        raise ValueError(
            "Unsupported eligibility constraint."
        )

    statement = normalize_text(statement)

    if not statement:

        raise ValueError(
            "Eligibility statement must be non-empty."
        )

    if not re.search(
        ELIGIBILITY_REQUIREMENT_PATTERNS[constraint],
        statement,
        re.IGNORECASE,
    ):

        raise ValueError(
            "Statement does not contain the constraint."
        )

    if is_explicit_eligibility_exclusion(
        constraint,
        statement,
    ):

        return {
            "excluded": True,
            "requirement_level": "unknown",
            "condition_type": "not_required",
        }

    required = bool(
        MANDATORY_ELIGIBILITY_PATTERN.search(
            statement
        )
    )

    # Optional Practical Training is a program name,
    # not an indication that eligibility is optional.
    preference_text = re.sub(
        r"\boptional\s+practical\s+training\b",
        "OPT",
        statement,
        flags=re.IGNORECASE,
    )

    preferred = bool(
        PREFERRED_ELIGIBILITY_PATTERN.search(
            preference_text
        )
    )

    ambiguous = bool(
        re.search(
            r"\b(?:not required|not mandatory|"
            r"not necessary|unless|however|but)\b",
            statement,
            re.IGNORECASE,
        )
    )

    condition_type = "verification_required"

    if constraint == "visa_sponsorship":

        if SPONSORSHIP_RESTRICTION_PATTERN.search(
            statement
        ):

            required = True

            condition_type = (
                "sponsorship_restricted"
            )

    elif constraint == "security_clearance_mention":

        current = bool(
            CURRENT_CLEARANCE_PATTERN.search(
                statement
            )
        )

        future = bool(
            FUTURE_CLEARANCE_PATTERN.search(
                statement
            )
        )

        if current and future:

            ambiguous = True

            condition_type = (
                "clearance_scope_unverified"
            )

        elif current:

            condition_type = (
                "current_clearance"
            )

        elif future:

            condition_type = (
                "future_clearance"
            )

    if ambiguous or (required and preferred):

        level = "unknown"

    elif required:

        level = "required"

    elif preferred:

        level = "preferred"

    else:

        level = "unknown"

    return {
        "excluded": False,
        "requirement_level": level,
        "condition_type": condition_type,
    }


def collect_eligibility_requirements(job):
    """Group eligibility evidence by constraint."""

    statements = collect_eligibility_statements(
        job
    )

    requirements = []
    excluded_statements = []

    for constraint, pattern in (
        ELIGIBILITY_REQUIREMENT_PATTERNS.items()
    ):

        evidence = []
        levels = set()
        condition_types = []

        for statement in statements:

            if not re.search(
                pattern,
                statement,
                re.IGNORECASE,
            ):

                continue

            assessment = assess_eligibility_statement(
                constraint,
                statement,
            )

            if assessment["excluded"]:

                excluded_statements.append({
                    "constraint": constraint,
                    "statement": statement,
                })

                continue

            evidence.append(statement)

            levels.add(
                assessment["requirement_level"]
            )

            condition_types.append(
                assessment["condition_type"]
            )

        if not evidence:

            continue

        explicit_levels = levels - {"unknown"}

        if len(explicit_levels) == 1:

            level = next(iter(explicit_levels))

        else:

            level = "unknown"

        requirements.append({
            "constraint": constraint,
            "requirement": ELIGIBILITY_LABELS[
                constraint
            ],
            "requirement_level": level,
            "condition_types": unique_texts(
                condition_types
            ),
            "job_evidence": unique_texts(evidence),
        })

    return {
        "requirements": requirements,
        "excluded_statements": excluded_statements,
    }


def classify_eligibility_gaps(profile, job):
    """Create verification reviews without personal inference."""

    if not isinstance(profile, dict):

        raise ValueError(
            "Profile must be a dictionary."
        )

    collected = collect_eligibility_requirements(
        job
    )

    title = (
        normalize_text(job.get("title"))
        or normalize_text(job.get("job_title"))
        or "the selected role"
    )

    gaps = []

    for item in collected["requirements"]:

        level = item["requirement_level"]

        if level == "required":

            priority = "high"

        elif level == "preferred":

            priority = "low"

        else:

            priority = "medium"

        constraints = unique_texts(
            [item["constraint"]]
            + item["condition_types"]
            + ["student_eligibility_unverified"]
        )

        explanation = (
            "The internship posting contains a condition "
            "concerning "
            f"{item['requirement'].lower()}. "
            "The available profile does not provide a "
            "supported basis for determining whether "
            "the student satisfies this condition. "
            "Direct verification is required. "
            "This review does not establish ineligibility."
        )

        gaps.append(
            create_gap(
                category="eligibility_review",
                component="additional_eligibility",
                requirement=item["requirement"],
                requirement_level=level,
                evidence_status="unverified",
                priority=priority,
                skill_type="not_applicable",
                job_evidence=item["job_evidence"],
                student_evidence=[],
                unresolved_constraints=constraints,
                explanation=explanation,
                role_importance=(
                    "Verifying this condition may help "
                    "determine whether the student can "
                    f"apply for or participate in {title}."
                ),
            )
        )

    return sort_gaps(gaps)
