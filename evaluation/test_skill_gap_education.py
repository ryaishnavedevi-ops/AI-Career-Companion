from copy import deepcopy

from app.job_education_matcher import match_job_education

from app.skill_gap_classifier import (
    classify_education_gap,
)

from app.skill_gap_schema import SkillGapItem


results = []

REFERENCE_YEAR = 2026


def check(name, condition):

    passed = bool(condition)

    results.append((name, passed))

    print(
        f"[{'PASS' if passed else 'FAIL'}] {name}"
    )


def build_profile(
    qualification=None,
    dates="August 2023 - May 2027",
):

    records = []

    if qualification is not None:

        records.append({
            "qualification": qualification,
            "dates": dates,
            "institution": "Example University",
            "result": "",
        })

    return {
        "education": records,
    }


def build_job(requirement=None, description=""):

    return {
        "job_id": "EDU001",
        "title": "Research Intern",
        "company": "Example Company",
        "education_requirements": requirement,
        "job_description": description,
    }


def evaluate(profile, job):

    comparison = match_job_education(
        profile,
        job,
        reference_year=REFERENCE_YEAR,
    )

    gap = classify_education_gap(
        comparison,
        profile,
        job,
    )

    return comparison, gap


def expect_invalid(
    name,
    comparison,
    profile,
    job,
):

    try:

        classify_education_gap(
            comparison,
            profile,
            job,
        )

    except ValueError:

        check(name, True)

    else:

        check(name, False)


