from copy import deepcopy

from app.skill_gap_qualification import (
    assess_qualification_level,
)

from app.skill_gap_certification import (
    collect_certification_requirements,
    classify_certification_gaps,
)

from app.skill_gap_eligibility import (
    classify_eligibility_gaps,
)


results = []


def check(name, condition):

    success = bool(condition)

    results.append((name, success))

    print(
        f"[{'PASS' if success else 'FAIL'}] {name}"
    )


def make_job(statements):

    return {
        "job_id": "CONTEXT-TEST",
        "job_title": "SOC Analyst Intern",
        "required_skills": ["CCNA"],
        "preferred_skills": [],
        "qualifications": statements,
        "responsibilities": [],
        "education_requirements": None,
        "experience_requirements": None,
        "job_description": "",
    }


def main():

    results.clear()

    print("\n========== OPT QUALIFICATION CONTEXT ==========")

    cases = [
        (
            "Optional Practical Training eligibility is required.",
            "required",
        ),
        (
            "Optional Practical Training eligibility is preferred.",
            "preferred",
        ),
        (
            "Optional Practical Training eligibility is optional.",
            "preferred",
        ),
        (
            "Optional Practical Training eligibility.",
            "unknown",
        ),
        (
            "OPT eligibility is required.",
            "required",
        ),
        (
            "Knowledge of Python is optional.",
            "preferred",
        ),
        (
            "Security clearance is required but also preferred.",
            "unknown",
        ),
        (
            "Currently enrolled in a degree program in the "
            "United States and eligible for Optional Practical "
            "Training (OPT).Strong understanding of SQL with "
            "hands-on experience in writing complex queries.",
            "unknown",
        ),
    ]

    for statement, expected in cases:

        actual = assess_qualification_level(statement)

        check(statement, actual == expected)

        print("  Expected:", expected)
        print("  Actual:", actual)


    print("\n========== CERTIFICATION CONTEXT ==========")

    profile = {
        "skills": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
    }

    merged = (
        "Willing to work towards industry certifications "
        "such as CCNA-Security, Palo Alto, Security +, "
        "Network +US Citizenship required"
    )

    cases = [
        (
            "Future certification only",
            [
                "Willing to work towards industry "
                "certifications such as CCNA."
            ],
            0,
            0,
        ),
        (
            "Future certification and citizenship merged",
            [merged],
            0,
            1,
        ),
        (
            "Future certification and citizenship separated",
            [
                "Willing to work towards industry "
                "certifications such as CCNA.",
                "US Citizenship required.",
            ],
            0,
            1,
        ),
        (
            "Independent mandatory certification",
            [
                merged,
                "CCNA certification is required.",
            ],
            1,
            1,
        ),
        (
            "Mandatory certification and citizenship",
            [
                "CCNA certification and US citizenship "
                "are required."
            ],
            1,
            1,
        ),
        (
            "Alternative certifications",
            [
                "CCNA or CompTIA Network+ is required."
            ],
            1,
            0,
        ),
        (
            "Negated certification",
            [
                "CCNA certification is not required."
            ],
            0,
            0,
        ),
        (
            "Future and mandatory credential ambiguity",
            [
                "Willing to pursue certifications such as "
                "CCNA but CISSP certification is required."
            ],
            1,
            0,
        ),
    ]

    for name, statements, cert_count, eligibility_count in cases:

        job = make_job(statements)

        original_job = deepcopy(job)
        original_profile = deepcopy(profile)

        certification_gaps = classify_certification_gaps(
            profile,
            job,
        )

        eligibility_gaps = classify_eligibility_gaps(
            profile,
            job,
        )

        check(
            name,
            len(certification_gaps) == cert_count
            and len(eligibility_gaps) == eligibility_count,
        )

        print(
            "  Certification gaps:",
            len(certification_gaps),
        )

        print(
            "  Eligibility reviews:",
            len(eligibility_gaps),
        )

        check(
            f"{name}: inputs unchanged",
            job == original_job
            and profile == original_profile,
        )


    print("\n========== EVIDENCE PRESERVATION ==========")

    job = make_job([merged])

    collected = collect_certification_requirements(job)

    check(
        "Future credential objective retained",
        collected["requirements"] == []
        and len(collected["future_requirements"]) == 1,
    )

    check(
        "Original merged statement retained",
        any(
            item["statement"] == merged
            for item in collected["future_requirements"]
        ),
    )

    eligibility = classify_eligibility_gaps(
        profile,
        job,
    )

    check(
        "Mandatory citizenship remains high priority",
        len(eligibility) == 1
        and eligibility[0].requirement_level == "required"
        and eligibility[0].priority == "high",
    )

    check(
        "Original citizenship evidence retained",
        len(eligibility) == 1
        and merged in eligibility[0].job_evidence,
    )


    print("\n========== TEST SUMMARY ==========")

    total = len(results)

    passed = sum(
        success for _, success in results
    )

    failed = total - passed

    print("Total tests:", total)
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:

        print("\nFailed checks:")

        for name, success in results:

            if not success:

                print(" -", name)

    return 1 if failed else 0


if __name__ == "__main__":

    raise SystemExit(main())
