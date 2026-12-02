from copy import deepcopy
from math import isclose

from app.skill_gap_agent import analyze_skill_gaps
from app.skill_gap_schema import SkillGapResponse


results = []


def check(name, condition):
    results.append(bool(condition))
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}")


def check_raises(name, function):
    try:
        function()
    except ValueError:
        check(name, True)
    else:
        check(name, False)


def make_profile(**overrides):

    profile = {
        "candidate_id": "AGENT-CANDIDATE",
        "resume_id": "AGENT-RESUME",
        "skills": ["Python", "Git"],
        "explicit_skills": ["Python", "Git"],
        "inferred_skills": [],
        "skill_evidence": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
    }

    profile.update(overrides)

    return profile


def make_job(**overrides):

    job = {
        "job_id": "AGENT-JOB",
        "job_title": "Software Engineering Intern",
        "company": "Test Company",
        "domain": "Software Engineering",
        "required_skills": ["Python", "Docker", "Git"],
        "preferred_skills": ["Kubernetes"],
        "education_requirements": None,
        "experience_requirements": None,
        "responsibilities": [],
        "qualifications": [],
        "job_description": "Software engineering internship.",
    }

    job.update(overrides)

    return job


def analyze(profile, job):

    return analyze_skill_gaps(
        profile,
        job,
        reference_year=2026,
    )


def test_complete_analysis():

    print("\n========== COMPLETE AGENT ANALYSIS ==========")

    profile = make_profile()
    job = make_job()

    report = analyze(profile, job)

    check(
        "Agent returns validated response",
        isinstance(report, SkillGapResponse),
    )

    check(
        "Candidate identifier preserved",
        report.candidate_id == profile["candidate_id"],
    )

    check(
        "Resume identifier preserved",
        report.resume_id == profile["resume_id"],
    )

    check(
        "Job identifier preserved",
        report.job_id == job["job_id"],
    )

    check(
        "Job title preserved",
        report.job_title == job["job_title"],
    )

    check(
        "Reference year preserved",
        report.reference_year == 2026,
    )

    check(
        "Required requirement count is correct",
        report.summary.required_skill_requirements == 3,
    )

    check(
        "Matched required requirement count is correct",
        report.summary.matched_required_skill_requirements == 2,
    )

    check(
        "Required skill ratio is correct",
        isclose(
            report.summary.required_skill_match_ratio,
            2 / 3,
        ),
    )

    check(
        "Preferred skill ratio is correct",
        report.summary.preferred_skill_match_ratio == 0,
    )

    check(
        "Four gaps identified",
        report.summary.total_gaps == 4,
    )

    check(
        "One high-priority gap identified",
        report.summary.high_priority_count == 1,
    )

    check(
        "Three medium-priority gaps identified",
        report.summary.medium_priority_count == 3,
    )

    check(
        "Docker is the highest-priority gap",
        report.gaps[0].requirement == "Docker"
        and report.gaps[0].priority == "high",
    )

    check(
        "All gaps receive recommendations",
        all(gap.recommendations for gap in report.gaps),
    )

    check(
        "Six improvement recommendations generated",
        sum(
            len(gap.recommendations)
            for gap in report.gaps
        ) == 6,
    )

    check(
        "Gap identifiers remain unique",
        len({
            gap.gap_id for gap in report.gaps
        }) == len(report.gaps),
    )

    check(
        "Unverified skills are not overstated as strengths",
        report.strengths == [],
    )

    check(
        "All eight component statuses are available",
        set(report.component_statuses) == {
            "required_skills",
            "preferred_skills",
            "education",
            "experience",
            "projects",
            "qualifications",
            "certifications",
            "additional_eligibility",
        },
    )

    check(
        "Analysis limitations are included",
        bool(report.analysis_limitations),
    )

    restored = SkillGapResponse.model_validate_json(
        report.model_dump_json()
    )

    check(
        "Response survives JSON serialization",
        restored.model_dump() == report.model_dump(),
    )


def test_empty_requirements():

    print("\n========== EMPTY REQUIREMENTS ==========")

    report = analyze(
        make_profile(),
        make_job(
            required_skills=[],
            preferred_skills=[],
        ),
    )

    check(
        "No requirements produce no gaps",
        report.summary.total_gaps == 0,
    )

    check(
        "Required ratio is unavailable",
        report.summary.required_skill_match_ratio is None,
    )

    check(
        "Preferred ratio is unavailable",
        report.summary.preferred_skill_match_ratio is None,
    )

    check(
        "No mandatory mismatch inferred",
        not report.summary.mandatory_eligibility_mismatch,
    )


def test_empty_student_evidence():

    print("\n========== EMPTY STUDENT EVIDENCE ==========")

    profile = make_profile(
        skills=[],
        explicit_skills=[],
    )

    report = analyze(profile, make_job())

    check(
        "Empty profile has no required skill matches",
        report.summary.matched_required_skill_requirements == 0,
    )

    check(
        "All four skill requirements have gaps",
        report.summary.total_gaps == 4,
    )

    check(
        "Three missing required skills are high priority",
        report.summary.high_priority_count == 3,
    )

    check(
        "Empty evidence does not imply mandatory ineligibility",
        not report.summary.mandatory_eligibility_mismatch,
    )


