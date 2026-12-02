from copy import deepcopy

from app.job_resume_matcher import compare_skills

from app.skill_gap_schema import SkillGapItem

from app.skill_gap_qualification import (
    classify_qualification_gap,
    classify_job_qualifications,
)


results = []


def check(name, condition):

    passed = bool(condition)

    results.append((name, passed))

    print(
        f"[{'PASS' if passed else 'FAIL'}] {name}"
    )


def expect_invalid(name, function, *args):

    try:

        function(*args)

    except ValueError:

        check(name, True)

    else:

        check(name, False)


def main():

    results.clear()

    profile = {
        "skills": [
            "Python",
            "SQL",
            "Problem-Solving",
        ],
        "skill_evidence": [
            {
                "skill": "Python",
                "sources": [
                    {
                        "source": "explicit_skill",
                        "detail": "Programming Languages",
                    }
                ],
            }
        ],
    }

    job = {
        "job_id": "TEST-Q03",
        "job_title": "Software Engineering Intern",
        "qualifications": [
            "Knowledge of Python.",
            "Docker is required.",
            "Kotlin is required.",
            "Kotlin is preferred.",
            "Strong problem-solving skills and a humble attitude.",
            "Currently enrolled in a university.",
            "Previous internship experience.",
            "CCNA certification is required.",
            "Availability to commit to the internship schedule.",
            "$20 - $30 an hour",
            "Knowledge of SQL.",
            "Kotlin is not required.",
            "  Kotlin   is required.  ",
            "KNOWLEDGE OF PYTHON.",
        ],
    }

    comparison = {
        "components": {
            "required_skills": compare_skills(
                profile["skills"],
                ["Python", "Docker", "Problem-Solving"],
            ),
            "preferred_skills": compare_skills(
                profile["skills"],
                ["AWS"],
            ),
        }
    }

    original_profile = deepcopy(profile)
    original_job = deepcopy(job)
    original_comparison = deepcopy(comparison)


    print("\n========== INDIVIDUAL QUALIFICATION GAPS ==========")

    cases = [
        ("Knowledge of Python.", None, None),
        ("Docker is required.", None, None),
        ("$20 - $30 an hour", None, None),
        ("Knowledge of Kotlin.", "missing_evidence", "medium"),
        ("Kotlin is required.", "missing_evidence", "high"),
        ("Kotlin is preferred.", "missing_evidence", "low"),
        ("Knowledge of SQL.", None, None),
        ("Proficiency in SQL.", "unverified", "medium"),
        (
            "Strong problem-solving skills and a humble attitude.",
            "unverified",
            "medium",
        ),
        (
            "Advanced knowledge of Python.",
            "unverified",
            "medium",
        ),
        (
            "Contributions to well-used open-source projects.",
            "unverified",
            "medium",
        ),
        ("AWS is required.", "unverified", "medium"),
        ("Currently enrolled in a university.", None, None),
        ("Previous internship experience.", None, None),
        ("CCNA certification is required.", None, None),
        (
            "Availability to commit to the internship schedule.",
            None,
            None,
        ),
        (
            "Bachelor's degree or equivalent experience.",
            "unverified",
            "medium",
        ),
        ("Kotlin is not required.", None, None),
        (
            "Python is not required but Kotlin is required.",
            "unverified",
            "medium",
        ),
    ]

    for statement, expected_status, expected_priority in cases:

        gap = classify_qualification_gap(
            statement,
            profile,
            job,
            comparison,
        )

        if expected_status is None:

            success = gap is None

        else:

            success = (
                isinstance(gap, SkillGapItem)
                and gap.category == "qualification_gap"
                and gap.component == "qualifications"
                and gap.evidence_status == expected_status
                and gap.priority == expected_priority
                and gap.requirement == statement
                and job["job_title"] in gap.role_importance
            )

        check(statement, success)


    print("\n========== INDIVIDUAL IMMUTABILITY ==========")

    check(
        "Student profile unchanged",
        profile == original_profile,
    )

    check(
        "Job posting unchanged",
        job == original_job,
    )

    check(
        "M2 comparison unchanged",
        comparison == original_comparison,
    )


    print("\n========== JOB-LEVEL QUALIFICATION ASSESSMENT ==========")

    result = classify_job_qualifications(
        profile,
        job,
        comparison,
    )

    empty = classify_job_qualifications(
        profile,
        {"qualifications": []},
        comparison,
    )

    repeat = classify_job_qualifications(
        profile,
        job,
        comparison,
    )

    expected_summary = {
        "total_statements": 14,
        "unique_statements": 12,
        "duplicate_statements": 2,
        "gap_count": 3,
        "delegated_count": 4,
        "covered_count": 2,
        "ignored_count": 1,
        "no_gap_count": 2,
    }

    checks = [
        (
            "Job qualification assessment completed",
            result["status"] == "assessed",
        ),
        (
            "All summary counts correct",
            result["summary"] == expected_summary,
        ),
        (
            "Every unique statement assessed",
            len(result["assessments"]) == 12,
        ),
        (
            "Duplicate gap identifiers prevented",
            len({
                gap.gap_id
                for gap in result["gaps"]
            }) == 3,
        ),
        (
            "Priority ordering preserved",
            [
                gap.priority
                for gap in result["gaps"]
            ] == ["high", "medium", "low"],
        ),
        (
            "Mandatory qualification retained",
            result["gaps"][0].requirement
            == "Kotlin is required.",
        ),
        (
            "All specialized routes preserved",
            {
                record["route"]
                for record in result[
                    "delegated_requirements"
                ]
            } == {
                "education",
                "experience",
                "certification",
                "eligibility",
            },
        ),
        (
            "Delegated requirements remain pending",
            all(
                record["assessment_status"]
                == "pending_specialized_assessment"
                for record in result[
                    "delegated_requirements"
                ]
            ),
        ),
        (
            "Covered missing skill creates no duplicate",
            "Docker is required."
            in result["covered_requirements"],
        ),
        (
            "Supported uncovered skill creates no gap",
            "Knowledge of SQL."
            in result["no_gap_statements"],
        ),
        (
            "Standalone negated requirement creates no gap",
            "Kotlin is not required."
            in result["no_gap_statements"],
        ),
        (
            "Empty qualification status correct",
            empty["status"] == "not_specified",
        ),
        (
            "Empty assessment has no gaps",
            empty["gaps"] == [],
        ),
        (
            "Empty assessment summary is zero",
            all(
                count == 0
                for count in empty["summary"].values()
            ),
        ),
        (
            "Repeated assessment deterministic",
            result == repeat,
        ),
        (
            "Job-level student profile unchanged",
            profile == original_profile,
        ),
        (
            "Job-level posting unchanged",
            job == original_job,
        ),
        (
            "Job-level M2 comparison unchanged",
            comparison == original_comparison,
        ),
    ]

    for name, condition in checks:

        check(name, condition)


    print("\n========== EVIDENCE AND SCHEMA INTEGRITY ==========")

    missing = classify_qualification_gap(
        "Kotlin is required.",
        profile,
        job,
        comparison,
    )

    advanced = classify_qualification_gap(
        "Advanced knowledge of Python.",
        profile,
        job,
        comparison,
    )

    mixed = classify_qualification_gap(
        "Bachelor's degree or equivalent experience.",
        profile,
        job,
        comparison,
    )

    check(
        "Mandatory requirement level preserved",
        missing.requirement_level == "required",
    )

    check(
        "Technical skill type preserved",
        missing.skill_type == "technical",
    )

    check(
        "Original job evidence retained",
        missing.job_evidence == ["Kotlin is required."],
    )

    check(
        "Missing evidence is not fabricated",
        missing.student_evidence == [],
    )

    check(
        "Missing evidence constraint retained",
        "qualification_skill_evidence_missing"
        in missing.unresolved_constraints,
    )

    check(
        "Missing evidence is not a confirmed deficiency",
        "does not establish"
        in missing.explanation,
    )

    check(
        "Existing student evidence retained",
        advanced.student_evidence
        == profile["skill_evidence"],
    )

    check(
        "Mixed qualification constraint retained",
        "mixed_qualification_criteria"
        in mixed.unresolved_constraints,
    )

    check(
        "Recommendations initially empty",
        missing.recommendations == [],
    )

    check(
        "Gap survives schema serialization",
        SkillGapItem.model_validate(
            missing.model_dump()
        ) == missing,
    )

    check(
        "Qualification gaps never confirm mismatch",
        all(
            gap.evidence_status != "confirmed_mismatch"
            for gap in result["gaps"]
        ),
    )

    check(
        "Qualification gaps never receive critical priority",
        all(
            gap.priority != "critical"
            for gap in result["gaps"]
        ),
    )


    print("\n========== DELEGATION INTEGRITY ==========")

    delegated = {
        record["route"]: record
        for record in result["delegated_requirements"]
    }

    check(
        "Certification skill retained",
        delegated["certification"]["recognized_skills"]
        == ["CCNA"],
    )

    check(
        "Mandatory certification level retained",
        delegated["certification"]["requirement_level"]
        == "required",
    )

    check(
        "Existing certification is not a future goal",
        delegated["certification"][
            "future_certification_mention"
        ] is False,
    )

    check(
        "Education statement preserved",
        delegated["education"]["statement"]
        == "Currently enrolled in a university.",
    )

    check(
        "Experience statement preserved",
        delegated["experience"]["statement"]
        == "Previous internship experience.",
    )

    check(
        "Eligibility statement preserved",
        delegated["eligibility"]["statement"]
        == "Availability to commit to the internship schedule.",
    )


    print("\n========== INPUT VALIDATION ==========")

    for statement in [None, "", "   ", 123, [], {}]:

        expect_invalid(
            f"Invalid statement rejected: {statement!r}",
            classify_qualification_gap,
            statement,
            profile,
            job,
            comparison,
        )

    expect_invalid(
        "Invalid individual profile rejected",
        classify_qualification_gap,
        "Knowledge of Kotlin.",
        None,
        job,
        comparison,
    )

    expect_invalid(
        "Invalid individual job rejected",
        classify_qualification_gap,
        "Knowledge of Kotlin.",
        profile,
        None,
        comparison,
    )

    expect_invalid(
        "Invalid individual comparison rejected",
        classify_qualification_gap,
        "Knowledge of Kotlin.",
        profile,
        job,
        None,
    )

    expect_invalid(
        "Invalid profile skills rejected",
        classify_qualification_gap,
        "Knowledge of Kotlin.",
        {"skills": "Python"},
        job,
        comparison,
    )

    expect_invalid(
        "Invalid job-level profile rejected",
        classify_job_qualifications,
        None,
        job,
        comparison,
    )

    expect_invalid(
        "Invalid job-level posting rejected",
        classify_job_qualifications,
        profile,
        None,
        comparison,
    )

    expect_invalid(
        "Invalid job-level comparison rejected",
        classify_job_qualifications,
        profile,
        job,
        None,
    )

    for qualifications in [
        None,
        "Knowledge of Python.",
        {},
        [None],
        [""],
        ["   "],
        [123],
    ]:

        expect_invalid(
            f"Invalid qualification collection: {qualifications!r}",
            classify_job_qualifications,
            profile,
            {"qualifications": qualifications},
            comparison,
        )


    print("\n========== ADDITIONAL EDGE CASES ==========")

    absent = classify_job_qualifications(
        profile,
        {},
        comparison,
    )

    check(
        "Absent qualifications treated as unspecified",
        absent["status"] == "not_specified",
    )

    expect_invalid(
        "Empty qualifications still validate comparison",
        classify_job_qualifications,
        profile,
        {"qualifications": []},
        {},
    )

    title_gap = classify_qualification_gap(
        "Kotlin is required.",
        profile,
        {"title": "Research Intern"},
        comparison,
    )

    check(
        "Standard title field supported",
        "Research Intern" in title_gap.role_importance,
    )

    fallback_gap = classify_qualification_gap(
        "Kotlin is required.",
        profile,
        {},
        comparison,
    )

    check(
        "Missing title receives safe fallback",
        "the selected role"
        in fallback_gap.role_importance,
    )

    normalized = classify_qualification_gap(
        "  Kotlin   is required.  ",
        profile,
        job,
        comparison,
    )

    check(
        "Whitespace normalization preserves gap identity",
        normalized == missing,
    )

    future = classify_job_qualifications(
        profile,
        {
            "qualifications": [
                "Willing to work towards industry certifications such as CCNA."
            ]
        },
        comparison,
    )

    check(
        "Future certification remains delegated",
        future["gaps"] == []
        and len(future["delegated_requirements"]) == 1,
    )

    check(
        "Future certification flag retained",
        future["delegated_requirements"][0][
            "future_certification_mention"
        ] is True,
    )


    print("\n========== DEEP COPY AND STABLE OUTPUT ==========")

    advanced.student_evidence[0]["sources"][0][
        "detail"
    ] = "Modified"

    check(
        "Returned student evidence independently copied",
        profile == original_profile,
    )

    delegated["certification"][
        "recognized_skills"
    ].append("Modified")

    check(
        "Repeated delegation records independent",
        result != repeat,
    )

    check(
        "Repeated certification evidence unchanged",
        next(
            record
            for record in repeat[
                "delegated_requirements"
            ]
            if record["route"] == "certification"
        )["recognized_skills"] == ["CCNA"],
    )

    check(
        "Original M2 match ratio preserved",
        comparison["components"]["required_skills"][
            "match_ratio"
        ] == original_comparison["components"][
            "required_skills"
        ]["match_ratio"],
    )

    check(
        "Stable gap identifier across repeated calls",
        classify_qualification_gap(
            "Kotlin is required.",
            profile,
            job,
            comparison,
        ).gap_id == missing.gap_id,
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
