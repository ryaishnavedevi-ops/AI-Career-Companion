from copy import deepcopy

from app.job_resume_matcher import compare_skills

from app.skill_gap_classifier import (
    classify_missing_skill_requirement,
    classify_skill_component,
    classify_skill_gaps,
)

from app.skill_gap_schema import SkillGapItem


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


def build_comparison(
    student_skills,
    required_skills,
    preferred_skills,
    required_alternatives=None,
    preferred_alternatives=None,
):

    return {
        "components": {
            "required_skills": compare_skills(
                student_skills,
                required_skills,
                alternative_groups=required_alternatives,
            ),
            "preferred_skills": compare_skills(
                student_skills,
                preferred_skills,
                alternative_groups=preferred_alternatives,
            ),
        }
    }


def main():

    results.clear()

    profile = {
        "skills": [
            "Python",
            "SQL",
            "Git",
        ],
        "skill_evidence": [
            {
                "skill": "Python",
                "sources": [
                    {
                        "source": "project_technology",
                        "detail": "Analytics Dashboard",
                    }
                ],
            }
        ],
    }

    job = {
        "job_id": "TEST001",
        "title": "Software Engineering Intern",
        "company": "Example Company",
        "required_skills": [
            "Python",
            "Docker",
            "SQL",
        ],
        "preferred_skills": [
            "AWS",
            "Git",
        ],
    }

    print("\n========== BASIC SKILL CLASSIFICATION ==========")

    comparison = build_comparison(
        profile["skills"],
        job["required_skills"],
        job["preferred_skills"],
    )

    gaps = classify_skill_gaps(
        profile,
        job,
        comparison,
    )

    check(
        "Exactly two missing skill gaps detected",
        len(gaps) == 2,
    )

    check(
        "All gaps are validated schema objects",
        all(
            isinstance(gap, SkillGapItem)
            for gap in gaps
        ),
    )

    check(
        "Correct missing requirements detected",
        {gap.requirement for gap in gaps}
        == {"Docker", "AWS"},
    )

    docker_gap = next(
        gap for gap in gaps
        if gap.requirement == "Docker"
    )

    aws_gap = next(
        gap for gap in gaps
        if gap.requirement == "AWS"
    )

    check(
        "Docker classified as required skill gap",
        docker_gap.category == "critical_skill_gap",
    )

    check(
        "Required skill gap receives high priority",
        docker_gap.priority == "high",
    )

    check(
        "Required skill component preserved",
        docker_gap.component == "required_skills",
    )

    check(
        "Required skill level preserved",
        docker_gap.requirement_level == "required",
    )

    check(
        "AWS classified as preferred skill gap",
        aws_gap.category == "preferred_skill_gap",
    )

    check(
        "Preferred skill receives medium priority",
        aws_gap.priority == "medium",
    )

    check(
        "Preferred skill level preserved",
        aws_gap.requirement_level == "preferred",
    )

    check(
        "Missing evidence status assigned",
        all(
            gap.evidence_status == "missing_evidence"
            for gap in gaps
        ),
    )

    check(
        "Satisfied skills excluded",
        not any(
            gap.requirement in [
                "Python",
                "SQL",
                "Git",
            ]
            for gap in gaps
        ),
    )

    check(
        "Required gap appears before preferred gap",
        [gap.requirement for gap in gaps]
        == ["Docker", "AWS"],
    )

    check(
        "Role title included in explanations",
        all(
            job["title"] in gap.role_importance
            for gap in gaps
        ),
    )

    check(
        "Missing evidence does not imply confirmed mismatch",
        all(
            gap.evidence_status != "confirmed_mismatch"
            for gap in gaps
        ),
    )


    print("\n========== ALTERNATIVE REQUIREMENTS ==========")

    alternatives = [
        {
            "skills": [
                "Python",
                "Java",
            ],
            "source_text": (
                "Knowledge of Python or Java is required."
            ),
        }
    ]

    alternative_comparison = build_comparison(
        profile["skills"],
        ["Python", "Java", "Docker"],
        [],
        required_alternatives=alternatives,
    )

    print(
        "M2 alternative requirement results:",
        alternative_comparison["components"]
        ["required_skills"]["requirement_results"],
    )

    alternative_gaps = classify_skill_gaps(
        profile,
        job,
        alternative_comparison,
    )

    check(
        "Satisfied alternative produces no gap",
        len(alternative_gaps) == 1
        and alternative_gaps[0].requirement == "Docker",
    )

    check(
        "Unselected Java alternative is not a missing skill",
        not any(
            gap.requirement == "Java"
            for gap in alternative_gaps
        ),
    )

    empty_profile = {
        "skills": [],
        "skill_evidence": [],
    }

    missing_alternative_comparison = build_comparison(
        [],
        ["Python", "Java"],
        [],
        required_alternatives=alternatives,
    )

    missing_alternative_gaps = classify_skill_gaps(
        empty_profile,
        job,
        missing_alternative_comparison,
    )

    check(
        "Unsatisfied alternative creates exactly one gap",
        len(missing_alternative_gaps) == 1,
    )

    if len(missing_alternative_gaps) == 1:

        alternative_gap = missing_alternative_gaps[0]

        check(
            "Both alternative options preserved",
            set(alternative_gap.alternative_options)
            == {"Python", "Java"},
        )

        check(
            "No matched alternative options reported",
            alternative_gap.matched_options == [],
        )

        check(
            "Alternative source text preserved",
            alternatives[0]["source_text"]
            in alternative_gap.job_evidence,
        )

        check(
            "Alternative requirement receives high priority",
            alternative_gap.priority == "high",
        )

        check(
            "Alternative explanation identifies one-option rule",
            "At least one option"
            in alternative_gap.explanation,
        )

    else:

        for name in [
            "Both alternative options preserved",
            "No matched alternative options reported",
            "Alternative source text preserved",
            "Alternative requirement receives high priority",
            "Alternative explanation identifies one-option rule",
        ]:
            check(name, False)


    print("\n========== EDGE CASES ==========")

    fully_matched = build_comparison(
        profile["skills"],
        ["Python", "SQL"],
        ["Git"],
    )

    check(
        "Fully matched requirements produce no gaps",
        classify_skill_gaps(
            profile,
            job,
            fully_matched,
        ) == [],
    )

    no_requirements = build_comparison(
        profile["skills"],
        [],
        [],
    )

    check(
        "Unspecified requirements produce no gaps",
        classify_skill_gaps(
            profile,
            job,
            no_requirements,
        ) == [],
    )

    no_student_skills = build_comparison(
        [],
        ["Python", "Docker"],
        ["AWS"],
    )

    check(
        "Empty student skills produce all applicable gaps",
        len(
            classify_skill_gaps(
                empty_profile,
                job,
                no_student_skills,
            )
        ) == 3,
    )

    preferred_only = build_comparison(
        profile["skills"],
        [],
        ["Docker"],
    )

    preferred_gaps = classify_skill_gaps(
        profile,
        job,
        preferred_only,
    )

    check(
        "Preferred-only job produces preferred gap",
        len(preferred_gaps) == 1
        and preferred_gaps[0].category
        == "preferred_skill_gap",
    )

    required_only = build_comparison(
        profile["skills"],
        ["Docker"],
        [],
    )

    required_gaps = classify_skill_gaps(
        profile,
        job,
        required_only,
    )

    check(
        "Required-only job produces required gap",
        len(required_gaps) == 1
        and required_gaps[0].category
        == "critical_skill_gap",
    )


    print("\n========== INPUT VALIDATION ==========")

    expect_invalid(
        "Invalid profile rejected",
        classify_skill_gaps,
        None,
        job,
        comparison,
    )

    expect_invalid(
        "Invalid job rejected",
        classify_skill_gaps,
        profile,
        None,
        comparison,
    )

    expect_invalid(
        "Invalid comparison rejected",
        classify_skill_gaps,
        profile,
        job,
        None,
    )

    expect_invalid(
        "Missing comparison components rejected",
        classify_skill_gaps,
        profile,
        job,
        {},
    )

    expect_invalid(
        "Missing required skill component rejected",
        classify_skill_gaps,
        profile,
        job,
        {
            "components": {
                "preferred_skills": {
                    "status": "not_specified",
                }
            }
        },
    )

    expect_invalid(
        "Unsupported skill component rejected",
        classify_skill_component,
        {},
        "education",
        profile,
        job,
    )

    expect_invalid(
        "Unsupported component status rejected",
        classify_skill_component,
        {"status": "invalid"},
        "required_skills",
        profile,
        job,
    )

    expect_invalid(
        "Missing requirement results rejected",
        classify_skill_component,
        {"status": "evaluated"},
        "required_skills",
        profile,
        job,
    )

    expect_invalid(
        "Invalid satisfaction flag rejected",
        classify_missing_skill_requirement,
        {"satisfied": "false"},
        "required_skills",
        profile,
        job,
    )

    expect_invalid(
        "Unsupported requirement type rejected",
        classify_missing_skill_requirement,
        {
            "satisfied": False,
            "type": "unsupported",
        },
        "required_skills",
        profile,
        job,
    )

    expect_invalid(
        "Contradictory matched options rejected",
        classify_missing_skill_requirement,
        {
            "satisfied": False,
            "type": "individual",
            "requirement": "Python",
            "skills": ["Python"],
            "matched_options": ["Python"],
        },
        "required_skills",
        profile,
        job,
    )


    print("\n========== DETERMINISM AND IMMUTABILITY ==========")

    original_profile = deepcopy(profile)
    original_job = deepcopy(job)
    original_comparison = deepcopy(comparison)

    first_result = classify_skill_gaps(
        profile,
        job,
        comparison,
    )

    second_result = classify_skill_gaps(
        profile,
        job,
        comparison,
    )

    check(
        "Repeated classification is deterministic",
        first_result == second_result,
    )

    check(
        "Gap identifiers are unique within report",
        len({gap.gap_id for gap in first_result})
        == len(first_result),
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
