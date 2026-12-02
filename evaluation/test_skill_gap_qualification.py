from app.skill_gap_qualification import (
    route_qualification_statement,
    assess_qualification_level,
    is_qualification_boilerplate,
)


results = []


def check(name, condition):

    passed = bool(condition)

    results.append((name, passed))

    print(
        f"[{'PASS' if passed else 'FAIL'}] {name}"
    )


def main():

    results.clear()

    print("\n========== QUALIFICATION ROUTING ==========")

    cases = [
        (
            "Kotlin proficiency",
            "Proficiency in Kotlin.",
            {"skills"},
            ["Kotlin"],
        ),
        (
            "Mixed soft skill qualification",
            "Strong problem-solving skills and a humble attitude.",
            {"skills"},
            ["Problem-Solving"],
        ),
        (
            "Preferred PySpark qualification",
            "Familiarity with Pyspark or similar frameworks is a plus.",
            {"skills"},
            ["Apache Spark"],
        ),
        (
            "Education or equivalent experience",
            "Bachelor's or Master's degree or equivalent experience.",
            {"education", "experience"},
            [],
        ),
        (
            "Operating system alternatives",
            "Must be experienced with Linux or Windows.",
            {"skills", "experience"},
            ["Linux", "Microsoft Windows"],
        ),
        (
            "Future certification",
            "Willing to work towards industry certifications such as CCNA.",
            {"certification"},
            ["CCNA"],
        ),
        (
            "Merged education and eligibility",
            "Must be actively enrolled in a college degree program Must be legally authorized to work in the United States",
            {"education", "eligibility"},
            [],
        ),
        (
            "Independent and collaborative work",
            "Ability to work independently and collaboratively.",
            {"skills"},
            ["Collaboration"],
        ),
        (
            "Previous internship experience",
            "Previous internship experience as a business analyst.",
            {"experience"},
            [],
        ),
        (
            "Experience or interest",
            "Experience or interest in B2B payment systems.",
            {"experience"},
            [],
        ),
        (
            "Internship availability",
            "Availability to commit to the internship schedule.",
            {"eligibility"},
            [],
        ),
        (
            "Open-source contributions",
            "Contributions to well-used open-source projects.",
            {"other"},
            [],
        ),
    ]

    for name, statement, routes, skills in cases:

        result = route_qualification_statement(
            statement
        )

        check(
            f"{name}: correct routes",
            set(result["routes"]) == routes,
        )

        check(
            f"{name}: recognized skills preserved",
            result["recognized_skills"] == skills,
        )


    print("\n========== REQUIREMENT LEVEL ==========")

    level_cases = [
        (
            "Python is required.",
            "required",
        ),
        (
            "Must have knowledge of SQL.",
            "required",
        ),
        (
            "Python is preferred.",
            "preferred",
        ),
        (
            "Familiarity with Docker is a plus.",
            "preferred",
        ),
        (
            "Proficiency in Kotlin.",
            "unknown",
        ),
        (
            "Previous experience is not required.",
            "unknown",
        ),
        (
            "Python is required; Docker is preferred.",
            "unknown",
        ),
        (
            "",
            "unknown",
        ),
    ]

    for statement, expected in level_cases:

        check(
            f"{statement!r}: {expected}",
            assess_qualification_level(statement)
            == expected,
        )


    print("\n========== BOILERPLATE FILTERING ==========")

    for statement in [
        "We value diversity at our company.",
        "$20 - $30 an hour",
        "Learn more.",
    ]:

        result = route_qualification_statement(
            statement
        )

        check(
            f"Boilerplate ignored: {statement}",
            result["ignored"] is True,
        )

        check(
            "Ignored statement has no routes",
            result["routes"] == [],
        )

        check(
            "Ignore reason preserved",
            result["ignore_reason"]
            == "non_requirement_boilerplate",
        )

    check(
        "Actual skill requirement is not boilerplate",
        not is_qualification_boilerplate(
            "Python is required."
        ),
    )

    check(
        "Mixed boilerplate and requirement preserved",
        not is_qualification_boilerplate(
            "We value diversity at our company. "
            "Applicants must know Python."
        ),
    )

    check(
        "Unknown qualification is not discarded",
        not is_qualification_boilerplate(
            "Strong interest in emerging technologies."
        ),
    )


    print("\n========== CERTIFICATION AND ELIGIBILITY ==========")

    future = route_qualification_statement(
        "Willing to work towards industry certifications such as CCNA."
    )

    check(
        "Future certification mention recognized",
        future["future_certification_mention"] is True,
    )

    current = route_qualification_statement(
        "CCNA certification is required."
    )

    check(
        "Existing certification requirement recognized",
        "certification" in current["routes"],
    )

    check(
        "Existing certification is not a future goal",
        current["future_certification_mention"] is False,
    )

    check(
        "Mandatory certification wording preserved",
        current["requirement_level"] == "required",
    )

    authorization = route_qualification_statement(
        "Must be legally authorized to work in the United States."
    )

    check(
        "Work authorization routed to eligibility",
        "eligibility" in authorization["routes"],
    )

    check(
        "Existing eligibility constraint preserved",
        "work_authorization_mention"
        in authorization["eligibility_constraints"],
    )

    availability = route_qualification_statement(
        "Availability to commit to the internship schedule."
    )

    check(
        "Availability recognized by M3 routing",
        "eligibility" in availability["routes"],
    )


    print("\n========== CONSERVATIVE COVERAGE ==========")

    for statement in [
        "Strong problem-solving skills and a humble attitude.",
        "Ability to work independently and collaboratively.",
        "Experience or interest in B2B payment systems.",
        "Bachelor's degree or equivalent experience.",
    ]:

        result = route_qualification_statement(
            statement
        )

        check(
            f"Coverage not assumed: {statement}",
            result["coverage_verified"] is False,
        )

        check(
            "Original qualification retained",
            result["statement"] == statement,
        )


    print("\n========== INPUT VALIDATION ==========")

    for invalid in [
        None,
        "",
        "   ",
        123,
        [],
        {},
    ]:

        try:

            route_qualification_statement(
                invalid
            )

        except ValueError:

            check(
                f"Invalid statement rejected: {invalid!r}",
                True,
            )

        else:

            check(
                f"Invalid statement rejected: {invalid!r}",
                False,
            )


    print("\n========== DETERMINISM AND NORMALIZATION ==========")

    statement = "Python is required."

    first = route_qualification_statement(
        statement
    )

    second = route_qualification_statement(
        statement
    )

    check(
        "Repeated routing is deterministic",
        first == second,
    )

    normalized = route_qualification_statement(
        "   Python   is required.   "
    )

    check(
        "Whitespace normalization works",
        normalized == second,
    )

    first["routes"].append("modified")

    check(
        "Returned routing lists are independent",
        first != second
        and second["routes"] == ["skills"],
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
