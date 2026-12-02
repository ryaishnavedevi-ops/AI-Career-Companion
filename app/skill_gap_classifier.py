"""Deterministic skill gap classification utilities."""

from copy import deepcopy
from hashlib import sha256

from app.skill_gap_schema import SkillGapItem
from app.skill_vocabulary import SKILL_ALIASES
from app.job_query_builder import SOFT_SKILLS
from app.job_matching_refinement import PROGRAMMING_LANGUAGES
from app.job_skill_requirement_resolver import CERTIFICATION_SKILLS


PRIORITY_ORDER = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}


COMPONENT_ORDER = {
    "additional_eligibility": 0,
    "education": 1,
    "required_skills": 2,
    "certifications": 3,
    "qualifications": 4,
    "experience": 5,
    "preferred_skills": 6,
    "projects": 7,
}


def normalize_text(value):
    """Normalize whitespace without changing meaning."""

    if not isinstance(value, str):
        return ""

    return " ".join(value.split())


def unique_texts(values):
    """Remove empty and duplicate strings, preserving order."""

    if isinstance(values, str):
        values = [values]

    if not isinstance(values, (list, tuple)):
        return []

    result = []
    seen = set()

    for value in values:

        cleaned = normalize_text(value)

        if not cleaned:
            continue

        key = cleaned.casefold()

        if key in seen:
            continue

        seen.add(key)
        result.append(cleaned)

    return result


def collect_student_skill_evidence(profile, skills):
    """Collect existing evidence for selected canonical skills."""

    requested = {
        skill.casefold()
        for skill in unique_texts(skills)
    }

    evidence = []

    for record in profile.get("skill_evidence", []):

        if not isinstance(record, dict):
            continue

        skill = normalize_text(
            record.get("skill")
        )

        if skill.casefold() not in requested:
            continue

        copied_record = deepcopy(record)

        if copied_record not in evidence:
            evidence.append(copied_record)

    return evidence


def collect_job_evidence(job, fields):
    """Collect text from selected job requirement fields."""

    evidence = []

    for field in fields:

        value = job.get(field)

        if isinstance(value, str):
            evidence.append(value)

        elif isinstance(value, (list, tuple)):
            evidence.extend(value)

    return unique_texts(evidence)


def build_gap_id(component, category, requirement):
    """Generate a stable identifier within a gap report."""

    identity = "|".join([
        normalize_text(component).casefold(),
        normalize_text(category).casefold(),
        normalize_text(requirement).casefold(),
    ])

    digest = sha256(
        identity.encode("utf-8")
    ).hexdigest()[:24]

    return f"gap_{digest}"


def create_gap(
    *,
    category,
    component,
    requirement,
    requirement_level,
    evidence_status,
    priority,
    explanation,
    role_importance,
    skill_type="not_applicable",
    alternative_options=None,
    matched_options=None,
    job_evidence=None,
    student_evidence=None,
    unresolved_constraints=None,
):
    """Construct and validate a structured gap item."""

    requirement = normalize_text(requirement)

    options = unique_texts(alternative_options)

    matched = unique_texts(matched_options)

    if options:

        option_lookup = {
            option.casefold()
            for option in options
        }

        if any(
            option.casefold() not in option_lookup
            for option in matched
        ):
            raise ValueError(
                "Matched options must belong to "
                "the alternative requirement group."
            )

    return SkillGapItem(
        gap_id=build_gap_id(
            component,
            category,
            requirement,
        ),
        category=category,
        component=component,
        skill_type=skill_type,
        requirement=requirement,
        requirement_level=requirement_level,
        evidence_status=evidence_status,
        priority=priority,
        alternative_options=options,
        matched_options=matched,
        job_evidence=unique_texts(job_evidence),
        student_evidence=deepcopy(
            student_evidence or []
        ),
        unresolved_constraints=unique_texts(
            unresolved_constraints
        ),
        explanation=normalize_text(explanation),
        role_importance=normalize_text(
            role_importance
        ),
        recommendations=[],
    )


def gap_sort_key(gap):
    """Sort gaps by priority, component and requirement."""

    return (
        PRIORITY_ORDER[gap.priority],
        COMPONENT_ORDER[gap.component],
        gap.requirement.casefold(),
        gap.gap_id,
    )


def sort_gaps(gaps):
    """Return prioritized gaps without modifying the input."""

    return sorted(
        gaps,
        key=gap_sort_key
    )


