from copy import deepcopy

from app.skill_gap_eligibility import (
    collect_eligibility_statements,
    assess_eligibility_statement,
    collect_eligibility_requirements,
    classify_eligibility_gaps,
)

from app.skill_gap_schema import SkillGapItem


results = []


def check(name, condition):

    success = bool(condition)

    results.append((name, success))

    print(
        f"[{'PASS' if success else 'FAIL'}] {name}"
    )


def expect_invalid(name, function, *args):

    try:
        function(*args)

    except ValueError:
        check(name, True)

    else:
        check(name, False)


def make_profile():

    return {
        "skills": ["Python"],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
    }


def make_job(statement=""):

    return {
        "job_id": "ELIGIBILITY-TEST",
        "job_title": "Software Engineering Intern",
        "qualifications": [statement] if statement else [],
        "responsibilities": [],
        "education_requirements": None,
        "experience_requirements": None,
        "job_description": statement,
    }


def main():

    results.clear()

    profile = make_profile()

    print("\n========== ELIGIBILITY CLASSIFICATION ==========")

    cases = [
        (
            "No eligibility requirement",
            "Knowledge of Python.",
            [],
        ),
        (
            "Mandatory citizenship",
            "U.S. citizenship is required.",
            [("Citizenship requirement", "high")],
        ),
        (
            "Mandatory work authorization",
            "Must be authorized to work in the United States.",
            [("Work authorization", "high")],
        ),
        (
            "Sponsorship unavailable",
            "Visa sponsorship is not available.",
            [("Visa sponsorship conditions", "high")],
        ),
        (
            "Sponsorship available",
            "Visa sponsorship is available.",
            [],
        ),
        (
            "Active clearance",
            "Must possess an active security clearance.",
            [("Security clearance", "high")],
        ),
        (
            "Future clearance",
            "Ability to obtain a security clearance.",
            [("Security clearance", "medium")],
        ),
        (
            "Clearance not required",
            "Security clearance is not required.",
            [],
        ),
        (
            "Mandatory OPT",
            "Applicants must be eligible for OPT.",
            [("Optional Practical Training eligibility", "high")],
        ),
        (
            "CPT eligibility",
            "Students eligible for CPT may apply.",
            [("Curricular Practical Training eligibility", "medium")],
        ),
        (
            "Mandatory availability",
            "Must be available for 12 weeks.",
            [("Internship availability and commitment", "high")],
        ),
        (
            "Weekly commitment",
            "Available to work 20 hours per week.",
            [("Internship availability and commitment", "medium")],
        ),
        (
            "Minimum age",
            "Applicants must be at least 18 years old.",
            [("Minimum age requirement", "high")],
        ),
        (
            "Onsite commitment",
            "Must commit to a full-time onsite internship.",
            [("Onsite internship commitment", "high")],
        ),
        (
            "Multiple constraints",
            "U.S. citizenship and security clearance are required.",
            [
                ("Citizenship requirement", "high"),
                ("Security clearance", "high"),
            ],
        ),
        (
            "Preferred clearance",
            "Security clearance is preferred.",
            [("Security clearance", "low")],
        ),
        (
            "Citizenship not mandatory",
            "U.S. citizenship is not mandatory.",
            [],
        ),
        (
            "Work authorization not required",
            "Work authorization is not required.",
            [],
        ),
        (
            "Employment sponsorship unavailable",
            "Employment sponsorship is unavailable.",
            [("Visa sponsorship conditions", "high")],
        ),
        (
            "No visa sponsorship",
            "No visa sponsorship.",
            [("Visa sponsorship conditions", "high")],
        ),
        (
            "Sponsorship offered",
            "Visa sponsorship is offered.",
            [],
        ),
        (
            "Full OPT name",
            "Optional Practical Training eligibility is required.",
            [("Optional Practical Training eligibility", "high")],
        ),
        (
            "Full CPT name",
            "Curricular Practical Training eligibility is required.",
            [("Curricular Practical Training eligibility", "high")],
        ),
        (
            "Mandatory onsite work",
            "Applicants must work onsite.",
            [("Onsite internship commitment", "high")],
        ),
        (
            "Preferred availability",
            "Availability for the internship is preferred.",
            [("Internship availability and commitment", "low")],
        ),
        (
            "Conflicting requirement wording",
            "Security clearance is required but also preferred.",
            [("Security clearance", "medium")],
        ),
    ]

    for name, statement, expected in cases:

        job = make_job(statement)

        original_job = deepcopy(job)
        original_profile = deepcopy(profile)

        gaps = classify_eligibility_gaps(
            profile,
            job,
        )

        actual = sorted(
            (gap.requirement, gap.priority)
            for gap in gaps
        )

        check(
            name,
            actual == sorted(expected)
            and all(
                isinstance(gap, SkillGapItem)
                and gap.category == "eligibility_review"
                and gap.component == "additional_eligibility"
                and gap.skill_type == "not_applicable"
                and gap.evidence_status == "unverified"
                and gap.student_evidence == []
                and gap.job_evidence == [statement]
                and gap.recommendations == []
                for gap in gaps
            ),
        )

        check(
            f"{name}: inputs unchanged",
            job == original_job
            and profile == original_profile,
        )


    print("\n========== CONTEXTUAL ASSESSMENT ==========")

    assessment_cases = [
        (
            "Mandatory citizenship context",
            "citizenship_requirement",
            "U.S. citizenship is required.",
            False,
            "required",
            "verification_required",
        ),
        (
            "Current clearance context",
            "security_clearance_mention",
            "Must possess an active security clearance.",
            False,
            "required",
            "current_clearance",
        ),
        (
            "Future clearance context",
            "security_clearance_mention",
            "Ability to obtain a security clearance.",
            False,
            "unknown",
            "future_clearance",
        ),
        (
            "Mandatory future clearance",
            "security_clearance_mention",
            "Must be able to obtain a security clearance.",
            False,
            "required",
            "future_clearance",
        ),
        (
            "Sponsorship restriction context",
            "visa_sponsorship",
            "Visa sponsorship is not available.",
            False,
            "required",
            "sponsorship_restricted",
        ),
        (
            "Positive sponsorship context",
            "visa_sponsorship",
            "Visa sponsorship is available.",
            True,
            "unknown",
            "not_required",
        ),
        (
            "Negated clearance context",
            "security_clearance_mention",
            "Security clearance is not required.",
            True,
            "unknown",
            "not_required",
        ),
        (
            "Preferred clearance context",
            "security_clearance_mention",
            "Security clearance is preferred.",
            False,
            "preferred",
            "verification_required",
        ),
        (
            "Ambiguous clearance scope",
            "security_clearance_mention",
            "Active security clearance or ability to obtain a security clearance.",
            False,
            "unknown",
            "clearance_scope_unverified",
        ),
        (
            "Unspecified requirement level",
            "work_authorization_mention",
            "Work authorization.",
            False,
            "unknown",
            "verification_required",
        ),
    ]

    for (
        name,
        constraint,
        statement,
        excluded,
        level,
        condition,
    ) in assessment_cases:

        assessment = assess_eligibility_statement(
            constraint,
            statement,
        )

        check(
            name,
            assessment["excluded"] == excluded
            and assessment["requirement_level"] == level
            and assessment["condition_type"] == condition,
        )


    print("\n========== REQUIREMENT COLLECTION ==========")

    statement = "U.S. citizenship is required."

    job = make_job(statement)

    collected = collect_eligibility_requirements(job)

    check(
        "Duplicate source statements consolidated",
        len(collected["requirements"]) == 1
        and collected["requirements"][0]["job_evidence"]
        == [statement],
    )

    check(
        "Full requirement context preserved",
        collect_eligibility_statements(job)
        == [statement],
    )

    for field in [
        "qualifications",
        "responsibilities",
        "education_requirements",
        "experience_requirements",
        "job_description",
    ]:

        job = make_job()

        job[field] = (
            [statement]
            if field in (
                "qualifications",
                "responsibilities",
            )
            else statement
        )

        gaps = classify_eligibility_gaps(
            profile,
            job,
        )

        check(
            f"Requirement source: {field}",
            len(gaps) == 1
            and gaps[0].job_evidence == [statement],
        )

    job = make_job()

    job["qualifications"] = [
        "Security clearance is required.",
        "Security clearance is preferred.",
    ]

    collected = collect_eligibility_requirements(job)

    check(
        "Conflicting requirement levels remain unknown",
        len(collected["requirements"]) == 1
        and collected["requirements"][0]["requirement_level"]
        == "unknown",
    )

    check(
        "Conflicting evidence retained",
        collected["requirements"][0]["job_evidence"]
        == job["qualifications"],
    )

    job = make_job(
        "Security clearance is not required."
    )

    collected = collect_eligibility_requirements(job)

    check(
        "Excluded statements retained separately",
        collected["requirements"] == []
        and len(collected["excluded_statements"]) == 1,
    )

    job = make_job(
        "U.S. citizenship is required; "
        "security clearance is preferred."
    )

    gaps = classify_eligibility_gaps(
        profile,
        job,
    )

    check(
        "Semicolon-separated requirements",
        sorted(
            (gap.requirement, gap.priority)
            for gap in gaps
        ) == [
            ("Citizenship requirement", "high"),
            ("Security clearance", "low"),
        ],
    )

    job = make_job(
        "U.S. citizenship is required. "
        "Knowledge of Python."
    )

    check(
        "Sentence context and abbreviation preserved",
        collect_eligibility_statements(job)
        == [
            "U.S. citizenship is required.",
            "Knowledge of Python.",
        ],
    )


    print("\n========== EVIDENCE AND SCHEMA INTEGRITY ==========")

    job = make_job(
        "U.S. citizenship and security clearance are required."
    )

    gaps = classify_eligibility_gaps(
        profile,
        job,
    )

    check(
        "Unique gap identifiers",
        len({gap.gap_id for gap in gaps}) == len(gaps),
    )

    check(
        "Deterministic classification",
        gaps == classify_eligibility_gaps(
            profile,
            job,
        ),
    )

    check(
        "Schema serialization round trip",
        all(
            SkillGapItem.model_validate(
                gap.model_dump()
            ) == gap
            for gap in gaps
        ),
    )

    check(
        "Role-specific importance",
        all(
            job["job_title"] in gap.role_importance
            for gap in gaps
        ),
    )

    check(
        "No fabricated student evidence",
        all(
            gap.student_evidence == []
            for gap in gaps
        ),
    )

    check(
        "Eligibility verification constraint",
        all(
            "student_eligibility_unverified"
            in gap.unresolved_constraints
            for gap in gaps
        ),
    )

    check(
        "No confirmed mismatch",
        all(
            gap.evidence_status == "unverified"
            for gap in gaps
        ),
    )

    check(
        "No critical priority",
        all(
            gap.priority != "critical"
            for gap in gaps
        ),
    )

    check(
        "No unsupported rejection conclusion",
        all(
            "does not establish ineligibility"
            in gap.explanation
            for gap in gaps
        ),
    )

    check(
        "Recommendations initially empty",
        all(
            gap.recommendations == []
            for gap in gaps
        ),
    )

    repeated = classify_eligibility_gaps(
        profile,
        job,
    )

    gaps[0].job_evidence.append(
        "Modified test evidence."
    )

    check(
        "Returned evidence independently copied",
        gaps != repeated
        and "Modified test evidence."
        not in job["qualifications"]
        and "Modified test evidence."
        not in gaps[1].job_evidence,
    )

    gap = classify_eligibility_gaps(
        profile,
        make_job("Visa sponsorship is unavailable."),
    )[0]

    check(
        "Sponsorship restriction retained",
        "sponsorship_restricted"
        in gap.unresolved_constraints,
    )

    gap = classify_eligibility_gaps(
        profile,
        make_job("Ability to obtain a security clearance."),
    )[0]

    check(
        "Future clearance context retained",
        "future_clearance"
        in gap.unresolved_constraints,
    )


    print("\n========== CONSERVATIVE CLASSIFICATION ==========")

    job = make_job(
        "U.S. citizenship is required."
    )

    baseline = classify_eligibility_gaps(
        profile,
        job,
    )

    for location in [
        "United States",
        "India",
        "London",
        "",
    ]:

        modified = {
            **profile,
            "location": location,
        }

        check(
            f"No citizenship inference from location: {location!r}",
            classify_eligibility_gaps(
                modified,
                job,
            ) == baseline,
        )

    modified = {
        **profile,
        "languages": ["English"],
        "professional_summary": "International student.",
        "education": [
            {"institution": "American University"}
        ],
    }

    check(
        "No inference from language or education",
        classify_eligibility_gaps(
            modified,
            job,
        ) == baseline,
    )

    modified = {
        **profile,
        "citizenship": "US",
        "work_authorization": True,
    }

    check(
        "Unvalidated eligibility fields do not establish status",
        classify_eligibility_gaps(
            modified,
            job,
        ) == baseline,
    )

    job = make_job(
        "Applicants must be authorized to work."
    )

    check(
        "Empty profile remains a verification review",
        len(classify_eligibility_gaps({}, job)) == 1
        and classify_eligibility_gaps(
            {},
            job,
        )[0].evidence_status == "unverified",
    )


    print("\n========== INPUT VALIDATION ==========")

    expect_invalid(
        "Invalid profile",
        classify_eligibility_gaps,
        None,
        make_job(),
    )

    expect_invalid(
        "Invalid job",
        classify_eligibility_gaps,
        profile,
        None,
    )

    expect_invalid(
        "Invalid statement collector job",
        collect_eligibility_statements,
        [],
    )

    expect_invalid(
        "Invalid requirement collector job",
        collect_eligibility_requirements,
        "Invalid job",
    )

    expect_invalid(
        "Unsupported constraint",
        assess_eligibility_statement,
        "unknown_constraint",
        "Security clearance.",
    )

    for statement in [
        None,
        "",
        "   ",
        123,
        "Knowledge of Python.",
    ]:

        expect_invalid(
            f"Invalid assessment statement: {statement!r}",
            assess_eligibility_statement,
            "security_clearance_mention",
            statement,
        )

    for field in [
        "qualifications",
        "responsibilities",
        "education_requirements",
        "experience_requirements",
        "job_description",
    ]:

        for value in [
            123,
            {},
            [None],
        ]:

            expect_invalid(
                f"Invalid source: {field} = {value!r}",
                collect_eligibility_requirements,
                {**make_job(), field: value},
            )


    print("\n========== ADDITIONAL EDGE CASES ==========")

    check(
        "Empty job has no eligibility gaps",
        classify_eligibility_gaps(profile, {}) == [],
    )

    check(
        "Whitespace-only statements ignored",
        classify_eligibility_gaps(
            profile,
            make_job("   "),
        ) == [],
    )

    job = make_job("Security clearance is required.")

    job["title"] = "Security Analyst Intern"

    check(
        "Standard title field supported",
        "Security Analyst Intern"
        in classify_eligibility_gaps(
            profile,
            job,
        )[0].role_importance,
    )

    job.pop("title")
    job.pop("job_title")

    check(
        "Missing title receives safe fallback",
        "the selected role"
        in classify_eligibility_gaps(
            profile,
            job,
        )[0].role_importance,
    )

    required_gap = classify_eligibility_gaps(
        profile,
        make_job("Security clearance is required."),
    )[0]

    preferred_gap = classify_eligibility_gaps(
        profile,
        make_job("Security clearance is preferred."),
    )[0]

    check(
        "Stable gap identity across requirement levels",
        required_gap.gap_id == preferred_gap.gap_id,
    )

    check(
        "Requirement level and priority remain distinct",
        required_gap.requirement_level == "required"
        and required_gap.priority == "high"
        and preferred_gap.requirement_level == "preferred"
        and preferred_gap.priority == "low",
    )


    print("\n========== TEST SUMMARY ==========")

    total = len(results)

    passed = sum(
        success
        for _, success in results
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
