from copy import deepcopy

from app.job_resume_matcher import compare_skills

from app.skill_gap_qualification import (
    collect_compared_skill_requirements,
    assess_qualification_coverage,
    is_simple_skill_qualification,
    is_simple_alternative_skill_qualification,
)


results = []


def check(name, condition):

    passed = bool(condition)

    results.append((name, passed))

    print(
        f"[{'PASS' if passed else 'FAIL'}] {name}"
    )


def build_comparison(
    student_skills,
    required_skills,
    preferred_skills=None,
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
                preferred_skills or [],
                alternative_groups=preferred_alternatives,
            ),
        }
    }


def check_coverage(
    name,
    statement,
    comparison,
    expected,
):

    result = assess_qualification_coverage(
        statement,
        comparison,
    )

    check(
        name,
        result["coverage_status"] == expected
        and result["coverage_verified"]
        == (expected == "fully_covered"),
    )

    return result


def expect_invalid(name, comparison):

    try:

        collect_compared_skill_requirements(
            comparison
        )

    except ValueError:

        check(name, True)

    else:

        check(name, False)


def main():

    results.clear()

    base = build_comparison(
        ["Python", "Problem-Solving"],
        ["Python", "Docker", "Problem-Solving"],
        ["AWS"],
    )


    print("\n========== INDIVIDUAL QUALIFICATION COVERAGE ==========")

    individual_cases = [
        (
            "Knowledge of Python.",
            "fully_covered",
        ),
        (
            "Docker is required.",
            "fully_covered",
        ),
        (
            "AWS is preferred.",
            "fully_covered",
        ),
        (
            "AWS is required.",
            "partially_covered",
        ),
        (
            "Python is preferred.",
            "partially_covered",
        ),
        (
            "Strong problem-solving skills and a humble attitude.",
            "partially_covered",
        ),
        (
            "Knowledge of Python and Kotlin.",
            "partially_covered",
        ),
        (
            "Advanced knowledge of Python.",
            "partially_covered",
        ),
        (
            "Python or Docker.",
            "partially_covered",
        ),
        (
            "Proficiency in Kotlin.",
            "uncovered",
        ),
        (
            "Availability to commit to the internship schedule.",
            "uncovered",
        ),
        (
            "$20 - $30 an hour",
            "ignored",
        ),
    ]

    for statement, expected in individual_cases:

        check_coverage(
            statement,
            statement,
            base,
            expected,
        )


    print("\n========== ALTERNATIVE QUALIFICATION COVERAGE ==========")

    group = [
        {
            "skills": ["Python", "Java"],
            "source_text": "Python or Java.",
        }
    ]

    matched_group = build_comparison(
        ["Python"],
        ["Python", "Java"],
        required_alternatives=group,
    )

    missing_group = build_comparison(
        [],
        ["Python", "Java"],
        required_alternatives=group,
    )

    individual = build_comparison(
        ["Python"],
        ["Python"],
    )

    separate = build_comparison(
        ["Python"],
        ["Python", "Java"],
    )

    preferred_group = build_comparison(
        ["Python"],
        [],
        ["Python", "Java"],
        preferred_alternatives=group,
    )

    larger_group = build_comparison(
        ["Python"],
        ["Python", "Java", "C++"],
        required_alternatives=[
            {
                "skills": ["Python", "Java", "C++"],
                "source_text": "Python or Java or C++.",
            }
        ],
    )

    alternative_cases = [
        (
            "Matched OR group",
            "Python or Java.",
            matched_group,
            "fully_covered",
        ),
        (
            "Missing OR group",
            "Python or Java.",
            missing_group,
            "fully_covered",
        ),
        (
            "Reversed alternative order",
            "Java or Python.",
            matched_group,
            "fully_covered",
        ),
        (
            "Knowledge qualification",
            "Knowledge of Python or Java.",
            matched_group,
            "fully_covered",
        ),
        (
            "Mandatory alternative",
            "Python or Java is required.",
            matched_group,
            "fully_covered",
        ),
        (
            "Preferred alternative",
            "Python or Java is preferred.",
            preferred_group,
            "fully_covered",
        ),
        (
            "Preferred cannot cover mandatory",
            "Python or Java is required.",
            preferred_group,
            "partially_covered",
        ),
        (
            "Only one option represented",
            "Python or Java.",
            individual,
            "partially_covered",
        ),
        (
            "Separate requirements are not alternatives",
            "Python or Java.",
            separate,
            "partially_covered",
        ),
        (
            "Individual is not an alternative",
            "Python is required.",
            matched_group,
            "partially_covered",
        ),
        (
            "Independent skill preserved",
            "Python or Java and Docker.",
            matched_group,
            "partially_covered",
        ),
        (
            "Advanced proficiency preserved",
            "Advanced knowledge of Python or Java.",
            matched_group,
            "partially_covered",
        ),
        (
            "Larger group is not equivalent",
            "Python or Java.",
            larger_group,
            "partially_covered",
        ),
        (
            "Additional personal criterion preserved",
            "Python or Java and a humble attitude.",
            matched_group,
            "partially_covered",
        ),
        (
            "Negated requirement remains unresolved",
            "Python or Java is not required.",
            matched_group,
            "partially_covered",
        ),
        (
            "Individual coverage preserved",
            "Knowledge of Python.",
            individual,
            "fully_covered",
        ),
    ]

    for name, statement, comparison, expected in (
        alternative_cases
    ):

        check_coverage(
            name,
            statement,
            comparison,
            expected,
        )


    print("\n========== COVERAGE VERSUS SATISFACTION ==========")

    python_result = assess_qualification_coverage(
        "Knowledge of Python.",
        base,
    )

    docker_result = assess_qualification_coverage(
        "Docker is required.",
        base,
    )

    check(
        "Matched skill satisfaction preserved",
        python_result["related_requirements"][0][
            "satisfied"
        ] is True,
    )

    check(
        "Missing skill satisfaction preserved",
        docker_result["related_requirements"][0][
            "satisfied"
        ] is False,
    )

    check(
        "Both matched and missing skills can be covered",
        python_result["coverage_verified"]
        and docker_result["coverage_verified"],
    )

    missing_alternative = assess_qualification_coverage(
        "Python or Java.",
        missing_group,
    )

    check(
        "Unsatisfied alternative remains covered",
        missing_alternative["coverage_verified"]
        and missing_alternative[
            "related_requirements"
        ][0]["satisfied"] is False,
    )

    mixed = assess_qualification_coverage(
        "Knowledge of Python and Kotlin.",
        base,
    )

    check(
        "Covered skill evidence retained",
        mixed["covered_skills"] == ["Python"],
    )

    check(
        "Uncovered skill evidence retained",
        mixed["uncovered_skills"] == ["Kotlin"],
    )

    check(
        "Original mixed qualification preserved",
        mixed["statement"]
        == "Knowledge of Python and Kotlin.",
    )


    print("\n========== SIMPLE WORDING VALIDATION ==========")

    wording_cases = [
        (
            "Knowledge of Python.",
            "Python",
            True,
        ),
        (
            "Python is required.",
            "Python",
            True,
        ),
        (
            "Advanced knowledge of Python.",
            "Python",
            False,
        ),
        (
            "Python is not required.",
            "Python",
            False,
        ),
        (
            "Python and Docker.",
            "Python",
            False,
        ),
        (
            "Three years of Python experience.",
            "Python",
            False,
        ),
    ]

    for statement, skill, expected in wording_cases:

        check(
            f"Individual wording: {statement}",
            is_simple_skill_qualification(
                statement,
                skill,
            ) == expected,
        )

    for statement, expected in [
        ("Python or Java.", True),
        ("Knowledge of Python or Java.", True),
        ("Python and Java.", False),
        ("Advanced Python or Java.", False),
        ("Python or Java is not required.", False),
        ("Python or Java and Docker.", False),
    ]:

        check(
            f"Alternative wording: {statement}",
            is_simple_alternative_skill_qualification(
                statement,
                ["Python", "Java"],
            ) == expected,
        )


    print("\n========== EMPTY COMPARISON ==========")

    empty = build_comparison([], [])

    check(
        "No compared skill requirements",
        collect_compared_skill_requirements(
            empty
        ) == [],
    )

    check_coverage(
        "Skill remains uncovered without requirements",
        "Knowledge of Python.",
        empty,
        "uncovered",
    )

    check_coverage(
        "Boilerplate remains ignored",
        "Learn more.",
        empty,
        "ignored",
    )


    print("\n========== INPUT VALIDATION ==========")

    expect_invalid(
        "Non-dictionary comparison rejected",
        None,
    )

    expect_invalid(
        "Missing comparison components rejected",
        {},
    )

    expect_invalid(
        "Invalid comparison components rejected",
        {"components": []},
    )

    expect_invalid(
        "Missing skill components rejected",
        {"components": {}},
    )

    invalid = deepcopy(base)

    invalid["components"]["required_skills"][
        "status"
    ] = "invalid"

    expect_invalid(
        "Unsupported component status rejected",
        invalid,
    )

    invalid = deepcopy(base)

    invalid["components"]["required_skills"][
        "requirement_results"
    ] = {}

    expect_invalid(
        "Invalid requirement collection rejected",
        invalid,
    )

    invalid = deepcopy(base)

    invalid["components"]["required_skills"][
        "requirement_results"
    ] = [None]

    expect_invalid(
        "Invalid requirement record rejected",
        invalid,
    )

    for field, value, name in [
        (
            "type",
            "unsupported",
            "Unsupported requirement type rejected",
        ),
        (
            "skills",
            [],
            "Empty skill options rejected",
        ),
        (
            "requirement",
            "",
            "Empty requirement text rejected",
        ),
        (
            "satisfied",
            "true",
            "Invalid satisfaction flag rejected",
        ),
        (
            "skills",
            ["Python", "Java"],
            "Invalid individual option count rejected",
        ),
    ]:

        invalid = deepcopy(base)

        invalid["components"]["required_skills"][
            "requirement_results"
        ][0][field] = value

        expect_invalid(
            name,
            invalid,
        )

    invalid = deepcopy(matched_group)

    invalid["components"]["required_skills"][
        "requirement_results"
    ][0]["skills"] = ["Python"]

    expect_invalid(
        "Invalid alternative option count rejected",
        invalid,
    )


    print("\n========== DETERMINISM AND IMMUTABILITY ==========")

    original = deepcopy(base)

    first = assess_qualification_coverage(
        "Knowledge of Python.",
        base,
    )

    second = assess_qualification_coverage(
        "Knowledge of Python.",
        base,
    )

    check(
        "Repeated coverage assessment is deterministic",
        first == second,
    )

    check(
        "Original comparison remains unchanged",
        base == original,
    )

    first["related_requirements"][0][
        "skills"
    ].append("Modified")

    check(
        "Returned requirement skills independently copied",
        base == original,
    )

    check(
        "Repeated assessment results are independent",
        first != second
        and second["related_requirements"][0][
            "skills"
        ] == ["Python"],
    )

    normalized = assess_qualification_coverage(
        "  Knowledge   of Python.  ",
        base,
    )

    check(
        "Whitespace normalization is deterministic",
        normalized == second,
    )

    check(
        "Original M2 skill match ratio preserved",
        base["components"]["required_skills"][
            "match_ratio"
        ] == original["components"]["required_skills"][
            "match_ratio"
        ],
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
