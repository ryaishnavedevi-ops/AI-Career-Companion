from copy import deepcopy

from app.job_resume_matcher import compare_skills

from app.skill_gap_classifier import (
    classify_partial_skill_requirement,
)

from app.skill_gap_schema import SkillGapItem


results = []

JOB = {
    "job_id": "TEST001",
    "title": "Software Engineering Intern",
    "company": "Example Company",
}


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


def build_profile(skills, records=None):

    return {
        "skills": skills,
        "skill_evidence": records or [],
    }


def build_requirement(
    profile,
    skills,
    alternatives=None,
):

    comparison = compare_skills(
        profile["skills"],
        skills,
        alternative_groups=alternatives,
    )

    requirements = comparison["requirement_results"]

    assert len(requirements) == 1

    return requirements[0]


def classify(
    profile,
    skills,
    component="required_skills",
    alternatives=None,
):

    requirement = build_requirement(
        profile,
        skills,
        alternatives,
    )

    return classify_partial_skill_requirement(
        requirement,
        component,
        profile,
        JOB,
    )


def expect_invalid(
    name,
    requirement,
    component,
    profile,
    job,
):

    try:

        classify_partial_skill_requirement(
            requirement,
            component,
            profile,
            job,
        )

    except ValueError:

        check(name, True)

    else:

        check(name, False)


