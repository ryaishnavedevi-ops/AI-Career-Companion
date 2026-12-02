from copy import deepcopy

from app.student_job_comparator import compare_student_job
from app.skill_gap_classifier import classify_skill_gaps
from app.skill_gap_certification import classify_certification_gaps
from app.skill_gap_reconciliation import reconcile_credential_gaps


from app.skill_gap_classifier import (
    classify_education_gap,
    classify_experience_gap,
)

from app.skill_gap_qualification import (
    classify_job_qualifications,
)

from app.skill_gap_reconciliation import (
    reconcile_education_experience_gaps,
)

results = []


def check(name, condition):

    success = bool(condition)
    results.append((name, success))

    print(
        f"[{'PASS' if success else 'FAIL'}] {name}"
    )


def make_profile(**overrides):

    profile = {
        "skills": [],
        "skill_evidence": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
    }

    profile.update(overrides)

    return profile


def make_job(
    statements,
    required=None,
    preferred=None,
    **overrides,
):

    job = {
        "job_id": "RECONCILIATION-TEST",
        "job_title": "Network Security Intern",
        "company": "Test Company",
        "domain": "Cybersecurity",
        "required_skills": (
            required if required is not None else []
        ),
        "preferred_skills": (
            preferred if preferred is not None else []
        ),
        "qualifications": statements,
        "responsibilities": [],
        "education_requirements": None,
        "experience_requirements": None,
        "job_description": "",
    }

    job.update(overrides)

    return job


def build_gaps(profile, job):

    comparison = compare_student_job(
        profile,
        job,
        reference_year=2026,
    )

    return (
        classify_skill_gaps(
            profile,
            job,
            comparison,
            include_partial_evidence=True,
        )
        + classify_certification_gaps(profile, job)
    )


def analyze(profile, job):

    gaps = build_gaps(profile, job)

    return reconcile_credential_gaps(
        gaps,
        profile,
        job,
    )


def has_adjustment(result, adjustment_type):

    return any(
        item["type"] == adjustment_type
        for item in result["adjustments"]
    )


def check_raises(name, function):

    try:
        function()

    except ValueError:
        check(name, True)

    else:
        check(name, False)
        
def test_education_experience_reconciliation():

    print("\n========== EDUCATION EXPERIENCE RECONCILIATION ==========")

    profile = make_profile()

    statement = (
        "Bachelor degree or equivalent professional "
        "experience is required."
    )

    job = make_job(
        [statement],
        education_requirements=statement,
        experience_requirements=statement,
    )

    def build_overlap_gaps(profile, job):

        comparison = compare_student_job(
            profile,
            job,
            reference_year=2026,
        )

        components = comparison["components"]

        gaps = [
            classify_education_gap(
                components["education"],
                profile,
                job,
            ),
            classify_experience_gap(
                components["experience"],
                profile,
                job,
            ),
        ]

        return [
            gap for gap in gaps
            if gap is not None
        ] + classify_job_qualifications(
            profile,
            job,
            comparison,
        )["gaps"]

    raw = build_overlap_gaps(profile, job)

    original = [
        gap.model_dump()
        for gap in raw
    ]

    result = reconcile_education_experience_gaps(raw)
    gaps = result["gaps"]

    check(
        "Alternative requirement initially has three gaps",
        len(raw) == 3,
    )

    check(
        "Alternative requirement consolidates into one gap",
        len(gaps) == 1,
    )

    check(
        "Qualification component retained",
        len(gaps) == 1
        and gaps[0].component == "qualifications",
    )

    check(
        "Combined qualification remains required",
        len(gaps) == 1
        and gaps[0].requirement_level == "required",
    )

    check(
        "Combined qualification has medium priority",
        len(gaps) == 1
        and gaps[0].priority == "medium",
    )

    check(
        "Combined qualification remains unverified",
        len(gaps) == 1
        and gaps[0].evidence_status == "unverified",
    )

    check(
        "Both qualification pathways preserved",
        len(gaps) == 1
        and len(gaps[0].alternative_options) == 2,
    )

    check(
        "Equivalent experience constraint preserved",
        len(gaps) == 1
        and "equivalent_experience"
        in gaps[0].unresolved_constraints,
    )

    check(
        "Two consolidation adjustments retained",
        len(result["adjustments"]) == 2
        and all(
            item["type"]
            == "education_experience_alternative_consolidated"
            for item in result["adjustments"]
        ),
    )

    check(
        "Original overlap gaps remain unchanged",
        [gap.model_dump() for gap in raw] == original,
    )

    independent_job = make_job(
        [
            "Bachelor degree is required.",
            "Professional experience is required.",
        ],
        education_requirements=(
            "Bachelor degree is required."
        ),
        experience_requirements=(
            "Professional experience is required."
        ),
    )

    independent = build_overlap_gaps(
        profile,
        independent_job,
    )

    result = reconcile_education_experience_gaps(
        independent
    )

    check(
        "Independent requirements remain separate",
        len(independent) == 2
        and len(result["gaps"]) == 2,
    )

    check(
        "Independent requirements remain unchanged",
        [gap.model_dump() for gap in result["gaps"]]
        == [
            gap.model_dump()
            for gap in sorted(
                independent,
                key=lambda gap: (
                    0 if gap.priority == "high" else 1
                ),
            )
        ],
    )

    check(
        "Independent requirements have no adjustments",
        result["adjustments"] == [],
    )

    check(
        "Empty gap list handled correctly",
        reconcile_education_experience_gaps([]) == {
            "gaps": [],
            "adjustments": [],
        },
    )

    check_raises(
        "Reject invalid overlap gap list",
        lambda: reconcile_education_experience_gaps(None),
    )

    check_raises(
        "Reject invalid overlap gap item",
        lambda: reconcile_education_experience_gaps([{}]),
    )

    check_raises(
        "Reject duplicate overlap gap identifiers",
        lambda: reconcile_education_experience_gaps(
            raw + raw
        ),
    )