def main():

    results.clear()

    bachelor = build_profile(
        "Bachelor of Science in Computer Science"
    )

    bachelor_job = build_job(
        "Currently pursuing a bachelor's degree "
        "in Computer Science."
    )


    print("\n========== MATCHED AND UNSPECIFIED ==========")

    comparison, gap = evaluate(
        bachelor,
        bachelor_job,
    )

    check(
        "M2 recognizes matching education",
        comparison["status"] == "matched",
    )

    check(
        "Matched education produces no gap",
        gap is None,
    )

    check(
        "Matched education ratio remains one",
        comparison["match_ratio"] == 1.0,
    )

    comparison, gap = evaluate(
        bachelor,
        build_job(),
    )

    check(
        "Unspecified education recognized",
        comparison["status"] == "not_specified",
    )

    check(
        "Unspecified education produces no gap",
        gap is None,
    )


    print("\n========== MANDATORY DOCTORAL REQUIREMENT ==========")

    doctoral_job = build_job(
        description=(
            "Minimum Qualifications\n"
            "PhD students in Computer Science.\n"
            "Preferred Qualifications\n"
            "Research experience."
        )
    )

    doctoral_comparison, doctoral_gap = evaluate(
        bachelor,
        doctoral_job,
    )

    print(
        "M2 doctoral comparison:",
        doctoral_comparison,
    )

    check(
        "M2 detects mandatory degree requirement",
        doctoral_comparison["mandatory_requirement"]
        is True,
    )

    check(
        "M2 confirms degree mismatch",
        doctoral_comparison["confirmed_degree_mismatch"]
        is True,
    )

    check(
        "M2 mismatch status preserved",
        doctoral_comparison["status"] == "mismatch",
    )

    check(
        "Confirmed mismatch produces validated gap",
        isinstance(doctoral_gap, SkillGapItem),
    )

    check(
        "Education gap category assigned",
        doctoral_gap.category == "education_gap",
    )

    check(
        "Education component assigned",
        doctoral_gap.component == "education",
    )

    check(
        "Mandatory mismatch receives critical priority",
        doctoral_gap.priority == "critical",
    )

    check(
        "Confirmed mismatch evidence status assigned",
        doctoral_gap.evidence_status
        == "confirmed_mismatch",
    )

    check(
        "Mandatory requirement level preserved",
        doctoral_gap.requirement_level == "required",
    )

    check(
        "Education skill type is not applicable",
        doctoral_gap.skill_type == "not_applicable",
    )

    check(
        "Original education requirement preserved",
        doctoral_gap.requirement
        == doctoral_comparison["requirement"],
    )

    check(
        "Job evidence retained",
        doctoral_gap.requirement
        in doctoral_gap.job_evidence,
    )

    check(
        "Student education evidence retained",
        bool(doctoral_gap.student_evidence),
    )

    check(
        "Role-specific importance included",
        doctoral_job["title"]
        in doctoral_gap.role_importance,
    )

    check(
        "Mismatch explanation acknowledges profile limits",
        "available profile information"
        in doctoral_gap.explanation,
    )

    doctoral_student = build_profile(
        "PhD in Computer Science",
        "September 2024 - June 2028",
    )

    comparison, gap = evaluate(
        doctoral_student,
        doctoral_job,
    )

    check(
        "Matching doctoral student recognized",
        comparison["status"] == "matched",
    )

    check(
        "Matching doctoral student produces no gap",
        gap is None,
    )


    print("\n========== MISSING EDUCATION EVIDENCE ==========")

    empty_profile = build_profile()

    comparison, gap = evaluate(
        empty_profile,
        doctoral_job,
    )

    check(
        "Empty education remains unknown",
        comparison["status"] == "unknown",
    )

    check(
        "Missing education does not confirm mismatch",
        comparison["confirmed_degree_mismatch"]
        is False,
    )

    check(
        "Missing mandatory education receives high priority",
        gap.priority == "high",
    )

    check(
        "Missing education evidence classified correctly",
        gap.evidence_status == "missing_evidence",
    )

    check(
        "No fabricated education evidence",
        gap.student_evidence == [],
    )

    check(
        "Missing evidence explanation avoids rejection",
        "do not establish"
        in gap.explanation,
    )

    comparison, gap = evaluate(
        empty_profile,
        bachelor_job,
    )

    check(
        "Unknown mandatory status receives medium priority",
        gap.priority == "medium",
    )

    check(
        "Unknown requirement level preserved",
        gap.requirement_level == "unknown",
    )


    print("\n========== PARTIAL EDUCATION ALIGNMENT ==========")

    unknown_dates = build_profile(
        "Bachelor of Science in Computer Science",
        "",
    )

    comparison, gap = evaluate(
        unknown_dates,
        bachelor_job,
    )

    check(
        "Unknown enrollment produces partial match",
        comparison["status"] == "partial_match",
    )

    check(
        "Partial education evidence classified correctly",
        gap.evidence_status == "partial_evidence",
    )

    check(
        "Unverified enrollment constraint retained",
        "enrollment_status_unverified"
        in gap.unresolved_constraints,
    )

    check(
        "Partial alignment receives medium priority",
        gap.priority == "medium",
    )

    integrated = build_profile(
        "Integrated Bachelor and Master of Science "
        "in Computer Science"
    )

    comparison, gap = evaluate(
        integrated,
        bachelor_job,
    )

    check(
        "Integrated degree requires eligibility review",
        comparison["status"] == "partial_match",
    )

    check(
        "Integrated degree constraint retained",
        "integrated_program_eligibility"
        in gap.unresolved_constraints,
    )

    gpa_job = build_job(
        "Currently pursuing a bachelor's degree "
        "in Computer Science with a minimum GPA of 3.5."
    )

    comparison, gap = evaluate(
        bachelor,
        gpa_job,
    )

    check(
        "Additional GPA criterion remains unresolved",
        comparison["status"] == "partial_match",
    )

    check(
        "Academic performance constraint retained",
        "academic_performance"
        in gap.unresolved_constraints,
    )

    doctoral_unknown_dates = build_profile(
        "PhD in Computer Science",
        "",
    )

    comparison, gap = evaluate(
        doctoral_unknown_dates,
        doctoral_job,
    )

    check(
        "Mandatory partial alignment receives high priority",
        gap.priority == "high"
        and gap.evidence_status == "partial_evidence",
    )


    print("\n========== UNVERIFIED EDUCATION ==========")

    unrelated_profile = build_profile(
        "Bachelor of Science in Finance"
    )

    comparison, gap = evaluate(
        unrelated_profile,
        bachelor_job,
    )

    check(
        "Unmatched academic field remains unknown",
        comparison["status"] == "unknown",
    )

    check(
        "Unmatched field classified as unverified",
        gap.evidence_status == "unverified",
    )

    check(
        "Unverified field is not critical mismatch",
        gap.priority != "critical",
    )

    unknown_degree = build_profile(
        "Academic Program"
    )

    comparison, gap = evaluate(
        unknown_degree,
        doctoral_job,
    )

    check(
        "Unrecognized degree does not confirm mismatch",
        comparison["confirmed_degree_mismatch"]
        is False,
    )

    check(
        "Unrecognized mandatory degree requires review",
        gap.evidence_status == "unverified"
        and gap.priority == "high",
    )

    ambiguous_mismatch = deepcopy(
        doctoral_comparison
    )

    ambiguous_mismatch[
        "confirmed_degree_mismatch"
    ] = False

    ambiguous_gap = classify_education_gap(
        ambiguous_mismatch,
        bachelor,
        doctoral_job,
    )

    check(
        "Unconfirmed mismatch remains unverified",
        ambiguous_gap.evidence_status == "unverified",
    )

    check(
        "Unconfirmed mismatch does not receive critical priority",
        ambiguous_gap.priority == "high",
    )


    print("\n========== INPUT VALIDATION ==========")

    expect_invalid(
        "Invalid comparison rejected",
        None,
        bachelor,
        doctoral_job,
    )

    expect_invalid(
        "Invalid profile rejected",
        doctoral_comparison,
        None,
        doctoral_job,
    )

    expect_invalid(
        "Invalid job rejected",
        doctoral_comparison,
        bachelor,
        None,
    )

    for field, value, name in [
        (
            "status",
            "invalid",
            "Unsupported education status rejected",
        ),
        (
            "mandatory_requirement",
            "true",
            "Invalid mandatory flag rejected",
        ),
        (
            "confirmed_degree_mismatch",
            "true",
            "Invalid mismatch flag rejected",
        ),
        (
            "mandatory_requirement",
            None,
            "Contradictory mandatory mismatch rejected",
        ),
        (
            "status",
            "matched",
            "Contradictory matched status rejected",
        ),
        (
            "requirement",
            "",
            "Empty evaluated requirement rejected",
        ),
        (
            "education_comparison",
            {},
            "Invalid comparison evidence rejected",
        ),
        (
            "matched_evidence",
            {},
            "Invalid matched evidence rejected",
        ),
    ]:

        invalid = deepcopy(
            doctoral_comparison
        )

        invalid[field] = value

        expect_invalid(
            name,
            invalid,
            bachelor,
            doctoral_job,
        )

    expect_invalid(
        "Invalid education records rejected",
        doctoral_comparison,
        {"education": {}},
        doctoral_job,
    )

    unsupported_mismatch = deepcopy(
        doctoral_comparison
    )

    unsupported_mismatch[
        "education_comparison"
    ] = []

    unsupported_mismatch[
        "matched_evidence"
    ] = []

    expect_invalid(
        "Confirmed mismatch without evidence rejected",
        unsupported_mismatch,
        empty_profile,
        doctoral_job,
    )


    print("\n========== DETERMINISM AND IMMUTABILITY ==========")

    original_profile = deepcopy(bachelor)
    original_job = deepcopy(doctoral_job)
    original_comparison = deepcopy(
        doctoral_comparison
    )

    first = classify_education_gap(
        doctoral_comparison,
        bachelor,
        doctoral_job,
    )

    second = classify_education_gap(
        doctoral_comparison,
        bachelor,
        doctoral_job,
    )

    check(
        "Repeated education classification is deterministic",
        first == second,
    )

    check(
        "Education gap identifier remains stable",
        first.gap_id == second.gap_id,
    )

    check(
        "Student profile remains unchanged",
        bachelor == original_profile,
    )

    check(
        "Job posting remains unchanged",
        doctoral_job == original_job,
    )

    check(
        "M2 education comparison remains unchanged",
        doctoral_comparison == original_comparison,
    )

    first.student_evidence[0][
        "qualification"
    ] = "Modified qualification"

    check(
        "Returned education evidence independently copied",
        doctoral_comparison == original_comparison
        and bachelor == original_profile,
    )

    check(
        "Original mismatch ratio remains unchanged",
        doctoral_comparison["match_ratio"] == 0.0,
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
