from app.skill_gap_qualification import (
    is_qualification_boilerplate,
    route_qualification_statement,
)


IGNORED_STATEMENTS = [
    "Acme is an equal opportunity employer.",
    "Acme is proud to be an Equal Employment Opportunity "
    "and affirmative action employer.",
    "We welcome and encourage diversity in the workplace "
    "regardless of race, gender or disability.",
    "Our compensation reflects the cost of labor across several",
    "U.S. geographic markets, and we pay differently "
    "based on those defined markets.",
    "The U.S. pay range for this position is $45.00 -- $55.00 hourly.",
    "Your recruiter can share more about the specific pay rate "
    "for your job location during the hiring process.",
    "If you're looking to make an impact, Acme's the place for you.",
    "Discover what our employees are saying about their career "
    "experiences on our blog and explore the meaningful benefits we offer.",
    "Acme aims to make Acme.com accessible to any and all users.",
    "If you have a disability or special need that requires "
    "accommodation to navigate our website or complete the "
    "application process, email support@example.com.",
    "Acme values a free and open marketplace for all employees "
    "and has policies in place to ensure fair recruitment.",
    "We do not discriminate based on gender or disability.",
    "Learn more.",
]


RETAINED_STATEMENTS = [
    "Experience with web accessibility is required.",
    "Knowledge of accessible web development.",
    "Experience implementing WCAG guidelines.",
    "Candidates must demonstrate communication skills.",
    "Applicants must be authorized to work in the United States.",
    "Availability to commit 20 hours per week.",
    "Ability to participate in a full-time internship between May-September",
    "Bachelor's degree or equivalent experience required.",
    "Proficiency in Java, C++, JavaScript or Python.",
    "Excellent verbal and written communication skills.",
    "Experience with compensation analytics.",
    "Knowledge of diversity and inclusion practices.",
    "Acme is an equal opportunity employer. Candidates must have Python skills.",
    "The pay range for this position is $45 hourly, "
    "but candidates must demonstrate Python proficiency.",
    "Discover what our employees are saying about their career "
    "experiences, but applicants must have a bachelor's degree.",
]


def main():
    passed = 0
    failed = 0

    def check(condition, label):
        nonlocal passed, failed

        if condition:
            passed += 1
            print(f"[PASS] {label}")
        else:
            failed += 1
            print(f"[FAIL] {label}")

    print("\n========== EMPLOYER BOILERPLATE ==========")

    for statement in IGNORED_STATEMENTS:
        check(
            is_qualification_boilerplate(statement),
            f"Boilerplate ignored: {statement}",
        )

        result = route_qualification_statement(statement)

        check(
            result["ignored"] is True
            and result["routes"] == [],
            "Ignored statement does not enter assessment routes",
        )

    print("\n========== REQUIREMENT PRESERVATION ==========")

    for statement in RETAINED_STATEMENTS:
        check(
            not is_qualification_boilerplate(statement),
            f"Requirement preserved: {statement}",
        )

        result = route_qualification_statement(statement)

        check(
            result["ignored"] is False,
            "Candidate requirement remains assessable",
        )

    print("\n========== NORMALIZATION ==========")

    check(
        is_qualification_boilerplate(
            "  ACME IS AN EQUAL OPPORTUNITY EMPLOYER.  "
        ),
        "Case and whitespace normalization",
    )

    check(
        not is_qualification_boilerplate(""),
        "Empty input handled safely",
    )

    print("\n========== TEST SUMMARY ==========")
    print(f"Total tests: {passed + failed}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()