from copy import deepcopy

from app.job_experience_matcher import (
    match_job_experience,
)

from app.skill_gap_classifier import (
    classify_experience_gap,
)

from app.skill_gap_schema import SkillGapItem


results = []


def check(name, condition):

    success = bool(condition)

    results.append((name, success))

    print(
        f"[{'PASS' if success else 'FAIL'}] {name}"
    )


def expect_invalid(name, *args):

    try:

        classify_experience_gap(*args)

    except ValueError:

        check(name, True)

    else:

        check(name, False)


def make_profile(role, duration, responsibilities):

    return {
        "skills": [],
        "experience": [
            {
                "company": "Synthetic Test Organization",
                "role": role,
                "duration": duration,
                "responsibilities": responsibilities,
            }
        ],
        "projects": [],
    }


def make_job(requirement):

    return {
        "job_id": "TEST-EXP01",
        "job_title": "Software Engineering Intern",
        "experience_requirements": requirement,
    }


def main():

    results.clear()

    empty = {
        "skills": [],
        "experience": [],
        "projects": [],
    }

    experienced = make_profile(
        "Software Engineering Intern",
        "12 months",
        ["Developed Python applications."],
    )

    short = make_profile(
        "Software Engineering Intern",
        "2 months",
        ["Developed Python applications."],
    )

    unknown_duration = make_profile(
        "Software Engineering Intern",
        "",
        ["Developed Python applications."],
    )

    training = make_profile(
        "Software Engineering Intern",
        "12 months",
        ["Completed Python training."],
    )

    unrelated = make_profile(
        "Marketing Intern",
        "12 months",
        ["Prepared promotional campaigns."],
    )

    project = {
        "skills": ["Python"],
        "experience": [],
        "projects": [
            {
                "title": "Python Application",
                "category": "Software Development",
                "technologies": ["Python"],
            }
        ],
    }

    mandatory = (
        "6 months of Python experience required."
    )

    print("\n========== EXPERIENCE CLASSIFICATION ==========")

    cases = [
        (
            "Unspecified requirement",
            None,
            empty,
            None,
            None,
        ),
        (
            "No prior experience required",
            "No prior experience required.",
            empty,
            None,
            None,
        ),
        (
            "Sufficient relevant experience",
            mandatory,
            experienced,
            None,
            None,
        ),
        (
            "Missing mandatory experience",
            mandatory,
            empty,
            "missing_evidence",
            "high",
        ),
        (
            "Missing unspecified experience",
            "Experience in Python.",
            empty,
            "missing_evidence",
            "medium",
        ),
        (
            "Missing preferred experience",
            "Python experience is preferred.",
            empty,
            "missing_evidence",
            "low",
        ),
        (
            "Insufficient documented duration",
            mandatory,
            short,
            "partial_evidence",
            "high",
        ),
        (
            "Unknown documented duration",
            mandatory,
            unknown_duration,
            "partial_evidence",
            "high",
        ),
        (
            "Training equivalence",
            mandatory,
            training,
            "partial_evidence",
            "high",
        ),
        (
            "Unrelated experience",
            "Python experience required.",
            unrelated,
            "unverified",
            "high",
        ),
        (
            "Satisfied preferred experience",
            "Python experience is preferred.",
            experienced,
            None,
            None,
        ),
        (
            "Academic eligibility",
            "3 years college experience.",
            empty,
            "unverified",
            "medium",
        ),
        (
            "Internship commitment",
            "Dedicate 15-20 hours per week to the internship.",
            empty,
            "unverified",
            "medium",
        ),
        (
            "Age eligibility",
            "Required to be 18 years of age.",
            empty,
            "unverified",
            "medium",
        ),
        (
            "Zero minimum duration",
            "0 - 6 Months Experience Required",
            empty,
            "unverified",
            "medium",
        ),
        (
            "Project experience alternative",
            "Experience in Python or Python projects.",
            project,
            "partial_evidence",
            "medium",
        ),
        (
            "Knowledge or interest alternative",
            "Experience or interest in B2B payment systems.",
            empty,
            "unverified",
            "medium",
        ),
        (
            "Ambiguous non-experience statement",
            "Internship Duration: 6 months + PPO",
            empty,
            "unverified",
            "medium",
        ),
    ]

    for (
        name,
        requirement,
        profile,
        expected_status,
        expected_priority,
    ) in cases:

        job = make_job(requirement)

        original_profile = deepcopy(profile)
        original_job = deepcopy(job)

        comparison = match_job_experience(
            profile,
            job,
        )

        original_comparison = deepcopy(comparison)

        gap = classify_experience_gap(
            comparison,
            profile,
            job,
        )

        if expected_status is None:

            success = gap is None

        else:

            success = (
                isinstance(gap, SkillGapItem)
                and gap.category == "experience_gap"
                and gap.component == "experience"
                and gap.evidence_status == expected_status
                and gap.priority == expected_priority
                and gap.requirement == requirement
                and job["job_title"] in gap.role_importance
            )

        check(name, success)

        check(
            f"{name}: inputs unchanged",
            profile == original_profile
            and job == original_job
            and comparison == original_comparison,
        )


    print("\n========== EVIDENCE AND SCHEMA INTEGRITY ==========")

    job = make_job(mandatory)

    comparison = match_job_experience(
        short,
        job,
    )

    original_comparison = deepcopy(comparison)

    gap = classify_experience_gap(
        comparison,
        short,
        job,
    )

    repeat = classify_experience_gap(
        comparison,
        short,
        job,
    )

    check(
        "Relevant student evidence preserved",
        gap.student_evidence
        == comparison["matched_evidence"],
    )

    check(
        "Duration constraint preserved",
        "minimum_duration_not_confirmed"
        in gap.unresolved_constraints,
    )

    check(
        "Mandatory requirement level preserved",
        gap.requirement_level == "required",
    )

    check(
        "Experience gap is not a confirmed mismatch",
        gap.evidence_status != "confirmed_mismatch",
    )

    check(
        "Experience gap is not critical",
        gap.priority != "critical",
    )

    check(
        "Original job evidence retained",
        gap.job_evidence == [mandatory],
    )

    check(
        "Role-specific importance retained",
        job["job_title"] in gap.role_importance,
    )

    check(
        "Schema serialization successful",
        SkillGapItem.model_validate(
            gap.model_dump()
        ) == gap,
    )

    check(
        "Repeated classification deterministic",
        gap == repeat,
    )

    gap.student_evidence[0]["role"] = "Modified"

    check(
        "Returned evidence independently copied",
        comparison == original_comparison
        and gap != repeat,
    )


    print("\n========== INPUT VALIDATION ==========")

    expect_invalid(
        "Invalid comparison rejected",
        None,
        short,
        job,
    )

    expect_invalid(
        "Invalid profile rejected",
        comparison,
        None,
        job,
    )

    expect_invalid(
        "Invalid job rejected",
        comparison,
        short,
        None,
    )

    for status in [
        None,
        "",
        "mismatch",
        "evaluated",
    ]:

        expect_invalid(
            f"Unsupported status rejected: {status!r}",
            {**comparison, "status": status},
            short,
            job,
        )

    for preferred in [
        None,
        "true",
        1,
    ]:

        expect_invalid(
            f"Invalid preferred flag: {preferred!r}",
            {**comparison, "preferred": preferred},
            short,
            job,
        )

    for requirement in [
        None,
        "",
        "   ",
        123,
    ]:

        expect_invalid(
            f"Invalid requirement: {requirement!r}",
            {**comparison, "requirement": requirement},
            short,
            job,
        )

    expect_invalid(
        "Invalid matched evidence collection",
        {**comparison, "matched_evidence": {}},
        short,
        job,
    )

    expect_invalid(
        "Invalid profile experience collection",
        comparison,
        {**short, "experience": "Python"},
        job,
    )

    expect_invalid(
        "Invalid constraints collection",
        {**comparison, "unresolved_constraints": "duration"},
        short,
        job,
    )

    for duration in [
        -1,
        True,
        "6",
        float("inf"),
        float("nan"),
    ]:

        expect_invalid(
            f"Invalid minimum duration: {duration!r}",
            {**comparison, "minimum_months": duration},
            short,
            job,
        )

    expect_invalid(
        "Partial match without relevant evidence",
        {**comparison, "matched_evidence": []},
        short,
        job,
    )


    print("\n========== ADDITIONAL EDGE CASES ==========")

    exact_duration = make_profile(
        "Software Engineering Intern",
        "6 months",
        ["Developed Python applications."],
    )

    exact_comparison = match_job_experience(
        exact_duration,
        job,
    )

    check(
        "Exact minimum duration satisfies requirement",
        classify_experience_gap(
            exact_comparison,
            exact_duration,
            job,
        ) is None,
    )

    missing_comparison = match_job_experience(
        empty,
        job,
    )

    missing = classify_experience_gap(
        missing_comparison,
        empty,
        job,
    )

    check(
        "Missing evidence is not fabricated",
        missing.student_evidence == [],
    )

    check(
        "Missing evidence constraint preserved",
        "relevant_experience_evidence_missing"
        in missing.unresolved_constraints,
    )

    check(
        "Missing evidence explanation avoids rejection",
        "does not establish" in missing.explanation,
    )

    check(
        "Experience skill type is not applicable",
        missing.skill_type == "not_applicable",
    )

    check(
        "Recommendations initially empty",
        missing.recommendations == [],
    )

    check(
        "Stable gap identifier",
        missing.gap_id
        == classify_experience_gap(
            missing_comparison,
            empty,
            job,
        ).gap_id,
    )

    check(
        "Standard title field supported",
        "Research Intern"
        in classify_experience_gap(
            missing_comparison,
            empty,
            {"title": "Research Intern"},
        ).role_importance,
    )

    check(
        "Missing title receives safe fallback",
        "the selected role"
        in classify_experience_gap(
            missing_comparison,
            empty,
            {},
        ).role_importance,
    )

    normalized = classify_experience_gap(
        {
            **missing_comparison,
            "requirement":
                "  6 months   of Python experience required. ",
        },
        empty,
        job,
    )

    check(
        "Whitespace normalization preserves gap identity",
        normalized == missing,
    )

    duplicate_evidence = classify_experience_gap(
        {
            **comparison,
            "matched_evidence":
                comparison["matched_evidence"] * 2,
        },
        short,
        job,
    )

    check(
        "Duplicate student evidence removed",
        duplicate_evidence.student_evidence
        == repeat.student_evidence,
    )

    duplicate_constraints = classify_experience_gap(
        {
            **comparison,
            "unresolved_constraints":
                comparison["unresolved_constraints"] * 2,
        },
        short,
        job,
    )

    check(
        "Duplicate constraints removed",
        duplicate_constraints.unresolved_constraints
        == repeat.unresolved_constraints,
    )

    check(
        "Original M2 match ratio preserved",
        comparison["match_ratio"]
        == original_comparison["match_ratio"],
    )


    print("\n========== CONSERVATIVE CLASSIFICATION ==========")

    domain_review = classify_experience_gap(
        {
            **comparison,
            "unresolved_constraints": [
                "domain_alignment_unverified"
            ],
        },
        short,
        job,
    )

    check(
        "Unverified domain alignment preserved",
        domain_review.evidence_status == "unverified",
    )

    preferred_job = make_job(
        "6 months of Python experience is preferred."
    )

    preferred_comparison = match_job_experience(
        short,
        preferred_job,
    )

    preferred_gap = classify_experience_gap(
        preferred_comparison,
        short,
        preferred_job,
    )

    check(
        "Partial preferred experience receives low priority",
        preferred_gap is not None
        and preferred_gap.priority == "low"
        and preferred_gap.evidence_status
        == "partial_evidence",
    )

    conflicting = classify_experience_gap(
        {
            **comparison,
            "preferred": True,
        },
        short,
        job,
    )

    check(
        "Conflicting requirement levels remain unverified",
        conflicting.evidence_status == "unverified"
        and conflicting.requirement_level == "unknown"
        and conflicting.priority == "medium",
    )

    project_job = make_job(
        "Experience in Python or Python projects."
    )

    project_comparison = match_job_experience(
        project,
        project_job,
    )

    project_gap = classify_experience_gap(
        project_comparison,
        project,
        project_job,
    )

    check(
        "Project evidence is retained",
        project_gap.student_evidence
        == project_comparison["matched_evidence"],
    )

    check(
        "Project alternative constraint preserved",
        "project_or_coursework_alternative"
        in project_gap.unresolved_constraints,
    )

    check(
        "Alternative does not become mandatory rejection",
        project_gap.requirement_level == "unknown"
        and project_gap.priority == "medium",
    )


    print("\n========== TEST SUMMARY ==========")

    passed = sum(
        success
        for _, success in results
    )

    total = len(results)

    failed = total - passed

    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    if failed:

        print("\nFailed checks:")

        for name, success in results:

            if not success:
                print(f" - {name}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