def main():

    results.clear()

    print("\n========== PRACTICAL SUPPORT ==========")

    for kind in [
        "project_technology",
        "project_description",
        "experience",
    ]:

        profile = build_profile(
            ["Python"],
            [
                evidence(
                    "Python",
                    kind,
                    "Resume Analyzer Project",
                )
            ],
        )

        check(
            f"{kind} prevents unnecessary partial gap",
            classify(profile, ["Python"]) is None,
        )


    print("\n========== PARTIAL EVIDENCE ==========")

    listed_profile = build_profile(
        ["Python"],
        [
            evidence(
                "Python",
                "explicit_skill",
                "Programming Languages",
            )
        ],
    )

    gap = classify(
        listed_profile,
        ["Python"],
    )

    check(
        "Listed skill produces a partial gap",
        isinstance(gap, SkillGapItem),
    )

    check(
        "Correct partial gap category",
        gap.category == "partial_skill_evidence",
    )

    check(
        "Correct partial evidence status",
        gap.evidence_status == "partial_evidence",
    )

    check(
        "Required partial gap receives medium priority",
        gap.priority == "medium",
    )

    check(
        "Required skill level preserved",
        gap.requirement_level == "required",
    )

    check(
        "Required skill component preserved",
        gap.component == "required_skills",
    )

    check(
        "Technical skill type preserved",
        gap.skill_type == "technical",
    )

    check(
        "Matched skill preserved",
        gap.matched_options == ["Python"],
    )

    check(
        "Individual requirement has no alternative group",
        gap.alternative_options == [],
    )

    check(
        "Student evidence retained",
        gap.student_evidence
        == listed_profile["skill_evidence"],
    )

    check(
        "Job requirement retained",
        "Python" in gap.job_evidence,
    )

    check(
        "Explanation avoids unsupported proficiency claims",
        "not a confirmed lack of proficiency"
        in gap.explanation,
    )

    check(
        "Role title included in importance explanation",
        JOB["title"] in gap.role_importance,
    )

    preferred_gap = classify(
        listed_profile,
        ["Python"],
        component="preferred_skills",
    )

    check(
        "Preferred partial gap receives low priority",
        preferred_gap.priority == "low",
    )

    check(
        "Preferred skill level preserved",
        preferred_gap.requirement_level == "preferred",
    )

    check(
        "Preferred component preserved",
        preferred_gap.component == "preferred_skills",
    )

    inferred_profile = build_profile(
        ["Programming"],
        [
            evidence(
                "Programming",
                "skill_implication",
                "Python",
            )
        ],
    )

    inferred_gap = classify(
        inferred_profile,
        ["Programming"],
    )

    check(
        "Inferred skill produces partial evidence gap",
        inferred_gap.evidence_status
        == "partial_evidence",
    )

    certification_profile = build_profile(
        ["Python"],
        [
            evidence(
                "Python",
                "certification",
                "Python Programming Certificate",
            )
        ],
    )

    certification_gap = classify(
        certification_profile,
        ["Python"],
    )

    check(
        "Certification-related skill produces partial gap",
        certification_gap.evidence_status
        == "partial_evidence",
    )


    print("\n========== UNVERIFIED EVIDENCE ==========")

    unverified_profile = build_profile(
        ["Python"]
    )

    unverified_gap = classify(
        unverified_profile,
        ["Python"],
    )

    check(
        "Matched skill without evidence produces gap",
        isinstance(
            unverified_gap,
            SkillGapItem,
        ),
    )

    check(
        "Unverified status assigned",
        unverified_gap.evidence_status
        == "unverified",
    )

    check(
        "Unverified gap is not confirmed mismatch",
        unverified_gap.evidence_status
        != "confirmed_mismatch",
    )

    check(
        "No fabricated student evidence",
        unverified_gap.student_evidence == [],
    )

    check(
        "Matched option remains preserved",
        unverified_gap.matched_options
        == ["Python"],
    )


    print("\n========== MISSING AND CREDENTIAL SKILLS ==========")

    check(
        "Missing skill excluded from partial classifier",
        classify(
            build_profile([]),
            ["Docker"],
        ) is None,
    )

    for kind in [
        "explicit_skill",
        "certification",
        "project_description",
    ]:

        credential_profile = build_profile(
            ["CCNA"],
            [
                evidence(
                    "CCNA",
                    kind,
                    "CCNA networking",
                )
            ],
        )

        check(
            f"Credential with {kind} deferred",
            classify(
                credential_profile,
                ["CCNA"],
            ) is None,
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

    practical_profile = build_profile(
        ["Python", "Java"],
        [
            evidence(
                "Python",
                "project_technology",
                "AI Resume Analyzer",
            ),
            evidence(
                "Java",
                "explicit_skill",
                "Programming Languages",
            ),
        ],
    )

    check(
        "One practical alternative prevents partial gap",
        classify(
            practical_profile,
            ["Python", "Java"],
            alternatives=alternatives,
        ) is None,
    )

    alternative_gap = classify(
        listed_profile,
        ["Python", "Java"],
        alternatives=alternatives,
    )

    check(
        "Limited alternative evidence produces one gap",
        isinstance(
            alternative_gap,
            SkillGapItem,
        ),
    )

    check(
        "All alternative options retained",
        set(alternative_gap.alternative_options)
        == {"Python", "Java"},
    )

    check(
        "Only matched alternative retained as matched",
        alternative_gap.matched_options
        == ["Python"],
    )

    check(
        "Alternative source text preserved",
        alternatives[0]["source_text"]
        in alternative_gap.job_evidence,
    )

    check(
        "Alternative explanation preserves one-option rule",
        "one acceptable matched option"
        in alternative_gap.explanation,
    )

    both_listed = build_profile(
        ["Python", "Java"],
        [
            evidence(
                "Python",
                "explicit_skill",
                "Programming Languages",
            ),
            evidence(
                "Java",
                "explicit_skill",
                "Programming Languages",
            ),
        ],
    )

    both_gap = classify(
        both_listed,
        ["Python", "Java"],
        alternatives=alternatives,
    )

    check(
        "Multiple limited matches remain one requirement gap",
        isinstance(both_gap, SkillGapItem)
        and set(both_gap.matched_options)
        == {"Python", "Java"},
    )

    check(
        "Unsatisfied alternative excluded",
        classify(
            build_profile([]),
            ["Python", "Java"],
            alternatives=alternatives,
        ) is None,
    )

    mixed_profile = build_profile(
        ["Python", "Java"],
        [
            evidence(
                "Python",
                "explicit_skill",
                "Programming Languages",
            )
        ],
    )

    mixed_gap = classify(
        mixed_profile,
        ["Python", "Java"],
        alternatives=alternatives,
    )

    check(
        "Limited plus unverified evidence remains partial",
        mixed_gap.evidence_status
        == "partial_evidence",
    )

    unknown_gap = classify(
        build_profile(["Python", "Java"]),
        ["Python", "Java"],
        alternatives=alternatives,
    )

    check(
        "All unverified alternatives produce unverified gap",
        unknown_gap.evidence_status
        == "unverified",
    )


    print("\n========== INPUT VALIDATION ==========")

    valid = build_requirement(
        listed_profile,
        ["Python"],
    )

    expect_invalid(
        "Invalid component rejected",
        valid,
        "education",
        listed_profile,
        JOB,
    )

    expect_invalid(
        "Invalid requirement rejected",
        None,
        "required_skills",
        listed_profile,
        JOB,
    )

    expect_invalid(
        "Invalid profile rejected",
        valid,
        "required_skills",
        None,
        JOB,
    )

    expect_invalid(
        "Invalid job rejected",
        valid,
        "required_skills",
        listed_profile,
        None,
    )

    for field, value, name in [
        (
            "satisfied",
            "true",
            "Non-boolean satisfaction rejected",
        ),
        (
            "type",
            "invalid",
            "Unsupported requirement type rejected",
        ),
        (
            "requirement",
            "",
            "Empty requirement rejected",
        ),
        (
            "skills",
            [],
            "Empty skill options rejected",
        ),
        (
            "matched_options",
            [],
            "Satisfied requirement without matches rejected",
        ),
        (
            "matched_options",
            ["Docker"],
            "Unrelated matched option rejected",
        ),
        (
            "type",
            "any_of",
            "Single-option alternative rejected",
        ),
        (
            "skills",
            ["Python", "Java"],
            "Multi-option individual requirement rejected",
        ),
    ]:

        invalid = deepcopy(valid)

        invalid[field] = value

        expect_invalid(
            name,
            invalid,
            "required_skills",
            listed_profile,
            JOB,
        )


    print("\n========== DETERMINISM AND IMMUTABILITY ==========")

    original_profile = deepcopy(listed_profile)
    original_job = deepcopy(JOB)
    original_requirement = deepcopy(valid)

    first = classify_partial_skill_requirement(
        valid,
        "required_skills",
        listed_profile,
        JOB,
    )

    second = classify_partial_skill_requirement(
        valid,
        "required_skills",
        listed_profile,
        JOB,
    )

    check(
        "Repeated classification is deterministic",
        first == second,
    )

    check(
        "Gap identifier remains stable",
        first.gap_id == second.gap_id,
    )

    check(
        "Student profile remains unchanged",
        listed_profile == original_profile,
    )

    check(
        "Job remains unchanged",
        JOB == original_job,
    )

    check(
        "M2 requirement result remains unchanged",
        valid == original_requirement,
    )

    first.student_evidence[0]["sources"][0]["detail"] = (
        "Modified evidence"
    )

    check(
        "Returned evidence is independently copied",
        listed_profile == original_profile,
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