def main():

    results.clear()

    profile = make_profile()

    print("\n========== CREDENTIAL CONSOLIDATION ==========")

    job = make_job(
        ["CCNA certification is required."],
        required=["CCNA"],
    )

    result = analyze(profile, job)
    gaps = result["gaps"]

    check(
        "Mandatory credential produces one gap",
        len(gaps) == 1,
    )

    check(
        "Specialized certification gap retained",
        len(gaps) == 1
        and gaps[0].component == "certifications",
    )

    check(
        "Mandatory credential remains high priority",
        len(gaps) == 1
        and gaps[0].priority == "high",
    )

    check(
        "Credential consolidation audit retained",
        has_adjustment(
            result,
            "credential_gap_consolidated",
        ),
    )

    documented = make_profile(
        certifications=["CCNA"],
    )

    result = analyze(documented, job)

    check(
        "Documented credential has no missing gap",
        len(result["gaps"]) == 0,
    )

    check(
        "Documented credential adjustment retained",
        has_adjustment(
            result,
            "documented_credential_requirement",
        ),
    )

    print("\n========== NEGATED REQUIREMENTS ==========")

    job = make_job(
        ["CCNA certification is not required."],
        required=["CCNA"],
    )

    result = analyze(profile, job)

    check(
        "Explicitly excluded credential has no gap",
        len(result["gaps"]) == 0,
    )

    check(
        "Credential exclusion audit retained",
        has_adjustment(
            result,
            "credential_not_required",
        ),
    )

    job = make_job(
        ["Experience with CCNA topics is not required."],
        required=["CCNA"],
    )

    result = analyze(profile, job)

    check(
        "Experience negation does not exclude credential",
        not has_adjustment(
            result,
            "credential_not_required",
        ),
    )

    print("\n========== FUTURE CERTIFICATION ==========")

    job = make_job(
        ["Willingness to obtain CCNA certification."],
        required=["CCNA"],
    )

    result = analyze(profile, job)

    check(
        "Future credential objective has no current gap",
        len(result["gaps"]) == 0,
    )

    print("\n========== REQUIREMENT CONFLICTS ==========")

    job = make_job(
        [
            "CCNA certification is required.",
            "CCNA certification is not required.",
        ],
        required=["CCNA"],
    )

    result = analyze(profile, job)
    gaps = result["gaps"]

    check(
        "Conflicting credential statements retain one gap",
        len(gaps) == 1,
    )

    check(
        "Conflicting credential level is unknown",
        len(gaps) == 1
        and gaps[0].requirement_level == "unknown",
    )

    check(
        "Conflicting credential priority is medium",
        len(gaps) == 1
        and gaps[0].priority == "medium",
    )

    check(
        "Conflicting credential evidence is unverified",
        len(gaps) == 1
        and gaps[0].evidence_status == "unverified",
    )

    check(
        "Conflicting credential adjustment retained",
        has_adjustment(
            result,
            "conflicting_credential_requirements",
        ),
    )

    print("\n========== LEVEL DISCREPANCIES ==========")

    cases = [
        (
            ["CCNA"],
            [],
            "CCNA certification is preferred.",
        ),
        (
            [],
            ["CCNA"],
            "CCNA certification is required.",
        ),
    ]

    for index, (required, preferred, statement) in enumerate(
        cases,
        start=1,
    ):

        job = make_job(
            [statement],
            required=required,
            preferred=preferred,
        )

        result = analyze(profile, job)
        gaps = result["gaps"]

        check(
            f"Discrepancy {index}: one retained gap",
            len(gaps) == 1,
        )

        check(
            f"Discrepancy {index}: unknown level",
            len(gaps) == 1
            and gaps[0].requirement_level == "unknown",
        )

        check(
            f"Discrepancy {index}: medium priority",
            len(gaps) == 1
            and gaps[0].priority == "medium",
        )

        check(
            f"Discrepancy {index}: unverified evidence",
            len(gaps) == 1
            and gaps[0].evidence_status == "unverified",
        )

        check(
            f"Discrepancy {index}: audit retained",
            has_adjustment(
                result,
                "credential_requirement_level_discrepancy",
            ),
        )

    print("\n========== MIXED ALTERNATIVES ==========")

    statement = (
        "CCNA certification or knowledge of "
        "computer networking is required."
    )

    job = make_job(
        [statement],
        required=["CCNA", "Computer Networking"],
    )

    result = analyze(profile, job)
    gaps = result["gaps"]

    check(
        "Mixed alternatives consolidate into one gap",
        len(gaps) == 1,
    )

    check(
        "Mixed alternative skill type retained",
        len(gaps) == 1
        and gaps[0].skill_type == "mixed",
    )

    check(
        "Mixed alternative priority is medium",
        len(gaps) == 1
        and gaps[0].priority == "medium",
    )

    check(
        "Both alternative options retained",
        len(gaps) == 1
        and {
            option.casefold()
            for option in gaps[0].alternative_options
        } == {"ccna", "computer networking"},
    )

    check(
        "Two consolidation adjustments retained",
        sum(
            item["type"]
            == "mixed_alternative_gap_consolidated"
            for item in result["adjustments"]
        ) == 2,
    )

    result = analyze(documented, job)
    gaps = result["gaps"]

    check(
        "Documented mixed credential has no high gap",
        not any(
            gap.priority in {"critical", "high"}
            for gap in gaps
        ),
    )

    check(
        "Documented mixed credential evidence retained",
        any(
            evidence.get("record_status") == "documented"
            for gap in gaps
            for evidence in gap.student_evidence
        ),
    )

    technical_profile = make_profile(
        skills=["Computer Networking"],
        skill_evidence=[
            {
                "skill": "Computer Networking",
                "sources": [
                    {
                        "source": "project_technology",
                        "detail": "Network Monitoring Project",
                    },
                ],
            },
        ],
    )

    result = analyze(technical_profile, job)
    gaps = result["gaps"]

    check(
        "Technical alternative retains one review",
        len(gaps) == 1,
    )

    check(
        "Technical project evidence retained",
        any(
            source.get("detail")
            == "Network Monitoring Project"
            for gap in gaps
            for evidence in gap.student_evidence
            for source in evidence.get("sources", [])
        ),
    )

    check(
        "Technical practical support constraint retained",
        any(
            "technical_alternative_practical_support"
            in gap.unresolved_constraints
            for gap in gaps
        ),
    )

    check(
        "Technical alternative has no high-priority gap",
        not any(
            gap.priority in {"critical", "high"}
            for gap in gaps
        ),
    )

    print("\n========== INDEPENDENT REQUIREMENTS ==========")

    job = make_job(
        [
            statement,
            "Computer Networking is required.",
        ],
        required=["CCNA", "Computer Networking"],
    )

    result = analyze(profile, job)

    check(
        "Independent technical requirement preserved",
        any(
            gap.component == "required_skills"
            and gap.requirement == "Computer Networking"
            and gap.priority == "high"
            for gap in result["gaps"]
        ),
    )

    check(
        "Unsafe mixed consolidation prevented",
        not has_adjustment(
            result,
            "mixed_alternative_gap_consolidated",
        ),
    )

    print("\n========== INPUT VALIDATION ==========")

    job = make_job(
        ["CCNA certification is required."],
        required=["CCNA"],
    )

    raw_gaps = build_gaps(profile, job)

    check_raises(
        "Reject non-list gaps",
        lambda: reconcile_credential_gaps(
            None, profile, job
        ),
    )

    check_raises(
        "Reject invalid profile",
        lambda: reconcile_credential_gaps(
            raw_gaps, None, job
        ),
    )

    check_raises(
        "Reject invalid job",
        lambda: reconcile_credential_gaps(
            raw_gaps, profile, None
        ),
    )

    check_raises(
        "Reject invalid gap item",
        lambda: reconcile_credential_gaps(
            [{}], profile, job
        ),
    )

    check_raises(
        "Reject duplicate gap identifiers",
        lambda: reconcile_credential_gaps(
            raw_gaps + raw_gaps,
            profile,
            job,
        ),
    )

    check_raises(
        "Reject incomplete specialized assessment",
        lambda: reconcile_credential_gaps(
            [
                gap for gap in raw_gaps
                if gap.component != "certifications"
            ],
            profile,
            job,
        ),
    )

    print("\n========== INPUT IMMUTABILITY ==========")

    original_profile = deepcopy(profile)
    original_job = deepcopy(job)

    original_gaps = [
        gap.model_dump()
        for gap in raw_gaps
    ]

    result = reconcile_credential_gaps(
        raw_gaps,
        profile,
        job,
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
        "Input gap objects remain unchanged",
        [
            gap.model_dump()
            for gap in raw_gaps
        ] == original_gaps,
    )

    check(
        "Output gap identifiers remain unique",
        len({
            gap.gap_id
            for gap in result["gaps"]
        }) == len(result["gaps"]),
    )
    
    test_education_experience_reconciliation()

    print("\n========== TEST SUMMARY ==========")

    total = len(results)
    passed = sum(success for _, success in results)
    failed = total - passed

    print("Total checks:", total)
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:

        print("\nFailed checks:")

        for name, success in results:

            if not success:
                print("-", name)

    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()