def classify_skill_type(skill):
    """Classify a skill using existing M2 vocabulary."""

    key = normalize_text(skill).casefold()

    if not key:
        return "unknown"

    canonical_matches = {
        normalize_text(canonical).casefold()
        for canonical in SKILL_ALIASES
        if normalize_text(canonical).casefold() == key
    }

    if not canonical_matches:

        canonical_matches = {
            normalize_text(canonical).casefold()
            for canonical, aliases in SKILL_ALIASES.items()
            if any(
                normalize_text(alias).casefold() == key
                for alias in aliases
            )
        }

    if len(canonical_matches) > 1:
        return "unknown"

    canonical_key = (
        next(iter(canonical_matches))
        if canonical_matches
        else key
    )

    certifications = {
        normalize_text(value).casefold()
        for value in CERTIFICATION_SKILLS
    }

    soft_skills = {
        normalize_text(value).casefold()
        for value in SOFT_SKILLS
    }

    known_skills = {
        normalize_text(value).casefold()
        for value in SKILL_ALIASES
    }

    programming_languages = {
        normalize_text(value).casefold()
        for value in PROGRAMMING_LANGUAGES
    }

    if canonical_key in certifications:
        return "certification"

    if canonical_key in soft_skills:
        return "soft"

    if (
        canonical_key in known_skills
        or canonical_key in programming_languages
    ):
        return "technical"

    return "unknown"


def classify_requirement_skill_type(skills):
    """Classify all options belonging to one requirement."""

    options = unique_texts(skills)

    if not options:
        return "unknown"

    skill_types = {
        classify_skill_type(skill)
        for skill in options
    }

    known_types = skill_types - {"unknown"}

    if len(known_types) > 1:
        return "mixed"

    if "unknown" in skill_types:
        return "unknown"

    return next(iter(known_types))


def classify_missing_skill_requirement(
    requirement_result,
    component,
    profile,
    job,
):
    """Convert an unsatisfied skill requirement into a gap."""

    if component not in (
        "required_skills",
        "preferred_skills",
    ):
        raise ValueError(
            f"Unsupported skill component: {component}"
        )

    if not isinstance(requirement_result, dict):
        raise ValueError(
            "Requirement result must be a dictionary."
        )

    satisfied = requirement_result.get("satisfied")

    if not isinstance(satisfied, bool):
        raise ValueError(
            "Requirement satisfaction must be a boolean."
        )

    if satisfied:
        return None

    requirement_type = requirement_result.get("type")

    if requirement_type not in (
        "individual",
        "any_of",
    ):
        raise ValueError(
            f"Unsupported requirement type: {requirement_type}"
        )

    requirement = normalize_text(
        requirement_result.get("requirement")
    )

    skills = unique_texts(
        requirement_result.get("skills")
    )

    matched_options = unique_texts(
        requirement_result.get("matched_options")
    )

    if not requirement or not skills:
        raise ValueError(
            "Skill requirement and options must not be empty."
        )

    if matched_options:
        raise ValueError(
            "Unsatisfied skill requirement contains matched options."
        )

    is_alternative = requirement_type == "any_of"

    if is_alternative and len(skills) < 2:
        raise ValueError(
            "Alternative requirements need at least two options."
        )

    if not is_alternative and len(skills) != 1:
        raise ValueError(
            "Individual requirements need exactly one skill."
        )

    is_required = component == "required_skills"

    requirement_level = (
        "required"
        if is_required
        else "preferred"
    )

    category = (
        "critical_skill_gap"
        if is_required
        else "preferred_skill_gap"
    )

    priority = (
        "high"
        if is_required
        else "medium"
    )

    job_title = normalize_text(
        job.get("title")
    ) or "the selected role"

    source_text = normalize_text(
        requirement_result.get("source_text")
    )

    job_evidence = unique_texts([
        requirement,
        source_text,
    ])

    if is_alternative:

        options_text = ", ".join(skills)

        explanation = (
            f"The student profile does not contain matching "
            f"evidence for any of these alternatives: "
            f"{options_text}. "
            f"At least one option is needed to satisfy "
            f"this {requirement_level} skill requirement."
        )

    else:

        explanation = (
            f"{requirement} is listed as a "
            f"{requirement_level} skill, but matching "
            f"evidence was not identified in the "
            f"student profile."
        )

    if is_required:

        role_importance = (
            f"This requirement contributes to the "
            f"stated skill expectations for {job_title}. "
            f"Addressing it may improve alignment with "
            f"the role."
        )

    else:

        role_importance = (
            f"This is a preferred skill requirement "
            f"for {job_title}. Demonstrating it may "
            f"strengthen the application, but it is "
            f"not classified as mandatory."
        )

    return create_gap(
        category=category,
        component=component,
        requirement=requirement,
        requirement_level=requirement_level,
        evidence_status="missing_evidence",
        priority=priority,
        skill_type=classify_requirement_skill_type(
            skills
        ),
        alternative_options=(
            skills if is_alternative else []
        ),
        matched_options=matched_options,
        job_evidence=job_evidence,
        student_evidence=collect_student_skill_evidence(
            profile,
            skills,
        ),
        explanation=explanation,
        role_importance=role_importance,
    )


