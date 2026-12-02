from copy import deepcopy

from app.skill_gap_certification import (
    extract_named_certifications,
    assess_student_certification,
    collect_certification_requirements,
    classify_certification_gaps,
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


def make_profile(records=None, skills=None):

    return {
        "certifications": records or [],
        "skills": skills or [],
        "skill_evidence": [],
        "education": [],
        "experience": [],
        "projects": [],
    }


def make_job(
    qualifications=None,
    required=None,
    preferred=None,
    education=None,
    experience=None,
):

    return {
        "job_id": "CERT-TEST",
        "job_title": "Cybersecurity Intern",
        "required_skills": required or [],
        "preferred_skills": preferred or [],
        "qualifications": qualifications or [],
        "responsibilities": [],
        "education_requirements": education,
        "experience_requirements": experience,
    }


def main():

    results.clear()

    print("\n========== STUDENT CREDENTIAL EVIDENCE ==========")

    evidence_cases = [
        ("Empty profile", [], [], "CCNA", "missing_evidence"),
        ("Documented CCNA", ["Cisco CCNA"], [], "CCNA", "documented"),
        ("Full credential name", ["Cisco Certified Network Associate"], [], "CCNA", "documented"),
        ("Skill only", [], ["CCNA"], "CCNA", "unverified"),
        ("Currently pursuing", ["Currently pursuing CCNA"], [], "CCNA", "in_progress"),
        ("Expired credential", ["CCNA expired"], [], "CCNA", "expired"),
        ("Training only", ["CCNA training"], [], "CCNA", "unverified"),
        ("Negative statement", ["CCNA not earned"], [], "CCNA", "unverified"),
        ("Conflicting records", ["CCNA", "CCNA expired"], [], "CCNA", "unverified"),
        ("Unrelated credential", ["CISSP"], [], "CCNA", "missing_evidence"),
        ("Security Plus alias", ["CompTIA Security Plus"], [], "CompTIA Security+", "documented"),
        ("Network Plus alias", ["Network +"], [], "CompTIA Network+", "documented"),
        ("CompTIA A Plus", ["CompTIA A+"], [], "CompTIA A+", "documented"),
        ("CISSP documented", ["CISSP"], [], "CISSP", "documented"),
        ("Combined credential statement", ["CCNA or CISSP"], [], "CCNA", "unverified"),
    ]

    for name, records, skills, credential, expected in evidence_cases:

        profile = make_profile(records, skills)

        original = deepcopy(profile)

        assessment = assess_student_certification(
            profile,
            credential,
        )

        check(
            name,
            assessment["status"] == expected
            and assessment["independently_verified"] is False
            and profile == original,
        )


    print("\n========== ALIAS RECOGNITION ==========")

    alias_cases = [
        (
            "CCNA and Security+",
            ["CCNA", "CompTIA Security+"],
        ),
        (
            "Security Plus, CISSP",
            ["CompTIA Security+", "CISSP"],
        ),
        (
            "CompTIA A+ certification",
            ["CompTIA A+"],
        ),
        (
            "Python and SQL",
            [],
        ),
        (
            "CCNA and CCNA",
            ["CCNA"],
        ),
        (
            "ccna",
            ["CCNA"],
        ),
        (
            "Cisco Certified Network Associate",
            ["CCNA"],
        ),
        (
            "XCCNA123",
            [],
        ),
        (
            "Certified Information Systems Security Professional",
            ["CISSP"],
        ),
        (
            "",
            [],
        ),
    ]

    for statement, expected in alias_cases:

        check(
            f"Alias: {statement!r}",
            extract_named_certifications(statement)
            == expected,
        )


    print("\n========== JOB REQUIREMENT COLLECTION ==========")

    collector_cases = [
        (
            "Mandatory named credential",
            make_job(["CCNA certification is required."]),
            [("individual", "required")],
            0,
            0,
        ),
        (
            "Preferred named credential",
            make_job(["CCNA certification is preferred."]),
            [("individual", "preferred")],
            0,
            0,
        ),
        (
            "Required skill fallback",
            make_job(required=["CCNA"]),
            [("individual", "required")],
            0,
            0,
        ),
        (
            "Preferred skill fallback",
            make_job(preferred=["CCNA"]),
            [("individual", "preferred")],
            0,
            0,
        ),
        (
            "Future credential only",
            make_job(
                [
                    "Willing to work towards certifications "
                    "such as CCNA and Security+."
                ],
                required=["CCNA", "CompTIA Security+"],
            ),
            [],
            1,
            0,
        ),
        (
            "Future plus independent mandatory",
            make_job(
                [
                    "Willing to work towards CCNA.",
                    "CCNA certification is required.",
                ],
                required=["CCNA"],
            ),
            [("individual", "required")],
            1,
            0,
        ),
        (
            "Negated credential",
            make_job(
                ["CCNA certification is not required."],
                required=["CCNA"],
            ),
            [],
            0,
            1,
        ),
        (
            "Named alternatives",
            make_job(
                ["CCNA or CompTIA Network+ is required."],
                required=["CCNA", "CompTIA Network+"],
            ),
            [("any_of", "required")],
            0,
            0,
        ),
        (
            "Open-ended credential examples",
            make_job([
                "Relevant certifications such as "
                "Security Plus or CISSP are a plus."
            ]),
            [("open_alternative", "preferred")],
            0,
            0,
        ),
        (
            "Generic preferred credential",
            make_job(["Relevant certifications are a plus."]),
            [("generic", "preferred")],
            0,
            0,
        ),
        (
            "Education alternative",
            make_job(
                education="Currently pursuing a degree or certification."
            ),
            [("mixed", "unknown")],
            0,
            0,
        ),
        (
            "Experience alternative",
            make_job(
                experience=(
                    "Previous experience or relevant "
                    "certifications is highly preferred."
                )
            ),
            [("mixed", "preferred")],
            0,
            0,
        ),
        (
            "Compensation boilerplate",
            make_job([
                "Individual pay depends on education, "
                "experience and certifications."
            ]),
            [],
            0,
            1,
        ),
        (
            "Company certification",
            make_job([
                "Our headquarters has LEED certification."
            ]),
            [],
            0,
            1,
        ),
        (
            "Duplicate individual requirement",
            make_job(
                [
                    "CCNA certification is required.",
                    "Current CCNA certification is required.",
                ],
                required=["CCNA"],
            ),
            [("individual", "required")],
            0,
            0,
        ),
        (
            "Context overrides extracted skill level",
            make_job(
                ["CCNA certification is preferred."],
                required=["CCNA"],
            ),
            [("individual", "preferred")],
            0,
            0,
        ),
        (
            "Conflicting requirement levels",
            make_job([
                "CCNA certification is required.",
                "CCNA certification is preferred.",
            ]),
            [("individual", "unknown")],
            0,
            0,
        ),
        (
            "Malformed preferred qualification",
            make_job(["CompTIA A+ certification (preferred"]),
            [("individual", "preferred")],
            0,
            0,
        ),
        (
            "No certification requirements",
            make_job(required=["Python"]),
            [],
            0,
            0,
        ),
        (
            "Equivalent credential accepted",
            make_job(["CCNA or equivalent certification is required."]),
            [("open_alternative", "required")],
            0,
            0,
        ),
    ]

    for name, job, expected, future_count, ignored_count in collector_cases:

        original = deepcopy(job)

        result = collect_certification_requirements(job)

        actual = [
            (
                item["kind"],
                item["requirement_level"],
            )
            for item in result["requirements"]
        ]

        check(
            name,
            actual == expected
            and len(result["future_requirements"]) == future_count
            and len(result["ignored_statements"]) == ignored_count,
        )

        check(
            f"{name}: input unchanged",
            job == original,
        )


    print("\n========== CERTIFICATION GAP CLASSIFICATION ==========")

    empty = make_profile()

    mandatory = make_job([
        "CCNA certification is required."
    ])

    preferred = make_job([
        "CCNA certification is preferred."
    ])

    alternative = make_job(
        ["CCNA or CompTIA Network+ is required."],
        required=["CCNA", "CompTIA Network+"],
    )

    open_alternative = make_job([
        "Relevant certifications such as "
        "Security Plus or CISSP are a plus."
    ])

    gap_cases = [
        (
            "Missing mandatory credential",
            empty,
            mandatory,
            1,
            "missing_evidence",
            "high",
        ),
        (
            "Missing preferred credential",
            empty,
            preferred,
            1,
            "missing_evidence",
            "low",
        ),
        (
            "Documented mandatory credential",
            make_profile(["CCNA"]),
            mandatory,
            0,
            None,
            None,
        ),
        (
            "Documented preferred credential",
            make_profile(["CCNA"]),
            preferred,
            0,
            None,
            None,
        ),
        (
            "Credential in progress",
            make_profile(["Currently pursuing CCNA"]),
            mandatory,
            1,
            "partial_evidence",
            "medium",
        ),
        (
            "Expired mandatory credential",
            make_profile(["CCNA expired"]),
            mandatory,
            1,
            "unverified",
            "medium",
        ),
        (
            "Skill mention is not credential ownership",
            make_profile(skills=["CCNA"]),
            mandatory,
            1,
            "unverified",
            "medium",
        ),
        (
            "Training is not credential ownership",
            make_profile(["CCNA training"]),
            mandatory,
            1,
            "unverified",
            "medium",
        ),
        (
            "Preferred credential in progress",
            make_profile(["Currently pursuing CCNA"]),
            preferred,
            1,
            "partial_evidence",
            "low",
        ),
        (
            "Alternative satisfied by first credential",
            make_profile(["CCNA"]),
            alternative,
            0,
            None,
            None,
        ),
        (
            "Alternative satisfied by second credential",
            make_profile(["CompTIA Network+"]),
            alternative,
            0,
            None,
            None,
        ),
        (
            "Neither alternative documented",
            empty,
            alternative,
            1,
            "missing_evidence",
            "high",
        ),
        (
            "Alternative credential in progress",
            make_profile(["Currently pursuing CCNA"]),
            alternative,
            1,
            "partial_evidence",
            "medium",
        ),
        (
            "Open-ended preferred alternatives",
            empty,
            open_alternative,
            1,
            "unverified",
            "low",
        ),
        (
            "Documented open-ended alternative",
            make_profile(["CISSP"]),
            open_alternative,
            1,
            "unverified",
            "low",
        ),
        (
            "Future certification excluded",
            empty,
            make_job(
                ["Willing to obtain CCNA."],
                required=["CCNA"],
            ),
            0,
            None,
            None,
        ),
        (
            "Negated certification excluded",
            empty,
            make_job(
                ["CCNA certification is not required."],
                required=["CCNA"],
            ),
            0,
            None,
            None,
        ),
        (
            "Generic credential review",
            empty,
            make_job(["Relevant certification is required."]),
            1,
            "unverified",
            "medium",
        ),
        (
            "Mixed education alternative",
            empty,
            make_job(
                education="Currently pursuing a degree or certification."
            ),
            1,
            "unverified",
            "medium",
        ),
        (
            "Compensation mention excluded",
            empty,
            make_job(["Salary depends on certifications."]),
            0,
            None,
            None,
        ),
        (
            "No credential requirement",
            empty,
            make_job(required=["Python"]),
            0,
            None,
            None,
        ),
        (
            "Unspecified requirement level",
            empty,
            make_job(["CCNA certification."]),
            1,
            "missing_evidence",
            "medium",
        ),
        (
            "Conflicting student credential records",
            make_profile(["CCNA", "CCNA expired"]),
            mandatory,
            1,
            "unverified",
            "medium",
        ),
        (
            "CompTIA A Plus preferred",
            empty,
            make_job(["CompTIA A+ certification (preferred"]),
            1,
            "missing_evidence",
            "low",
        ),
    ]

    for name, profile, job, count, status, priority in gap_cases:

        original_profile = deepcopy(profile)
        original_job = deepcopy(job)

        gaps = classify_certification_gaps(
            profile,
            job,
        )

        check(
            name,
            len(gaps) == count
            and all(
                isinstance(gap, SkillGapItem)
                and gap.category == "certification_gap"
                and gap.component == "certifications"
                and gap.skill_type == "certification"
                and gap.evidence_status == status
                and gap.priority == priority
                for gap in gaps
            ),
        )

        check(
            f"{name}: inputs unchanged",
            profile == original_profile
            and job == original_job,
        )


    print("\n========== EVIDENCE AND SCHEMA INTEGRITY ==========")

    gaps = classify_certification_gaps(
        empty,
        alternative,
    )

    gap = gaps[0]

    check(
        "Alternative options preserved",
        set(gap.alternative_options)
        == {"CCNA", "CompTIA Network+"},
    )

    check(
        "No fabricated matched options",
        gap.matched_options == [],
    )

    check(
        "Original job evidence preserved",
        gap.job_evidence == alternative["qualifications"],
    )

    check(
        "No fabricated student evidence",
        gap.student_evidence == [],
    )

    check(
        "Missing evidence constraint retained",
        "certification_evidence_missing"
        in gap.unresolved_constraints,
    )

    check(
        "Role-specific explanation",
        alternative["job_title"] in gap.role_importance,
    )

    check(
        "Recommendations initially empty",
        gap.recommendations == [],
    )

    check(
        "Schema round trip",
        SkillGapItem.model_validate(
            gap.model_dump()
        ) == gap,
    )

    repeat = classify_certification_gaps(
        empty,
        alternative,
    )

    check(
        "Deterministic output",
        gaps == repeat,
    )

    gap.job_evidence.append("Modified test evidence.")

    check(
        "Returned evidence independently copied",
        gaps != repeat
        and "Modified test evidence."
        not in alternative["qualifications"],
    )

    progress_gap = classify_certification_gaps(
        make_profile(["Currently pursuing CCNA"]),
        mandatory,
    )[0]

    check(
        "Progress evidence retained",
        any(
            record.get("detail") == "Currently pursuing CCNA"
            for record in progress_gap.student_evidence
        ),
    )

    expired_gap = classify_certification_gaps(
        make_profile(["CCNA expired"]),
        mandatory,
    )[0]

    check(
        "Expired credential constraint retained",
        "credential_current_validity_unconfirmed"
        in expired_gap.unresolved_constraints,
    )

    open_gap = classify_certification_gaps(
        make_profile(["CISSP"]),
        open_alternative,
    )[0]

    check(
        "Open alternative documented option preserved",
        open_gap.matched_options == ["CISSP"],
    )

    check(
        "Open alternative scope constraint retained",
        "certification_requirement_scope_unverified"
        in open_gap.unresolved_constraints,
    )

    check(
        "No confirmed eligibility mismatch",
        all(
            gap.evidence_status != "confirmed_mismatch"
            for gap in [
                repeat[0],
                progress_gap,
                expired_gap,
                open_gap,
            ]
        ),
    )

    check(
        "No critical credential gap",
        all(
            gap.priority != "critical"
            for gap in [
                repeat[0],
                progress_gap,
                expired_gap,
                open_gap,
            ]
        ),
    )


    print("\n========== INPUT VALIDATION ==========")

    expect_invalid(
        "Invalid student profile",
        assess_student_certification,
        None,
        "CCNA",
    )

    for credential in [
        None,
        "",
        "Python",
        "CCNA or CISSP",
        "CCNA certification is required",
    ]:

        expect_invalid(
            f"Invalid credential: {credential!r}",
            assess_student_certification,
            empty,
            credential,
        )

    for records in [
        None,
        {},
        "CCNA",
        [None],
        [""],
    ]:

        expect_invalid(
            f"Invalid credential records: {records!r}",
            assess_student_certification,
            {**empty, "certifications": records},
            "CCNA",
        )

    expect_invalid(
        "Invalid student skills",
        assess_student_certification,
        {**empty, "skills": "CCNA"},
        "CCNA",
    )

    expect_invalid(
        "Invalid job",
        collect_certification_requirements,
        None,
    )

    for field in [
        "required_skills",
        "preferred_skills",
        "qualifications",
    ]:

        expect_invalid(
            f"Invalid collection: {field}",
            collect_certification_requirements,
            {**mandatory, field: "CCNA"},
        )

        expect_invalid(
            f"Invalid statement: {field}",
            collect_certification_requirements,
            {**mandatory, field: [None]},
        )

    for field in [
        "education_requirements",
        "experience_requirements",
        "responsibilities",
    ]:

        expect_invalid(
            f"Invalid requirement field: {field}",
            collect_certification_requirements,
            {**mandatory, field: 123},
        )

    expect_invalid(
        "Invalid gap classifier profile",
        classify_certification_gaps,
        None,
        mandatory,
    )

    expect_invalid(
        "Invalid gap classifier job",
        classify_certification_gaps,
        empty,
        None,
    )

    expect_invalid(
        "Invalid gap classifier credential records",
        classify_certification_gaps,
        {**empty, "certifications": [None]},
        mandatory,
    )


    print("\n========== TEST SUMMARY ==========")

    passed = sum(
        success
        for _, success in results
    )

    total = len(results)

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
