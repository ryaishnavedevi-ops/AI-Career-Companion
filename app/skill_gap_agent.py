from collections import Counter
from copy import deepcopy
from datetime import date

from app.job_matching_refinement import (
    enrich_student_profile,
)

from app.student_job_comparator import (
    compare_student_job,
)

from app.skill_gap_schema import (
    SkillGapSummary,
    SkillGapResponse,
)

from app.skill_gap_classifier import (
    normalize_text,
    unique_texts,
    sort_gaps,
    classify_skill_gaps,
    classify_education_gap,
    classify_experience_gap,
    classify_project_gaps,
)

from app.skill_gap_qualification import (
    classify_job_qualifications,
)

from app.skill_gap_certification import (
    classify_certification_gaps,
)

from app.skill_gap_eligibility import (
    classify_eligibility_gaps,
)

from app.skill_gap_reconciliation import (
    reconcile_credential_gaps,
    reconcile_education_experience_gaps,
)

from app.skill_gap_recommender import (
    attach_gap_recommendations,
)


def validate_analysis_inputs(
    profile,
    job,
    reference_year,
):
    """Validate the agent's primary inputs."""

    if not isinstance(profile, dict):
        raise ValueError(
            "Profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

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
        raise ValueError(
            "Job must contain a valid title."
        )

    if reference_year is None:
        reference_year = date.today().year

    if (
        isinstance(reference_year, bool)
        or not isinstance(reference_year, int)
        or not 1900 <= reference_year <= 2200
    ):
        raise ValueError(
            "Reference year must be an integer "
            "between 1900 and 2200."
        )

    return reference_year


def collect_analysis_gaps(
    profile,
    job,
    comparison,
):
    """Collect gaps from all supported components."""

    components = comparison["components"]

    gaps = classify_skill_gaps(
        profile,
        job,
        comparison,
        include_partial_evidence=True,
    )

    education_gap = classify_education_gap(
        components["education"],
        profile,
        job,
    )

    if education_gap is not None:
        gaps.append(education_gap)

    experience_gap = classify_experience_gap(
        components["experience"],
        profile,
        job,
    )

    if experience_gap is not None:
        gaps.append(experience_gap)

    gaps.extend(
        classify_project_gaps(
            components["projects"],
            profile,
            job,
        )
    )

    qualification_result = classify_job_qualifications(
        profile,
        job,
        comparison,
    )

    # Suppress only exact duplicate education clauses, not mixed requirements.
    def clause_key(value):
        return " ".join(value.casefold().rstrip(". ").split())
    gaps.extend(
        gap for gap in qualification_result["gaps"]
        if education_gap is None or clause_key(gap.requirement) != clause_key(education_gap.requirement)
    )

    gaps.extend(
        classify_certification_gaps(
            profile,
            job,
        )
    )

    gaps.extend(
        classify_eligibility_gaps(
            profile,
            job,
        )
    )

    return {
        "gaps": sort_gaps(gaps),
        "qualification_result": qualification_result,
    }


def build_skill_gap_summary(
    gaps,
    comparison,
):
    """Build a consistent summary of the final gaps."""

    components = comparison["components"]

    required = components["required_skills"]
    preferred = components["preferred_skills"]

    priorities = Counter(
        gap.priority for gap in gaps
    )

    categories = Counter(
        gap.category for gap in gaps
    )

    evidence_statuses = Counter(
        gap.evidence_status for gap in gaps
    )

    mandatory_mismatch = any(
        gap.evidence_status == "confirmed_mismatch"
        and gap.requirement_level == "required"
        for gap in gaps
    )

    eligibility_review = (
        mandatory_mismatch
        or any(components[name].get("status") == "mismatch" or (components[name].get("status") != "not_specified" and components[name].get("match_ratio") is None) for name in ("education", "experience"))
        or any(
            gap.component == "additional_eligibility"
            or (gap.component == "education" and gap.requirement_level == "required" and gap.evidence_status in ("missing_evidence", "unverified", "partial_evidence"))
            for gap in gaps
        )
    )

    required_total = (
        required.get("total_requirements") or 0
    )

    required_matched = (
        required.get("matched_count") or 0
    )

    preferred_total = (
        preferred.get("total_requirements") or 0
    )

    preferred_matched = (
        preferred.get("matched_count") or 0
    )

    return SkillGapSummary(
        total_gaps=len(gaps),

        critical_priority_count=priorities["critical"],
        high_priority_count=priorities["high"],
        medium_priority_count=priorities["medium"],
        low_priority_count=priorities["low"],

        required_skill_requirements=required_total,

        matched_required_skill_requirements=(
            required_matched
        ),

        preferred_skill_requirements=preferred_total,

        matched_preferred_skill_requirements=(
            preferred_matched
        ),

        required_skill_match_ratio=(
            required_matched / required_total
            if required_total
            else None
        ),

        preferred_skill_match_ratio=(
            preferred_matched / preferred_total
            if preferred_total
            else None
        ),

        mandatory_eligibility_mismatch=(
            mandatory_mismatch
        ),

        eligibility_review_required=(
            eligibility_review
        ),

        gap_counts_by_category=dict(categories),

        gap_counts_by_evidence_status=dict(
            evidence_statuses
        ),
    )


def build_analysis_strengths(
    comparison,
    gaps,
):
    """Identify supported strengths without overstating evidence."""

    components = comparison["components"]

    strengths = []

    uncertain_skills = set()

    for gap in gaps:

        if gap.component not in {
            "required_skills",
            "preferred_skills",
            "certifications",
        }:
            continue

        for skill in unique_texts(
            [gap.requirement]
            + gap.alternative_options
            + gap.matched_options
        ):
            uncertain_skills.add(
                skill.casefold()
            )

    for component, label in (
        ("required_skills", "Required"),
        ("preferred_skills", "Preferred"),
    ):

        matched = unique_texts(
            components[component].get(
                "matched_skills",
                [],
            )
        )

        for skill in matched:

            if skill.casefold() in uncertain_skills:
                continue

            strengths.append(
                f"{label} skill match in the "
                f"available profile: {skill}."
            )

    if components["education"].get(
        "status"
    ) == "matched":

        strengths.append(
            "Available education records align "
            "with the assessed education requirement."
        )

    if components["experience"].get(
        "status"
    ) == "matched":

        strengths.append(
            "Available experience records satisfy "
            "the assessed experience requirement."
        )

    project_activities = unique_texts(
        components["projects"].get(
            "matched_activities",
            [],
        )
    )

    for activity in project_activities:

        strengths.append(
            f"Relevant project activity identified: "
            f"{activity}."
        )

    return unique_texts(strengths)


def build_component_statuses(
    comparison,
    qualification_result,
    gaps,
):
    """Summarize assessment status across all components."""

    statuses = {
        name: result.get("status", "unknown")
        for name, result
        in comparison["components"].items()
    }

    statuses["qualifications"] = (
        qualification_result.get(
            "status",
            "unknown",
        )
    )

    statuses["certifications"] = (
        "review_required"
        if any(
            gap.component == "certifications"
            for gap in gaps
        )
        else "no_gap_identified"
    )

    statuses["additional_eligibility"] = (
        "review_required"
        if any(
            gap.component == "additional_eligibility"
            for gap in gaps
        )
        else "no_gap_identified"
    )

    return statuses


def build_analysis_limitations(
    comparison,
    gaps,
):
    """Describe limitations affecting interpretation."""

    limitations = [
        (
            "Analysis is based on the available resume, "
            "student profile and selected job posting."
        ),
        (
            "Missing evidence does not necessarily mean "
            "the student lacks a skill or qualification."
        ),
        (
            "Skill match ratios measure matched requirements, "
            "not independently verified proficiency."
        ),
        (
            "Recommendations are deterministic guidance "
            "and do not guarantee internship selection."
        ),
        (
            "Complex or ambiguous natural-language "
            "requirements may require manual clarification."
        ),
        (
            "Job posting availability and current employer "
            "requirements have not been independently verified."
        ),
    ]

    unresolved = comparison.get(
        "comparison_summary",
        {},
    ).get(
        "unresolved_components",
        [],
    )

    if unresolved:

        limitations.append(
            "Comparison components with unresolved evidence: "
            + ", ".join(unresolved)
            + "."
        )

    if any(
        gap.component == "additional_eligibility"
        for gap in gaps
    ):

        limitations.append(
            "Eligibility conditions require independent "
            "confirmation before making application decisions."
        )

    if any(
        gap.evidence_status == "confirmed_mismatch"
        for gap in gaps
    ):

        limitations.append(
            "Confirmed mismatches reflect the available "
            "documented profile and assessed requirements, "
            "not an employer's final hiring decision."
        )

    return unique_texts(limitations)


def analyze_skill_gaps(
    profile,
    job,
    reference_year=None,
):
    """Execute the complete Skill Gap Analysis Agent."""

    reference_year = validate_analysis_inputs(
        profile,
        job,
        reference_year,
    )

    working_profile = enrich_student_profile(
        deepcopy(profile)
    )

    working_job = deepcopy(job)

    comparison = compare_student_job(
        working_profile,
        working_job,
        reference_year=reference_year,
    )

    collected = collect_analysis_gaps(
        working_profile,
        working_job,
        comparison,
    )

    gaps = collected["gaps"]

    qualification_result = collected[
        "qualification_result"
    ]

    credential_result = reconcile_credential_gaps(
        gaps,
        working_profile,
        working_job,
    )

    gaps = credential_result["gaps"]

    education_experience_result = (
        reconcile_education_experience_gaps(gaps)
    )

    gaps = education_experience_result["gaps"]

    gaps = attach_gap_recommendations(
        sort_gaps(gaps),
        working_profile,
        working_job,
    )

    adjustments = deepcopy(
        comparison.get(
            "requirement_adjustments",
            [],
        )
    )

    adjustments.extend(
        credential_result["adjustments"]
    )

    adjustments.extend(
        education_experience_result["adjustments"]
    )

    summary = build_skill_gap_summary(
        gaps,
        comparison,
    )

    strengths = build_analysis_strengths(
        comparison,
        gaps,
    )

    component_statuses = build_component_statuses(
        comparison,
        qualification_result,
        gaps,
    )

    limitations = build_analysis_limitations(
        comparison,
        gaps,
    )

    return SkillGapResponse(
        candidate_id=normalize_text(
            working_profile["candidate_id"]
        ),

        resume_id=normalize_text(
            working_profile["resume_id"]
        ),

        job_id=normalize_text(
            working_job["job_id"]
        ),

        job_title=(
            normalize_text(
                working_job.get("job_title")
            )
            or normalize_text(
                working_job.get("title")
            )
        ),

        company=normalize_text(
            working_job["company"]
        ),

        domain=(
            normalize_text(
                working_job.get("domain")
            )
            or None
        ),

        reference_year=reference_year,

        summary=summary,

        gaps=gaps,

        strengths=strengths,

        requirement_adjustments=adjustments,

        component_statuses=component_statuses,

        analysis_limitations=limitations,
    )