def classify_skill_component(
    component_result,
    component,
    profile,
    job,
    *,
    include_partial_evidence=False,
):
    """Classify missing and optional evidence improvement gaps."""

    if not isinstance(include_partial_evidence, bool):
        raise ValueError(
            "include_partial_evidence must be a boolean."
        )

    if component not in (
        "required_skills",
        "preferred_skills",
    ):
        raise ValueError(
            f"Unsupported skill component: {component}"
        )

    if not isinstance(component_result, dict):
        raise ValueError(
            "Skill component result must be a dictionary."
        )

    status = component_result.get("status")

    if status == "not_specified":
        return []

    if status != "evaluated":
        raise ValueError(
            f"Unsupported skill component status: {status}"
        )

    requirement_results = component_result.get(
        "requirement_results"
    )

    if not isinstance(requirement_results, list):
        raise ValueError(
            "Requirement results must be a list."
        )

    gaps = []

    for requirement_result in requirement_results:

        gap = classify_missing_skill_requirement(
            requirement_result=requirement_result,
            component=component,
            profile=profile,
            job=job,
        )

        if gap is None and include_partial_evidence:

            gap = classify_partial_skill_requirement(
                requirement_result=requirement_result,
                component=component,
                profile=profile,
                job=job,
            )

        if gap is not None:
            gaps.append(gap)

    return sort_gaps(gaps)


def classify_skill_gaps(
    profile,
    job,
    comparison,
    *,
    include_partial_evidence=False,
):
    """Identify missing and optional partial skill evidence gaps."""

    if not isinstance(include_partial_evidence, bool):
        raise ValueError(
            "include_partial_evidence must be a boolean."
        )

    for label, value in [
        ("profile", profile),
        ("job", job),
        ("comparison", comparison),
    ]:

        if not isinstance(value, dict):
            raise ValueError(
                f"{label.capitalize()} must be a dictionary."
            )

    components = comparison.get("components")

    if not isinstance(components, dict):
        raise ValueError(
            "Comparison components must be a dictionary."
        )

    gaps = []

    for component in (
        "required_skills",
        "preferred_skills",
    ):

        if component not in components:
            raise ValueError(
                f"Missing comparison component: {component}"
            )

        gaps.extend(
            classify_skill_component(
                component_result=components[component],
                component=component,
                profile=profile,
                job=job,
                include_partial_evidence=include_partial_evidence,
            )
        )

    return sort_gaps(gaps)


PRACTICAL_SKILL_EVIDENCE_SOURCES = frozenset({
    "project_technology",
    "project_description",
    "experience",
})


def assess_skill_evidence(profile, skill):
    """Assess available supporting evidence, not proficiency."""

    if not isinstance(profile, dict):
        raise ValueError(
            "Student profile must be a dictionary."
        )

    skill = normalize_text(skill)

    if not skill:
        raise ValueError(
            "Skill must be a non-empty string."
        )

    skill_type = classify_skill_type(skill)

    evidence = collect_student_skill_evidence(
        profile,
        [skill],
    )

    source_types = []
    practical_evidence = []
    explicit_evidence = []
    inferred_evidence = []
    certification_evidence = []
    other_evidence = []

    for record in evidence:

        sources = record.get("sources", [])

        if not isinstance(sources, list):
            continue

        for entry in sources:

            if not isinstance(entry, dict):
                continue

            source_type = normalize_text(
                entry.get("source")
            ).casefold()

            detail = normalize_text(
                entry.get("detail")
            )

            if not source_type:
                continue

            source_types.append(source_type)

            source_record = {
                "skill": skill,
                "source": source_type,
                "detail": detail,
            }

            if (
                source_type
                in PRACTICAL_SKILL_EVIDENCE_SOURCES
                and detail
            ):

                target = practical_evidence

            elif source_type == "explicit_skill":

                target = explicit_evidence

            elif source_type == "skill_implication":

                target = inferred_evidence

            elif source_type == "certification":

                target = certification_evidence

            else:

                target = other_evidence

            if source_record not in target:
                target.append(source_record)

    if skill_type == "certification":

        evidence_level = "credential_review"

        reason = (
            "Certification-related evidence requires "
            "separate credential assessment."
        )

    elif practical_evidence:

        evidence_level = "practical_support"

        reason = (
            "The profile contains project or experience "
            "references supporting this skill."
        )

    elif explicit_evidence:

        evidence_level = "listed_only"

        reason = (
            "The skill is explicitly listed, but practical "
            "supporting evidence was not identified."
        )

    elif inferred_evidence:

        evidence_level = "inferred_only"

        reason = (
            "The skill is inferred from other profile "
            "information without direct practical support."
        )

    elif certification_evidence:

        evidence_level = "certification_related"

        reason = (
            "The skill is associated with certification "
            "information, but practical supporting "
            "evidence was not identified."
        )

    elif other_evidence:

        evidence_level = "unverified"

        reason = (
            "Evidence sources exist, but their supporting "
            "value could not be established."
        )

    else:

        evidence_level = "unverified"

        reason = (
            "No traceable supporting evidence sources "
            "were identified for this skill."
        )

    return {
        "skill": skill,
        "skill_type": skill_type,
        "evidence_level": evidence_level,
        "source_types": unique_texts(source_types),
        "student_evidence": evidence,
        "practical_evidence": practical_evidence,
        "explicit_evidence": explicit_evidence,
        "inferred_evidence": inferred_evidence,
        "certification_evidence": certification_evidence,
        "other_evidence": other_evidence,
        "reason": reason,
    }


