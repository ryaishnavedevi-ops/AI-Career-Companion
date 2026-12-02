from copy import deepcopy

from pydantic import ValidationError

from app.skill_gap_schema import (
    SkillGapRequest,
    GapRecommendation,
    SkillGapItem,
    SkillGapSummary,
    SkillGapResponse,
)


results = []


def check(name, condition):

    passed = bool(condition)

    results.append((name, passed))

    print(
        f"[{'PASS' if passed else 'FAIL'}] {name}"
    )


def expect_valid(name, model, payload):

    try:
        model.model_validate(deepcopy(payload))
        check(name, True)

    except Exception as exc:
        check(name, False)
        print(f"       {exc}")


def expect_invalid(
    name,
    model,
    payload,
    expected_error=None,
):

    try:
        model.model_validate(deepcopy(payload))

    except ValidationError as exc:

        if expected_error is None:
            check(name, True)

        else:
            check(
                name,
                expected_error in str(exc)
            )

            if expected_error not in str(exc):
                print(f"       {exc}")

    except Exception as exc:
        check(name, False)
        print(f"       Unexpected error: {exc}")

    else:
        check(name, False)
        print("       Invalid payload was accepted.")


def changed(payload, **updates):

    result = deepcopy(payload)
    result.update(updates)

    return result