def test_alternative_requirements():

    print("\n========== ALTERNATIVE REQUIREMENTS ==========")

    profile = make_profile(
        skills=[],
        explicit_skills=[],
    )

    job = make_job(
        required_skills=[],
        preferred_skills=[],
        qualifications=[
            "Bachelor degree or equivalent professional experience is required."
        ],
    )

    report = analyze(profile, job)

    relevant = [
        gap for gap in report.gaps
        if gap.component in {
            "education",
            "experience",
            "qualifications",
        }
    ]

    check(
        "Standalone education-experience alternative produces one gap",
        len(relevant) == 1,
    )

    check(
        "Alternative requirement remains unverified",
        len(relevant) == 1
        and relevant[0].evidence_status == "unverified",
    )

    check(
        "Both qualification pathways are retained",
        len(relevant) == 1
        and len(relevant[0].alternative_options) == 2,
    )

    check(
        "Alternative pathway receives verification guidance",
        len(relevant) == 1
        and any(
            rec.recommendation_type == "verification"
            for rec in relevant[0].recommendations
        ),
    )

    check(
    "Standalone alternative recognition appears in final report",
    any(
        adjustment.get("type")
        == "education_experience_alternative_recognized"
        for adjustment in report.requirement_adjustments
    ),
)


def test_eligibility_review():

    print("\n========== ELIGIBILITY REVIEW ==========")

    job = make_job(
        required_skills=[],
        preferred_skills=[],
        qualifications=[
            "US citizenship is required."
        ],
    )

    report = analyze(make_profile(), job)

    eligibility_gaps = [
        gap for gap in report.gaps
        if gap.component == "additional_eligibility"
    ]

    check(
        "Eligibility requirement is identified",
        bool(eligibility_gaps),
    )

    check(
        "Eligibility review flag is enabled",
        report.summary.eligibility_review_required,
    )

    check(
        "Unknown citizenship does not imply rejection",
        not report.summary.mandatory_eligibility_mismatch,
    )

    check(
        "Eligibility receives verification recommendations",
        bool(eligibility_gaps)
        and all(
            rec.recommendation_type == "verification"
            for gap in eligibility_gaps
            for rec in gap.recommendations
        ),
    )


def test_consistency():

    print("\n========== CONSISTENCY AND IMMUTABILITY ==========")

    profile = make_profile()
    job = make_job()

    original_profile = deepcopy(profile)
    original_job = deepcopy(job)

    first = analyze(profile, job)
    second = analyze(profile, job)

    check(
        "Student profile remains unchanged",
        profile == original_profile,
    )

    check(
        "Job posting remains unchanged",
        job == original_job,
    )

    check(
        "Repeated analysis is deterministic",
        first.model_dump() == second.model_dump(),
    )

    check(
        "Summary count matches actual gaps",
        first.summary.total_gaps == len(first.gaps),
    )

    check(
        "Priority counts match actual gaps",
        (
            first.summary.critical_priority_count
            + first.summary.high_priority_count
            + first.summary.medium_priority_count
            + first.summary.low_priority_count
        ) == len(first.gaps),
    )


def test_validation():

    print("\n========== INPUT VALIDATION ==========")

    check_raises(
        "Reject invalid profile",
        lambda: analyze(None, make_job()),
    )

    check_raises(
        "Reject invalid job",
        lambda: analyze(make_profile(), None),
    )

    check_raises(
        "Reject missing candidate identifier",
        lambda: analyze(
            make_profile(candidate_id=""),
            make_job(),
        ),
    )

    check_raises(
        "Reject missing resume identifier",
        lambda: analyze(
            make_profile(resume_id=""),
            make_job(),
        ),
    )

    check_raises(
        "Reject missing job identifier",
        lambda: analyze(
            make_profile(),
            make_job(job_id=""),
        ),
    )

    check_raises(
        "Reject missing job title",
        lambda: analyze(
            make_profile(),
            make_job(job_title=""),
        ),
    )

    check_raises(
        "Reject missing company",
        lambda: analyze(
            make_profile(),
            make_job(company=""),
        ),
    )

    check_raises(
        "Reject invalid reference year",
        lambda: analyze_skill_gaps(
            make_profile(),
            make_job(),
            reference_year=1800,
        ),
    )

    check_raises(
        "Reject boolean reference year",
        lambda: analyze_skill_gaps(
            make_profile(),
            make_job(),
            reference_year=True,
        ),
    )


def main():

    results.clear()

    test_complete_analysis()
    test_empty_requirements()
    test_empty_student_evidence()
    test_alternative_requirements()
    test_eligibility_review()
    test_consistency()
    test_validation()

    passed = sum(results)
    failed = len(results) - passed

    print("\n========== TEST SUMMARY ==========")
    print(f"Total checks: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()