def classify_partial_skill_requirement(
    requirement_result,
    component,
    profile,
    job,
):
    """Identify limited supporting evidence for a matched requirement."""

    if component not in (
        "required_skills",
        "preferred_skills",
    ):
        raise ValueError(
            f"Unsupported skill component: {component}"
        )

    if not isinstance(requirement_result, dict):
        raise ValueError(
            "Requirement result must be a dictionary."
        )

    if not isinstance(profile, dict):
        raise ValueError(
            "Student profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

    satisfied = requirement_result.get("satisfied")

    if not isinstance(satisfied, bool):
        raise ValueError(
            "Requirement satisfaction must be a boolean."
        )

    # Missing requirements are handled separately.
    if not satisfied:
        return None

    requirement_type = requirement_result.get("type")

    if requirement_type not in (
        "individual",
        "any_of",
    ):
        raise ValueError(
            f"Unsupported requirement type: {requirement_type}"
        )

    requirement = normalize_text(
        requirement_result.get("requirement")
    )

    skills = unique_texts(
        requirement_result.get("skills")
    )

    matched_options = unique_texts(
        requirement_result.get("matched_options")
    )

    if not requirement or not skills:
        raise ValueError(
            "Skill requirement and options must not be empty."
        )

    if not matched_options:
        raise ValueError(
            "Satisfied requirement must contain matched options."
        )

    option_keys = {
        skill.casefold()
        for skill in skills
    }

    if any(
        skill.casefold() not in option_keys
        for skill in matched_options
    ):
        raise ValueError(
            "Matched options must belong to the requirement."
        )

    is_alternative = requirement_type == "any_of"

    if is_alternative and len(skills) < 2:
        raise ValueError(
            "Alternative requirements need at least two options."
        )

    if not is_alternative and len(skills) != 1:
        raise ValueError(
            "Individual requirements need exactly one skill."
        )

    assessments = [
        assess_skill_evidence(profile, skill)
        for skill in matched_options
    ]

    # One practically supported alternative is sufficient.
    if any(
        item["evidence_level"] == "practical_support"
        for item in assessments
    ):
        return None

    # Credential requirements are assessed separately.
    # Do not recommend an unnecessary practical skill gap
    # when a matched credential could satisfy the requirement.
    if any(
        item["evidence_level"] == "credential_review"
        for item in assessments
    ):
        return None

    evidence_levels = {
        item["evidence_level"]
        for item in assessments
    }

    evidence_status = (
        "unverified"
        if evidence_levels == {"unverified"}
        else "partial_evidence"
    )

    is_required = component == "required_skills"

    requirement_level = (
        "required"
        if is_required
        else "preferred"
    )

    priority = (
        "medium"
        if is_required
        else "low"
    )

    job_title = normalize_text(
        job.get("title")
    ) or "the selected role"

    matched_text = ", ".join(matched_options)

    if evidence_status == "unverified":

        explanation = (
            f"The comparison identifies {matched_text} "
            f"as matching this requirement, but traceable "
            f"supporting evidence could not be established "
            f"from the available student profile."
        )

    else:

        explanation = (
            f"The student profile contains matching "
            f"skill information for {matched_text}, "
            f"but practical project or experience "
            f"references were not identified for the "
            f"matched options."
        )

    if is_alternative:

        explanation += (
            " Supporting evidence for one acceptable "
            "matched option is sufficient for this "
            "alternative requirement."
        )

    explanation += (
        " This indicates an evidence limitation, "
        "not a confirmed lack of proficiency."
    )

    role_importance = (
        f"Providing clearer supporting evidence for "
        f"this {requirement_level} skill requirement "
        f"may strengthen the application for {job_title}."
    )

    job_evidence = unique_texts([
        requirement,
        requirement_result.get("source_text"),
    ])

    return create_gap(
        category="partial_skill_evidence",
        component=component,
        requirement=requirement,
        requirement_level=requirement_level,
        evidence_status=evidence_status,
        priority=priority,
        skill_type=classify_requirement_skill_type(
            skills
        ),
        alternative_options=(
            skills if is_alternative else []
        ),
        matched_options=matched_options,
        job_evidence=job_evidence,
        student_evidence=collect_student_skill_evidence(
            profile,
            matched_options,
        ),
        explanation=explanation,
        role_importance=role_importance,
    )


def classify_education_gap(
    education_result,
    profile,
    job,
):
    """Translate M2 education comparison into a conservative gap."""

    if not isinstance(education_result, dict):
        raise ValueError(
            "Education comparison must be a dictionary."
        )

    if not isinstance(profile, dict):
        raise ValueError(
            "Student profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

    status = education_result.get("status")

    if status not in (
        "matched",
        "not_specified",
        "partial_match",
        "unknown",
        "mismatch",
    ):
        raise ValueError(
            f"Unsupported education status: {status}"
        )

    mandatory = education_result.get(
        "mandatory_requirement"
    )

    confirmed_mismatch = education_result.get(
        "confirmed_degree_mismatch",
        False,
    )

    if (
        mandatory is not None
        and not isinstance(mandatory, bool)
    ):
        raise ValueError(
            "Mandatory education flag must be boolean or None."
        )

    if not isinstance(confirmed_mismatch, bool):
        raise ValueError(
            "Confirmed degree mismatch flag must be boolean."
        )

    if confirmed_mismatch and (
        status != "mismatch"
        or mandatory is not True
    ):
        raise ValueError(
            "Contradictory confirmed education mismatch."
        )

    if status in ("matched", "not_specified"):
        return None

    requirement = normalize_text(
        education_result.get("requirement")
    )

    if not requirement:
        raise ValueError(
            "Evaluated education requirement must not be empty."
        )

    education_records = profile.get(
        "education",
        [],
    )

    if not isinstance(education_records, list):
        raise ValueError(
            "Student education records must be a list."
        )

    comparison_evidence = education_result.get(
        "education_comparison",
        [],
    )

    matched_evidence = education_result.get(
        "matched_evidence",
        [],
    )

    if not isinstance(comparison_evidence, list):
        raise ValueError(
            "Education comparison evidence must be a list."
        )

    if not isinstance(matched_evidence, list):
        raise ValueError(
            "Matched education evidence must be a list."
        )

    student_evidence = []

    for record in comparison_evidence:

        if isinstance(record, dict):

            copied = deepcopy(record)

            if copied not in student_evidence:
                student_evidence.append(copied)

    if not student_evidence:

        for record in matched_evidence:

            if isinstance(record, dict):

                copied = deepcopy(record)

                if copied not in student_evidence:
                    student_evidence.append(copied)

    if not student_evidence:

        for record in education_records:

            if isinstance(record, dict):

                copied = deepcopy(record)

                if copied not in student_evidence:
                    student_evidence.append(copied)

    constraints = unique_texts(
        education_result.get(
            "unresolved_constraints",
            [],
        )
    )

    requirement_level = (
        "required"
        if mandatory is True
        else "unknown"
    )

    priority = (
        "high"
        if mandatory is True
        else "medium"
    )

    job_title = normalize_text(
        job.get("title")
    ) or "the selected role"

    reason = normalize_text(
        education_result.get("reason")
    )

    if status == "mismatch" and confirmed_mismatch:

        if not student_evidence:
            raise ValueError(
                "Confirmed education mismatch requires evidence."
            )

        evidence_status = "confirmed_mismatch"

        priority = "critical"

        explanation = (
            "The existing education comparison identifies "
            "a mismatch between the recorded student "
            "education and an explicit mandatory degree "
            "requirement. This assessment is based on "
            "the available profile information."
        )

        role_importance = (
            f"This mandatory education requirement may "
            f"affect eligibility for {job_title}. "
            "Verify the recorded qualifications and "
            "the original posting before deciding "
            "whether to apply."
        )

    elif status == "partial_match":

        evidence_status = "partial_evidence"

        explanation = (
            "Basic education alignment was identified, "
            "but some academic or enrollment criteria "
            "remain unresolved. Additional evidence "
            "or clarification is needed."
        )

        role_importance = (
            f"Clarifying the remaining education criteria "
            f"may help establish eligibility for {job_title}."
        )

    elif (
        status == "unknown"
        and not student_evidence
    ):

        evidence_status = "missing_evidence"

        explanation = (
            "The available student profile does not "
            "contain sufficient education records to "
            "evaluate this requirement. Missing records "
            "do not establish that the student lacks "
            "the required qualification."
        )

        role_importance = (
            f"Providing relevant education information "
            f"may help assess eligibility for {job_title}."
        )

    else:

        evidence_status = "unverified"

        explanation = (
            "The available education comparison does "
            "not establish that all academic criteria "
            "are satisfied. Further verification is "
            "required before determining eligibility. "
            "This is not a confirmed mandatory mismatch."
        )

        role_importance = (
            f"Verifying the education requirement may "
            f"clarify eligibility for {job_title}."
        )

    if reason:

        explanation += (
            f" Comparison finding: {reason}"
        )

    return create_gap(
        category="education_gap",
        component="education",
        requirement=requirement,
        requirement_level=requirement_level,
        evidence_status=evidence_status,
        priority=priority,
        skill_type="not_applicable",
        job_evidence=[requirement],
        student_evidence=student_evidence,
        unresolved_constraints=constraints,
        explanation=explanation,
        role_importance=role_importance,
    )


def classify_experience_gap(
    experience_result,
    profile,
    job,
):
    """Interpret M2 experience evidence conservatively."""

    import re

    if not isinstance(experience_result, dict):
        raise ValueError(
            "Experience result must be a dictionary."
        )

    if not isinstance(profile, dict):
        raise ValueError(
            "Profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

    status = experience_result.get("status")

    if status not in (
        "matched",
        "not_specified",
        "partial_match",
        "unknown",
    ):
        raise ValueError(
            "Unsupported experience comparison status."
        )

    preferred = experience_result.get(
        "preferred",
        False,
    )

    if not isinstance(preferred, bool):
        raise ValueError(
            "Preferred experience flag must be boolean."
        )

    if status in ("matched", "not_specified"):
        return None

    requirement = normalize_text(
        experience_result.get("requirement")
    )

    if not requirement:
        raise ValueError(
            "Experience requirement cannot be empty."
        )

    matched_evidence = experience_result.get(
        "matched_evidence",
        [],
    )

    experience_records = profile.get(
        "experience",
        [],
    )

    raw_constraints = experience_result.get(
        "unresolved_constraints",
        [],
    )

    for records in (
        matched_evidence,
        experience_records,
        raw_constraints,
    ):
        if not isinstance(records, list):
            raise ValueError(
                "Experience evidence and constraints "
                "must be lists."
            )

    constraints = unique_texts(
        raw_constraints
    )

    constraint_set = set(constraints)

    student_evidence = []

    for record in matched_evidence:

        if isinstance(record, dict):

            copied = deepcopy(record)

            if copied not in student_evidence:
                student_evidence.append(copied)

    has_relevant_evidence = bool(
        student_evidence
    )

    if not student_evidence:

        for record in experience_records:

            if isinstance(record, dict):

                copied = deepcopy(record)

                if copied not in student_evidence:
                    student_evidence.append(copied)

    has_experience_word = bool(
        re.search(
            r"\bexperience\b",
            requirement,
            re.IGNORECASE,
        )
    )

    explicit_required = bool(
        re.search(
            r"\b(?:required|mandatory|must have|"
            r"must possess|minimum of|at least)\b",
            requirement,
            re.IGNORECASE,
        )
    )

    negated_requirement = bool(
        re.search(
            r"\b(?:no (?:prior |previous )?"
            r"experience required|"
            r"experience is not required|"
            r"no experience necessary)\b",
            requirement,
            re.IGNORECASE,
        )
    )

    non_experience_constraints = {
        "internship_commitment",
        "academic_eligibility",
        "age_eligibility",
    }

    alternative_constraints = {
        "equivalent_experience",
        "project_or_coursework_alternative",
        "knowledge_or_interest_alternative",
    }

    ambiguous_constraints = {
        "multiple_experience_clauses",
        "complex_experience_requirement",
    }

    mixed_criteria = bool(
        constraint_set.intersection(
            non_experience_constraints
            | alternative_constraints
            | ambiguous_constraints
        )
    )

    # Do not interpret non-experience wording as
    # evidence of insufficient professional experience.

    unclear_requirement = (
        not has_experience_word
        or bool(
            constraint_set.intersection(
                non_experience_constraints
            )
        )
        or negated_requirement
        or (preferred and explicit_required)
    )

    minimum_months = experience_result.get(
        "minimum_months"
    )

    if minimum_months is not None:

        from math import isfinite

        if (
            isinstance(minimum_months, bool)
            or not isinstance(
                minimum_months,
                (int, float),
            )
            or not isfinite(minimum_months)
            or minimum_months < 0
        ):
            raise ValueError(
                "Invalid minimum experience duration."
            )

    # Zero minimum duration does not establish
    # a positive prior-experience requirement.

    if (
        minimum_months == 0
        and not mixed_criteria
        and not has_relevant_evidence
    ):
        unclear_requirement = True

    if preferred and not explicit_required:

        requirement_level = "preferred"
        priority = "low"

    elif (
        explicit_required
        and not preferred
        and not mixed_criteria
        and not unclear_requirement
    ):

        requirement_level = "required"
        priority = "high"

    else:

        requirement_level = "unknown"
        priority = "medium"

    job_title = (
        normalize_text(job.get("title"))
        or normalize_text(job.get("job_title"))
        or "the selected role"
    )

    reason = normalize_text(
        experience_result.get("reason")
    )

    if unclear_requirement:

        evidence_status = "unverified"

        constraints = unique_texts(
            constraints
            + ["experience_requirement_scope_unverified"]
        )

        explanation = (
            "The extracted experience statement does "
            "not establish a clear standalone prior "
            "professional experience requirement. "
            "Its scope and applicability require "
            "verification."
        )

        role_importance = (
            f"Clarifying this requirement may help "
            f"assess suitability for {job_title} "
            "without incorrectly treating unrelated "
            "criteria as missing experience."
        )

    elif status == "partial_match":

        if not has_relevant_evidence:
            raise ValueError(
                "Partial experience alignment requires "
                "relevant matched evidence."
            )

        substantive_constraints = (
            constraint_set
            - {"preferred_experience_requirement"}
        )

        # Optional wording alone is not an
        # unresolved experience deficiency.

        if preferred and not substantive_constraints:
            return None

        if (
            "domain_alignment_unverified"
            in substantive_constraints
        ):

            evidence_status = "unverified"

        else:

            evidence_status = "partial_evidence"

        explanation = (
            "Relevant experience evidence was identified, "
            "but the available records do not establish "
            "that every experience criterion is satisfied. "
            "Additional evidence or clarification is needed."
        )

        if (
            "minimum_duration_not_confirmed"
            in substantive_constraints
        ):

            explanation += (
                " The stated minimum duration could not "
                "be confirmed from the documented "
                "experience periods."
            )

        role_importance = (
            f"Providing clearer evidence of relevant "
            f"experience may strengthen alignment with "
            f"{job_title}."
        )

    elif mixed_criteria:

        evidence_status = "unverified"

        explanation = (
            "The experience statement includes alternative "
            "or combined criteria. The available comparison "
            "does not establish whether all acceptable "
            "routes have been satisfied."
        )

        role_importance = (
            f"Reviewing the accepted experience "
            f"alternatives may clarify suitability "
            f"for {job_title}."
        )

    elif not student_evidence:

        evidence_status = "missing_evidence"

        constraints = unique_texts(
            constraints
            + ["relevant_experience_evidence_missing"]
        )

        explanation = (
            "Relevant experience evidence was not "
            "identified in the available student profile. "
            "This does not establish that the student "
            "lacks the required experience or ability."
        )

        role_importance = (
            f"Documenting relevant experience may "
            f"improve alignment with {job_title}."
        )

    else:

        evidence_status = "unverified"

        constraints = unique_texts(
            constraints
            + ["experience_relevance_unverified"]
        )

        explanation = (
            "The student profile contains experience "
            "records, but their relevance to the stated "
            "requirement could not be confirmed."
        )

        role_importance = (
            f"Clarifying the relevance of existing "
            f"experience may strengthen the application "
            f"for {job_title}."
        )

    if reason:

        explanation += (
            f" Comparison finding: {reason}"
        )

    return create_gap(
        category="experience_gap",
        component="experience",
        requirement=requirement,
        requirement_level=requirement_level,
        evidence_status=evidence_status,
        priority=priority,
        skill_type="not_applicable",
        job_evidence=[requirement],
        student_evidence=student_evidence,
        unresolved_constraints=constraints,
        explanation=explanation,
        role_importance=role_importance,
    )


def classify_project_gaps(
    project_result,
    profile,
    job,
):
    """Identify undocumented practical project activities."""

    from math import isclose, isfinite

    from app.job_project_matcher import (
        extract_activities,
    )

    if not isinstance(project_result, dict):
        raise ValueError(
            "Project result must be a dictionary."
        )

    if not isinstance(profile, dict):
        raise ValueError(
            "Profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

    status = project_result.get("status")

    if status not in (
        "evaluated",
        "unknown",
        "not_specified",
    ):
        raise ValueError(
            "Unsupported project comparison status."
        )

    projects = profile.get("projects", [])

    if not isinstance(projects, list):
        raise ValueError(
            "Student projects must be a list."
        )

    if any(
        not isinstance(record, dict)
        for record in projects
    ):
        raise ValueError(
            "Student project records must be dictionaries."
        )

    responsibilities = job.get(
        "responsibilities",
        [],
    )

    if not isinstance(
        responsibilities,
        (str, list),
    ):
        raise ValueError(
            "Invalid job responsibilities."
        )

    if isinstance(responsibilities, list):

        if any(
            not isinstance(item, str)
            for item in responsibilities
        ):
            raise ValueError(
                "Responsibility statements must be strings."
            )

    responsibility_statements = unique_texts(
        responsibilities
    )

    activity_collections = {}

    for field in (
        "required_activities",
        "matched_activities",
        "unmatched_activities",
    ):

        values = project_result.get(field)

        if not isinstance(values, list):
            raise ValueError(
                f"{field} must be a list."
            )

        if any(
            not normalize_text(value)
            for value in values
        ):
            raise ValueError(
                f"{field} contains invalid activities."
            )

        normalized = unique_texts(values)

        if len(normalized) != len(values):
            raise ValueError(
                f"{field} contains duplicate activities."
            )

        activity_collections[field] = normalized

    required = activity_collections[
        "required_activities"
    ]

    matched = activity_collections[
        "matched_activities"
    ]

    unmatched = activity_collections[
        "unmatched_activities"
    ]

    required_set = set(required)
    matched_set = set(matched)
    unmatched_set = set(unmatched)

    if not matched_set.issubset(required_set):
        raise ValueError(
            "Matched activities must be required activities."
        )

    if not unmatched_set.issubset(required_set):
        raise ValueError(
            "Unmatched activities must be required activities."
        )

    if matched_set.intersection(unmatched_set):
        raise ValueError(
            "Activity cannot be both matched and unmatched."
        )

    for field, expected in (
        ("total_activities", len(required)),
        ("matched_count", len(matched)),
    ):

        count = project_result.get(field)

        if (
            isinstance(count, bool)
            or not isinstance(count, int)
            or count != expected
        ):
            raise ValueError(
                f"Inconsistent {field}."
            )

    unmatched_count = project_result.get(
        "unmatched_count"
    )

    ratio = project_result.get("match_ratio")

    for field in (
        "project_matches",
        "matched_evidence",
    ):

        records = project_result.get(field)

        if not isinstance(records, list):
            raise ValueError(
                f"{field} must be a list."
            )

        if any(
            not isinstance(record, dict)
            for record in records
        ):
            raise ValueError(
                f"Invalid record in {field}."
            )

    if status == "evaluated":

        if not required or not projects:
            raise ValueError(
                "Evaluated project comparison requires "
                "activities and project records."
            )

        if (
            matched_set | unmatched_set
            != required_set
        ):
            raise ValueError(
                "Evaluated activities must be fully partitioned."
            )

        if (
            isinstance(unmatched_count, bool)
            or not isinstance(unmatched_count, int)
            or unmatched_count != len(unmatched)
        ):
            raise ValueError(
                "Inconsistent unmatched activity count."
            )

        expected_ratio = (
            len(matched) / len(required)
        )

        if (
            isinstance(ratio, bool)
            or not isinstance(ratio, (int, float))
            or not isfinite(ratio)
            or not 0 <= ratio <= 1
            or not isclose(
                ratio,
                expected_ratio,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )
        ):
            raise ValueError(
                "Inconsistent project match ratio."
            )

        pending_activities = unmatched

    else:

        if (
            ratio is not None
            or unmatched_count is not None
            or matched
            or unmatched
            or project_result["project_matches"]
            or project_result["matched_evidence"]
        ):
            raise ValueError(
                "Unevaluated comparison contains "
                "evaluated activity results."
            )

        if status == "not_specified":

            if required or responsibility_statements:
                raise ValueError(
                    "Unspecified comparison contains "
                    "job responsibilities."
                )

            return []

        # No recognized activity is a matcher limitation,
        # not evidence of a student deficiency.

        if not required:
            return []

        if projects:
            raise ValueError(
                "Unknown comparison with recognized "
                "activities and existing projects."
            )

        # M2 leaves unmatched_activities empty when
        # there are no student project records.

        pending_activities = required

    if not pending_activities:
        return []

    job_title = (
        normalize_text(job.get("title"))
        or normalize_text(job.get("job_title"))
        or "the selected role"
    )

    gaps = []

    for activity in pending_activities:

        job_evidence = [
            statement
            for statement in responsibility_statements
            if activity in extract_activities(statement)
        ]

        constraints = []

        if not job_evidence:

            constraints.append(
                "activity_source_statement_unverified"
            )

        if not projects:

            evidence_status = "missing_evidence"

            constraints.append(
                "student_project_records_missing"
            )

            explanation = (
                f"The internship includes {activity.lower()} "
                "among its recognized practical activities, "
                "but no project records are available in "
                "the student profile. This does not establish "
                "that the student lacks the ability or "
                "has never performed the activity."
            )

        else:

            evidence_status = "unverified"

            constraints.append(
                "project_activity_evidence_unverified"
            )

            explanation = (
                f"The available project descriptions do not "
                f"establish evidence of {activity.lower()} "
                "through the supported activity patterns. "
                "The activity may have been performed but "
                "not documented or recognized."
            )

        role_importance = (
            f"Demonstrating {activity.lower()} through "
            f"a relevant project may help show practical "
            f"readiness for {job_title}."
        )

        gaps.append(
            create_gap(
                category="project_evidence_gap",
                component="projects",
                requirement=activity,
                requirement_level="responsibility",
                evidence_status=evidence_status,
                priority="medium",
                skill_type="not_applicable",
                job_evidence=job_evidence,
                student_evidence=[],
                unresolved_constraints=constraints,
                explanation=explanation,
                role_importance=role_importance,
            )
        )

    return sort_gaps(gaps)