def main():

    results.clear()

    request = {
        "candidate_id": "C001",
        "resume_id": "R001",
        "job_id": "J001",
    }

    recommendation = {
        "recommendation_type": "project",
        "title": "Build a Dockerized application",
        "description": (
            "Practice containerizing an existing application."
        ),
        "action_steps": [
            "Learn Docker fundamentals.",
            "Create a Dockerfile.",
            "Build and run the container.",
        ],
        "expected_outcome": (
            "Demonstrate practical Docker usage."
        ),
        "completion_evidence": [
            "Working Dockerfile",
            "Documented container execution",
        ],
    }

    gap = {
        "gap_id": "G001",
        "category": "critical_skill_gap",
        "component": "required_skills",
        "skill_type": "technical",
        "requirement": "Docker",
        "requirement_level": "required",
        "evidence_status": "missing_evidence",
        "priority": "high",
        "job_evidence": [
            "Docker knowledge is required."
        ],
        "student_evidence": [],
        "explanation": (
            "Docker is not evidenced in the student profile."
        ),
        "role_importance": (
            "Docker supports reproducible application deployment."
        ),
        "recommendations": [
            recommendation
        ],
    }

    summary = {
        "total_gaps": 1,
        "critical_priority_count": 0,
        "high_priority_count": 1,
        "medium_priority_count": 0,
        "low_priority_count": 0,
        "required_skill_requirements": 2,
        "matched_required_skill_requirements": 1,
        "preferred_skill_requirements": 0,
        "matched_preferred_skill_requirements": 0,
        "required_skill_match_ratio": 0.5,
        "preferred_skill_match_ratio": None,
        "mandatory_eligibility_mismatch": False,
        "eligibility_review_required": False,
        "gap_counts_by_category": {
            "critical_skill_gap": 1,
        },
        "gap_counts_by_evidence_status": {
            "missing_evidence": 1,
        },
    }

    report = {
        **request,
        "job_title": "Software Engineering Intern",
        "company": "Example Company",
        "domain": "Software Engineering",
        "reference_year": 2026,
        "summary": summary,
        "gaps": [gap],
        "strengths": [
            "Python"
        ],
        "analysis_limitations": [
            "Resume evidence does not establish proficiency."
        ],
    }

    print("\n========== REQUEST VALIDATION ==========")

    expect_valid(
        "Valid request",
        SkillGapRequest,
        request,
    )

    expect_invalid(
        "Empty candidate ID rejected",
        SkillGapRequest,
        changed(request, candidate_id=""),
    )

    expect_invalid(
        "Empty resume ID rejected",
        SkillGapRequest,
        changed(request, resume_id=""),
    )

    expect_invalid(
        "Empty job ID rejected",
        SkillGapRequest,
        changed(request, job_id=""),
    )

    expect_invalid(
        "Oversized job ID rejected",
        SkillGapRequest,
        changed(request, job_id="X" * 101),
    )

    expect_invalid(
        "Unexpected request field rejected",
        SkillGapRequest,
        changed(request, unexpected=True),
    )

    print("\n========== RECOMMENDATION VALIDATION ==========")

    expect_valid(
        "Valid recommendation",
        GapRecommendation,
        recommendation,
    )

    expect_invalid(
        "Invalid recommendation type rejected",
        GapRecommendation,
        changed(
            recommendation,
            recommendation_type="unsupported",
        ),
    )

    expect_invalid(
        "Empty recommendation title rejected",
        GapRecommendation,
        changed(recommendation, title=""),
    )

    expect_invalid(
        "Empty expected outcome rejected",
        GapRecommendation,
        changed(
            recommendation,
            expected_outcome="",
        ),
    )

    print("\n========== GAP ITEM VALIDATION ==========")

    expect_valid(
        "Valid gap item",
        SkillGapItem,
        gap,
    )

    for field, value in [
        ("category", "invalid_category"),
        ("component", "invalid_component"),
        ("skill_type", "invalid_type"),
        ("requirement_level", "invalid_level"),
        ("evidence_status", "invalid_status"),
        ("priority", "urgent"),
        ("gap_id", ""),
        ("requirement", ""),
        ("explanation", ""),
        ("role_importance", ""),
    ]:

        expect_invalid(
            f"Invalid {field} rejected",
            SkillGapItem,
            changed(gap, **{field: value}),
        )

    print("\n========== SUMMARY VALIDATION ==========")

    expect_valid(
        "Valid summary",
        SkillGapSummary,
        summary,
    )

    expect_invalid(
        "Negative total gaps rejected",
        SkillGapSummary,
        changed(summary, total_gaps=-1),
    )

    expect_invalid(
        "Priority count mismatch rejected",
        SkillGapSummary,
        changed(summary, high_priority_count=2),
        "Priority counts must equal total gaps",
    )

    expect_invalid(
        "Matched required count exceeds total",
        SkillGapSummary,
        changed(
            summary,
            matched_required_skill_requirements=3,
        ),
        "Matched required requirements",
    )

    expect_invalid(
        "Matched preferred count exceeds total",
        SkillGapSummary,
        changed(
            summary,
            matched_preferred_skill_requirements=1,
        ),
        "Matched preferred requirements",
    )

    expect_invalid(
        "Incorrect required ratio rejected",
        SkillGapSummary,
        changed(
            summary,
            required_skill_match_ratio=1.0,
        ),
        "Inconsistent required skill match ratio",
    )

    expect_invalid(
        "Missing required ratio rejected",
        SkillGapSummary,
        changed(
            summary,
            required_skill_match_ratio=None,
        ),
        "Inconsistent required skill match ratio",
    )

    expect_invalid(
        "Ratio without requirements rejected",
        SkillGapSummary,
        changed(
            summary,
            preferred_skill_match_ratio=0.0,
        ),
        "must be None when no requirements exist",
    )

    expect_invalid(
        "Ratio above one rejected",
        SkillGapSummary,
        changed(
            summary,
            required_skill_match_ratio=1.5,
        ),
    )

    expect_invalid(
        "Incorrect preferred ratio rejected",
        SkillGapSummary,
        changed(
            summary,
            preferred_skill_requirements=2,
            matched_preferred_skill_requirements=1,
            preferred_skill_match_ratio=0.9,
        ),
        "Inconsistent preferred skill match ratio",
    )

    expect_invalid(
        "Negative category count rejected",
        SkillGapSummary,
        changed(
            summary,
            gap_counts_by_category={
                "critical_skill_gap": -1,
                "preferred_skill_gap": 2,
            },
        ),
        "Negative category counts",
    )

    expect_invalid(
        "Incorrect category total rejected",
        SkillGapSummary,
        changed(
            summary,
            gap_counts_by_category={
                "critical_skill_gap": 2,
            },
        ),
        "Gap counts by category",
    )

    expect_invalid(
        "Negative evidence count rejected",
        SkillGapSummary,
        changed(
            summary,
            gap_counts_by_evidence_status={
                "missing_evidence": -1,
                "unverified": 2,
            },
        ),
        "Negative evidence status counts",
    )

    expect_invalid(
        "Incorrect evidence total rejected",
        SkillGapSummary,
        changed(
            summary,
            gap_counts_by_evidence_status={},
        ),
        "Gap counts by evidence status",
    )

    expect_invalid(
        "Mandatory mismatch without review rejected",
        SkillGapSummary,
        changed(
            summary,
            mandatory_eligibility_mismatch=True,
        ),
        "requires eligibility review",
    )

    expect_valid(
        "Mandatory mismatch with review accepted",
        SkillGapSummary,
        changed(
            summary,
            mandatory_eligibility_mismatch=True,
            eligibility_review_required=True,
        ),
    )

    expect_valid(
        "Full precision fractional ratio accepted",
        SkillGapSummary,
        changed(
            summary,
            required_skill_requirements=3,
            matched_required_skill_requirements=1,
            required_skill_match_ratio=1 / 3,
        ),
    )

    print("\n========== REPORT VALIDATION ==========")

    expect_valid(
        "Valid complete report",
        SkillGapResponse,
        report,
    )

    expect_invalid(
        "Actual gap count mismatch rejected",
        SkillGapResponse,
        changed(report, gaps=[]),
        "Actual gap count does not match summary",
    )

    expect_invalid(
        "Incorrect individual priority rejected",
        SkillGapResponse,
        changed(
            report,
            gaps=[
                changed(gap, priority="medium")
            ],
        ),
        "Inconsistent high priority count",
    )

    expect_invalid(
        "Incorrect individual category rejected",
        SkillGapResponse,
        changed(
            report,
            gaps=[
                changed(
                    gap,
                    category="preferred_skill_gap",
                )
            ],
        ),
        "Gap category counts do not match report",
    )

    expect_invalid(
        "Incorrect individual evidence status rejected",
        SkillGapResponse,
        changed(
            report,
            gaps=[
                changed(
                    gap,
                    evidence_status="unverified",
                )
            ],
        ),
        "Evidence status counts do not match report",
    )

    duplicate_summary = changed(
        summary,
        total_gaps=2,
        high_priority_count=2,
        gap_counts_by_category={
            "critical_skill_gap": 2,
        },
        gap_counts_by_evidence_status={
            "missing_evidence": 2,
        },
    )

    expect_invalid(
        "Duplicate gap IDs rejected",
        SkillGapResponse,
        changed(
            report,
            summary=duplicate_summary,
            gaps=[gap, deepcopy(gap)],
        ),
        "Duplicate gap IDs",
    )

    expect_invalid(
        "Invalid reference year rejected",
        SkillGapResponse,
        changed(report, reference_year=1800),
    )

    empty_summary = changed(
        summary,
        total_gaps=0,
        high_priority_count=0,
        required_skill_requirements=0,
        matched_required_skill_requirements=0,
        required_skill_match_ratio=None,
        gap_counts_by_category={},
        gap_counts_by_evidence_status={},
    )

    expect_valid(
        "Empty gap report accepted",
        SkillGapResponse,
        changed(
            report,
            summary=empty_summary,
            gaps=[],
        ),
    )

    print("\n========== SERIALIZATION VALIDATION ==========")

    validated = SkillGapResponse.model_validate(
        deepcopy(report)
    )

    restored = SkillGapResponse.model_validate_json(
        validated.model_dump_json()
    )

    check(
        "JSON round-trip preserves report",
        validated.model_dump()
        == restored.model_dump(),
    )

    check(
        "Nested recommendation preserved",
        restored.gaps[0].recommendations[0].title
        == recommendation["title"],
    )

    print("\n========== TEST SUMMARY ==========")

    passed = sum(
        passed for _, passed in results
    )

    total = len(results)

    failed = total - passed

    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    if failed:
        print("\nFailed test cases:")

        for name, success in results:

            if not success:
                print(f" - {name}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
