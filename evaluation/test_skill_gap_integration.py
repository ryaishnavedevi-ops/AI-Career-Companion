from copy import deepcopy

from app.job_resume_matcher import compare_skills

from app.skill_gap_classifier import (
    classify_skill_gaps,
    classify_skill_component,
)

from app.skill_gap_schema import SkillGapItem


results = []


def check(name, condition):

    passed = bool(condition)

    results.append((name, passed))

    print(
        f"[{'PASS' if passed else 'FAIL'}] {name}"
    )


def evidence(skill, kind, detail):

    return {
        "skill": skill,
        "sources": [
            {
                "source": kind,
                "detail": detail,
            }
        ],
    }


def build_comparison(
    profile,
    required,
    preferred,
    required_alternatives=None,
):

    return {
        "components": {
            "required_skills": compare_skills(
                profile["skills"],
                required,
                alternative_groups=required_alternatives,
            ),
            "preferred_skills": compare_skills(
                profile["skills"],
                preferred,
            ),
        }
    }


def expect_invalid(name, function, *args, **kwargs):

    try:

        function(*args, **kwargs)

    except ValueError:

        check(name, True)

    else:

        check(name, False)


def main():

    results.clear()

    profile = {
        "skills": ["Python", "SQL", "Git"],
        "skill_evidence": [
            evidence(
                "Python",
                "project_technology",
                "AI Resume Analyzer",
            ),
            evidence(
                "SQL",
                "explicit_skill",
                "Databases",
            ),
            evidence(
                "Git",
                "explicit_skill",
                "Development Tools",
            ),
        ],
    }

    job = {
        "job_id": "TEST001",
        "title": "Software Engineering Intern",
        "company": "Example Company",
        "required_skills": [
            "Python",
            "SQL",
            "Docker",
        ],
        "preferred_skills": [
            "AWS",
            "Git",
        ],
    }

    comparison = build_comparison(
        profile,
        job["required_skills"],
        job["preferred_skills"],
    )

    original_profile = deepcopy(profile)
    original_job = deepcopy(job)
    original_comparison = deepcopy(comparison)


    print("\n========== ANALYSIS MODES ==========")

    default_gaps = classify_skill_gaps(
        profile,
        job,
        comparison,
    )

    missing_gaps = classify_skill_gaps(
        profile,
        job,
        comparison,
        include_partial_evidence=False,
    )

    combined_gaps = classify_skill_gaps(
        profile,
        job,
        comparison,
        include_partial_evidence=True,
    )

    check(
        "Default mode preserves missing-only behavior",
        default_gaps == missing_gaps,
    )

    check(
        "Missing-only mode produces two gaps",
        len(missing_gaps) == 2,
    )

    check(
        "Missing-only requirements are correct",
        {gap.requirement for gap in missing_gaps}
        == {"Docker", "AWS"},
    )

    check(
        "Combined mode produces four gaps",
        len(combined_gaps) == 4,
    )

    check(
        "Combined requirements are correct",
        {gap.requirement for gap in combined_gaps}
        == {"Docker", "SQL", "AWS", "Git"},
    )

    check(
        "All combined gaps are validated schema objects",
        all(
            isinstance(gap, SkillGapItem)
            for gap in combined_gaps
        ),
    )

    check(
        "Practically supported Python excluded",
        all(
            gap.requirement != "Python"
            for gap in combined_gaps
        ),
    )

    check(
        "Combined mode preserves original missing gaps",
        [
            gap
            for gap in combined_gaps
            if gap.category != "partial_skill_evidence"
        ] == missing_gaps,
    )


    print("\n========== CATEGORY AND PRIORITY ==========")

    lookup = {
        gap.requirement: gap
        for gap in combined_gaps
    }

    check(
        "Docker remains critical skill gap",
        lookup["Docker"].category
        == "critical_skill_gap",
    )

    check(
        "Docker retains high priority",
        lookup["Docker"].priority == "high",
    )

    check(
        "SQL classified as partial evidence",
        lookup["SQL"].category
        == "partial_skill_evidence",
    )

    check(
        "SQL receives medium priority",
        lookup["SQL"].priority == "medium",
    )

    check(
        "AWS remains preferred skill gap",
        lookup["AWS"].category
        == "preferred_skill_gap",
    )

    check(
        "AWS retains medium priority",
        lookup["AWS"].priority == "medium",
    )

    check(
        "Git classified as partial evidence",
        lookup["Git"].category
        == "partial_skill_evidence",
    )

    check(
        "Git receives low priority",
        lookup["Git"].priority == "low",
    )

    check(
        "Combined gaps follow expected priority order",
        [gap.requirement for gap in combined_gaps]
        == ["Docker", "SQL", "AWS", "Git"],
    )

    check(
        "Exactly two missing evidence gaps",
        sum(
            gap.evidence_status == "missing_evidence"
            for gap in combined_gaps
        ) == 2,
    )

    check(
        "Exactly two partial evidence gaps",
        sum(
            gap.evidence_status == "partial_evidence"
            for gap in combined_gaps
        ) == 2,
    )

    check(
        "No confirmed mismatch fabricated",
        all(
            gap.evidence_status != "confirmed_mismatch"
            for gap in combined_gaps
        ),
    )

    check(
        "Skill type classification integrated",
        all(
            gap.skill_type == "technical"
            for gap in combined_gaps
        ),
    )


    print("\n========== ALTERNATIVE REQUIREMENTS ==========")

    alternatives = [
        {
            "skills": ["Python", "Java"],
            "source_text": (
                "Knowledge of Python or Java is required."
            ),
        }
    ]

    alternative_comparison = build_comparison(
        profile,
        ["Python", "Java", "Docker"],
        [],
        required_alternatives=alternatives,
    )

    alternative_gaps = classify_skill_gaps(
        profile,
        job,
        alternative_comparison,
        include_partial_evidence=True,
    )

    check(
        "Practically supported alternative produces no gap",
        len(alternative_gaps) == 1
        and alternative_gaps[0].requirement == "Docker",
    )

    limited_profile = {
        "skills": ["Python"],
        "skill_evidence": [
            evidence(
                "Python",
                "explicit_skill",
                "Programming Languages",
            )
        ],
    }

    limited_comparison = build_comparison(
        limited_profile,
        ["Python", "Java"],
        [],
        required_alternatives=alternatives,
    )

    limited_gaps = classify_skill_gaps(
        limited_profile,
        job,
        limited_comparison,
        include_partial_evidence=True,
    )

    check(
        "Limited alternative creates exactly one gap",
        len(limited_gaps) == 1,
    )

    check(
        "Limited alternative is partial, not missing",
        limited_gaps[0].category
        == "partial_skill_evidence",
    )

    check(
        "Alternative options remain intact",
        set(limited_gaps[0].alternative_options)
        == {"Python", "Java"},
    )

    check(
        "Only satisfied option reported as matched",
        limited_gaps[0].matched_options
        == ["Python"],
    )

    empty_profile = {
        "skills": [],
        "skill_evidence": [],
    }

    empty_comparison = build_comparison(
        empty_profile,
        ["Python", "Java"],
        [],
        required_alternatives=alternatives,
    )

    empty_gaps = classify_skill_gaps(
        empty_profile,
        job,
        empty_comparison,
        include_partial_evidence=True,
    )

    check(
        "Unsatisfied alternative produces one missing gap",
        len(empty_gaps) == 1
        and empty_gaps[0].category
        == "critical_skill_gap",
    )


    print("\n========== EDGE CASES ==========")

    no_requirements = build_comparison(
        profile,
        [],
        [],
    )

    check(
        "Unspecified requirements produce no gaps",
        classify_skill_gaps(
            profile,
            job,
            no_requirements,
            include_partial_evidence=True,
        ) == [],
    )

    practical_comparison = build_comparison(
        profile,
        ["Python"],
        [],
    )

    check(
        "Fully supported requirement produces no gaps",
        classify_skill_gaps(
            profile,
            job,
            practical_comparison,
            include_partial_evidence=True,
        ) == [],
    )

    unverified_profile = {
        "skills": ["Python"],
        "skill_evidence": [],
    }

    unverified_comparison = build_comparison(
        unverified_profile,
        ["Python"],
        [],
    )

    unverified_gaps = classify_skill_gaps(
        unverified_profile,
        job,
        unverified_comparison,
        include_partial_evidence=True,
    )

    check(
        "Unverified matched skill produces one evidence gap",
        len(unverified_gaps) == 1
        and unverified_gaps[0].evidence_status
        == "unverified",
    )

    credential_profile = {
        "skills": ["CCNA"],
        "skill_evidence": [
            evidence(
                "CCNA",
                "certification",
                "Cisco CCNA",
            )
        ],
    }

    credential_comparison = build_comparison(
        credential_profile,
        ["CCNA"],
        [],
    )

    check(
        "Matched credential deferred to certification analysis",
        classify_skill_gaps(
            credential_profile,
            job,
            credential_comparison,
            include_partial_evidence=True,
        ) == [],
    )

    soft_profile = {
        "skills": [],
        "skill_evidence": [],
    }

    soft_comparison = build_comparison(
        soft_profile,
        ["Communication"],
        [],
    )

    soft_gaps = classify_skill_gaps(
        soft_profile,
        job,
        soft_comparison,
        include_partial_evidence=True,
    )

    check(
        "Soft skill categorization integrated",
        len(soft_gaps) == 1
        and soft_gaps[0].skill_type == "soft",
    )


    print("\n========== INPUT VALIDATION ==========")

    for invalid_value in [
        None,
        "true",
        1,
        [],
    ]:

        expect_invalid(
            f"Invalid analysis mode rejected: {invalid_value!r}",
            classify_skill_gaps,
            profile,
            job,
            comparison,
            include_partial_evidence=invalid_value,
        )

    expect_invalid(
        "Component classifier rejects invalid analysis mode",
        classify_skill_component,
        comparison["components"]["required_skills"],
        "required_skills",
        profile,
        job,
        include_partial_evidence="yes",
    )


    print("\n========== DETERMINISM AND IMMUTABILITY ==========")

    repeated = classify_skill_gaps(
        profile,
        job,
        comparison,
        include_partial_evidence=True,
    )

    check(
        "Repeated combined analysis is deterministic",
        combined_gaps == repeated,
    )

    check(
        "All combined gap identifiers are unique",
        len({
            gap.gap_id
            for gap in combined_gaps
        }) == len(combined_gaps),
    )

    check(
        "No duplicate component requirements",
        len({
            (gap.component, gap.requirement)
            for gap in combined_gaps
        }) == len(combined_gaps),
    )

    check(
        "Student profile remains unchanged",
        profile == original_profile,
    )

    check(
        "Job posting remains unchanged",
        job == original_job,
    )

    check(
        "M2 comparison remains unchanged",
        comparison == original_comparison,
    )

    check(
        "Required skill match ratio preserved",
        abs(
            comparison["components"]
            ["required_skills"]["match_ratio"]
            - (2 / 3)
        ) < 1e-9,
    )

    check(
        "Preferred skill match ratio preserved",
        comparison["components"]
        ["preferred_skills"]["match_ratio"] == 0.5,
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

        print("\nFailed tests:")

        for name, success in results:

            if not success:
                print(f" - {name}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
