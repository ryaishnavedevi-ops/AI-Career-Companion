from copy import deepcopy

from app.skill_gap_classifier import (
    assess_skill_evidence,
)


results = []


def check(name, condition):

    passed = bool(condition)

    results.append((name, passed))

    print(
        f"[{'PASS' if passed else 'FAIL'}] {name}"
    )


def build_profile(skill, sources):

    return {
        "skills": [skill],
        "skill_evidence": [
            {
                "skill": skill,
                "sources": deepcopy(sources),
            }
        ],
    }


def source(kind, detail):

    return {
        "source": kind,
        "detail": detail,
    }


def expect_level(name, profile, skill, expected):

    actual = assess_skill_evidence(
        profile,
        skill,
    )

    check(
        name,
        actual["evidence_level"] == expected,
    )

    if actual["evidence_level"] != expected:

        print(
            f"       Expected: {expected}"
        )

        print(
            f"       Actual: {actual['evidence_level']}"
        )

    return actual


def expect_invalid(name, profile, skill):

    try:

        assess_skill_evidence(
            profile,
            skill,
        )

    except ValueError:

        check(name, True)

    else:

        check(name, False)


def main():

    results.clear()

    print("\n========== PRACTICAL EVIDENCE ==========")

    for kind, detail in [
        ("project_technology", "AI Resume Analyzer"),
        ("project_description", "Analytics Dashboard"),
        ("experience", "Software Engineering Internship"),
    ]:

        profile = build_profile(
            "Python",
            [source(kind, detail)],
        )

        assessment = expect_level(
            f"{kind} provides practical support",
            profile,
            "Python",
            "practical_support",
        )

        check(
            f"{kind} supporting detail preserved",
            len(assessment["practical_evidence"]) == 1
            and assessment["practical_evidence"][0]["detail"]
            == detail,
        )


    print("\n========== LIMITED EVIDENCE ==========")

    listed_profile = build_profile(
        "Python",
        [
            source(
                "explicit_skill",
                "Programming Languages",
            )
        ],
    )

    listed = expect_level(
        "Explicit skill mention classified as listed only",
        listed_profile,
        "Python",
        "listed_only",
    )

    check(
        "Explicit evidence retained",
        len(listed["explicit_evidence"]) == 1,
    )

    check(
        "Explicit mention is not practical evidence",
        listed["practical_evidence"] == [],
    )

    inferred_profile = build_profile(
        "Programming",
        [
            source(
                "skill_implication",
                "Python and Java",
            )
        ],
    )

    inferred = expect_level(
        "Inferred skill classified correctly",
        inferred_profile,
        "Programming",
        "inferred_only",
    )

    check(
        "Inference source retained",
        len(inferred["inferred_evidence"]) == 1,
    )

    certification_related = expect_level(
        "Technical skill from certification classified correctly",
        build_profile(
            "Python",
            [
                source(
                    "certification",
                    "Python Programming Certificate",
                )
            ],
        ),
        "Python",
        "certification_related",
    )

    check(
        "Certification-related evidence retained",
        len(
            certification_related["certification_evidence"]
        ) == 1,
    )


    print("\n========== CREDENTIAL ASSESSMENT ==========")

    credential = expect_level(
        "CCNA requires credential assessment",
        build_profile(
            "CCNA",
            [
                source(
                    "certification",
                    "Cisco CCNA",
                )
            ],
        ),
        "CCNA",
        "credential_review",
    )

    check(
        "Certification skill type preserved",
        credential["skill_type"] == "certification",
    )

    expect_level(
        "Certification listed as a skill requires review",
        build_profile(
            "CompTIA Security+",
            [
                source(
                    "explicit_skill",
                    "Certifications",
                )
            ],
        ),
        "CompTIA Security+",
        "credential_review",
    )

    expect_level(
        "Project reference does not establish credential ownership",
        build_profile(
            "CCNA",
            [
                source(
                    "project_description",
                    "CCNA networking lab",
                )
            ],
        ),
        "CCNA",
        "credential_review",
    )


    print("\n========== UNVERIFIED EVIDENCE ==========")

    expect_level(
        "Missing evidence records handled",
        {"skills": ["Python"]},
        "Python",
        "unverified",
    )

    expect_level(
        "Empty evidence sources handled",
        build_profile("Python", []),
        "Python",
        "unverified",
    )

    expect_level(
        "Unknown source type remains unverified",
        build_profile(
            "Python",
            [
                source(
                    "unknown_source",
                    "Unknown evidence",
                )
            ],
        ),
        "Python",
        "unverified",
    )

    expect_level(
        "Project reference without detail is unverified",
        build_profile(
            "Python",
            [
                source(
                    "project_technology",
                    "",
                )
            ],
        ),
        "Python",
        "unverified",
    )

    expect_level(
        "Unrelated skill evidence is excluded",
        listed_profile,
        "Docker",
        "unverified",
    )

    expect_level(
        "Empty profile handled",
        {},
        "Python",
        "unverified",
    )


    print("\n========== EVIDENCE PRECEDENCE ==========")

    combined = build_profile(
        "Python",
        [
            source(
                "explicit_skill",
                "Programming Languages",
            ),
            source(
                "skill_implication",
                "Programming coursework",
            ),
            source(
                "project_technology",
                "AI Resume Analyzer",
            ),
        ],
    )

    combined_result = expect_level(
        "Practical support takes precedence",
        combined,
        "Python",
        "practical_support",
    )

    check(
        "All supporting evidence categories retained",
        len(combined_result["practical_evidence"]) == 1
        and len(combined_result["explicit_evidence"]) == 1
        and len(combined_result["inferred_evidence"]) == 1,
    )

    expect_level(
        "Explicit evidence takes precedence over inference",
        build_profile(
            "Python",
            [
                source(
                    "explicit_skill",
                    "Programming Languages",
                ),
                source(
                    "skill_implication",
                    "Programming coursework",
                ),
            ],
        ),
        "Python",
        "listed_only",
    )

    expect_level(
        "Practical evidence takes precedence over certification mention",
        build_profile(
            "Python",
            [
                source(
                    "certification",
                    "Python Certificate",
                ),
                source(
                    "experience",
                    "Developer Internship",
                ),
            ],
        ),
        "Python",
        "practical_support",
    )


    print("\n========== NORMALIZATION AND DUPLICATES ==========")

    expect_level(
        "Skill lookup is case-insensitive",
        listed_profile,
        "python",
        "listed_only",
    )

    expect_level(
        "Skill whitespace normalized",
        listed_profile,
        "  Python  ",
        "listed_only",
    )

    expect_level(
        "Evidence source name normalized",
        build_profile(
            "Python",
            [
                source(
                    " PROJECT_TECHNOLOGY ",
                    "Analytics Dashboard",
                )
            ],
        ),
        "Python",
        "practical_support",
    )

    duplicate = source(
        "project_technology",
        "Analytics Dashboard",
    )

    duplicate_result = assess_skill_evidence(
        build_profile(
            "Python",
            [
                duplicate,
                deepcopy(duplicate),
            ],
        ),
        "Python",
    )

    check(
        "Duplicate practical evidence removed",
        len(duplicate_result["practical_evidence"]) == 1,
    )

    check(
        "Duplicate source types removed",
        duplicate_result["source_types"]
        == ["project_technology"],
    )


    print("\n========== MALFORMED RECORDS ==========")

    malformed_profile = {
        "skills": ["Python"],
        "skill_evidence": [
            None,
            "invalid record",
            {
                "skill": "Python",
                "sources": [
                    None,
                    "invalid source",
                    {},
                    source(
                        "explicit_skill",
                        "Programming Languages",
                    ),
                ],
            },
        ],
    }

    expect_level(
        "Malformed records do not prevent valid assessment",
        malformed_profile,
        "Python",
        "listed_only",
    )

    expect_level(
        "Invalid sources collection handled",
        {
            "skill_evidence": [
                {
                    "skill": "Python",
                    "sources": None,
                }
            ],
        },
        "Python",
        "unverified",
    )

    expect_invalid(
        "Invalid profile rejected",
        None,
        "Python",
    )

    expect_invalid(
        "Empty skill rejected",
        {},
        "",
    )

    expect_invalid(
        "Whitespace-only skill rejected",
        {},
        "   ",
    )

    expect_invalid(
        "Non-string skill rejected",
        {},
        123,
    )


    print("\n========== DETERMINISM AND IMMUTABILITY ==========")

    original = deepcopy(combined)

    first = assess_skill_evidence(
        combined,
        "Python",
    )

    second = assess_skill_evidence(
        combined,
        "Python",
    )

    check(
        "Repeated assessment is deterministic",
        first == second,
    )

    check(
        "Assessment does not mutate student profile",
        combined == original,
    )

    first["student_evidence"][0]["sources"][0]["detail"] = (
        "Modified evidence"
    )

    check(
        "Returned evidence is independently copied",
        combined == original,
    )

    check(
        "Evidence assessment includes explanatory reason",
        bool(second["reason"].strip()),
    )

    check(
        "Technical skill type preserved",
        second["skill_type"] == "technical",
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
