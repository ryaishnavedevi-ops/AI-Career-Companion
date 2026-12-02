from copy import deepcopy

from app.skill_gap_classifier import create_gap

from app.skill_gap_schema import GapRecommendation

from app.skill_gap_recommender import (
    create_recommendation,
    generate_gap_recommendations,
    attach_gap_recommendations,
)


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


PROFILE = {
    "skills": ["Python", "Git"],
    "education": [],
    "experience": [],
    "projects": [],
    "certifications": [],
    "skill_evidence": [],
}


JOB = {
    "job_id": "RECOMMENDER-TEST",
    "job_title": "Software Engineering Intern",
    "company": "Test Company",
    "domain": "Software Engineering",
}


def make_gap(
    component="required_skills",
    category="critical_skill_gap",
    requirement="Docker",
    skill_type="technical",
    evidence_status="missing_evidence",
    requirement_level="required",
    priority="high",
    **overrides,
):
    values = {
        "component": component,
        "category": category,
        "requirement": requirement,
        "skill_type": skill_type,
        "evidence_status": evidence_status,
        "requirement_level": requirement_level,
        "priority": priority,
        "explanation": "Test evidence assessment.",
        "role_importance": "Relevant to the selected role.",
    }

    values.update(overrides)

    return create_gap(**values)


def recommend(gap):
    return generate_gap_recommendations(
        gap,
        PROFILE,
        JOB,
    )


def types(recommendations):
    return [
        item.recommendation_type
        for item in recommendations
    ]


def test_skill_recommendations():

    print("\n========== SKILL RECOMMENDATIONS ==========")

    gap = make_gap()
    recs = recommend(gap)

    check(
        "Missing technical skill receives learning guidance",
        "learning" in types(recs),
    )

    check(
        "Missing technical skill receives resume guidance",
        "resume_evidence" in types(recs),
    )

    check(
        "Technical recommendation references required skill",
        "Docker" in recs[0].title,
    )

    check(
        "Recommendation references selected internship",
        JOB["job_title"] in recs[0].description,
    )

    partial = make_gap(
        category="partial_skill_evidence",
        requirement="Python",
        evidence_status="partial_evidence",
        priority="medium",
    )

    recs = recommend(partial)

    check(
        "Partial evidence receives practical guidance",
        "practice" in types(recs),
    )

    check(
        "Partial evidence does not restart basic learning",
        "learning" not in types(recs),
    )

    soft = make_gap(
        requirement="Communication",
        skill_type="soft",
    )

    recs = recommend(soft)

    check(
        "Soft skill receives practice guidance",
        "practice" in types(recs),
    )

    check(
        "Soft skill receives resume evidence guidance",
        "resume_evidence" in types(recs),
    )

    unknown = make_gap(
        evidence_status="unverified",
        priority="medium",
    )

    check(
        "Unverified skill receives verification guidance",
        types(recommend(unknown)) == ["verification"],
    )

    preferred = make_gap(
        component="preferred_skills",
        category="preferred_skill_gap",
        requirement="Kubernetes",
        requirement_level="preferred",
        priority="medium",
    )

    check(
        "Preferred skill receives improvement guidance",
        "learning" in types(recommend(preferred)),
    )


def test_specialized_recommendations():

    print("\n========== SPECIALIZED RECOMMENDATIONS ==========")

    cases = [
        (
            "Education",
            make_gap(
                component="education",
                category="education_gap",
                requirement="Bachelor degree",
                skill_type="not_applicable",
                evidence_status="unverified",
            ),
            "verification",
        ),
        (
            "Confirmed education mismatch",
            make_gap(
                component="education",
                category="education_gap",
                requirement="Doctoral degree",
                skill_type="not_applicable",
                evidence_status="confirmed_mismatch",
                priority="critical",
            ),
            "application_strategy",
        ),
        (
            "Experience",
            make_gap(
                component="experience",
                category="experience_gap",
                requirement="Relevant internship experience",
                skill_type="not_applicable",
            ),
            "experience",
        ),
        (
            "Certification",
            make_gap(
                component="certifications",
                category="certification_gap",
                requirement="CCNA",
                skill_type="certification",
            ),
            "certification",
        ),
        (
            "Unverified certification",
            make_gap(
                component="certifications",
                category="certification_gap",
                requirement="CCNA",
                skill_type="certification",
                evidence_status="unverified",
            ),
            "verification",
        ),
        (
            "Project",
            make_gap(
                component="projects",
                category="project_evidence_gap",
                requirement="API development",
                skill_type="not_applicable",
                requirement_level="responsibility",
                priority="medium",
            ),
            "project",
        ),
        (
            "Qualification",
            make_gap(
                component="qualifications",
                category="qualification_gap",
                requirement="Strong analytical abilities",
                skill_type="not_applicable",
                evidence_status="unverified",
            ),
            "verification",
        ),
        (
            "Eligibility",
            make_gap(
                component="additional_eligibility",
                category="eligibility_review",
                requirement="Work authorization",
                skill_type="not_applicable",
                evidence_status="unverified",
            ),
            "verification",
        ),
    ]

    for name, gap, expected_type in cases:

        recs = recommend(gap)

        check(
            f"{name}: correct recommendation type",
            expected_type in types(recs),
        )

        check(
            f"{name}: valid recommendation models",
            all(
                isinstance(item, GapRecommendation)
                for item in recs
            ),
        )

        check(
            f"{name}: actionable completion guidance",
            all(
                item.action_steps
                and item.completion_evidence
                and item.expected_outcome
                for item in recs
            ),
        )


def test_alternative_recommendations():

    print("\n========== ALTERNATIVE REQUIREMENTS ==========")

    skill_gap = make_gap(
        requirement="Docker OR Kubernetes",
        alternative_options=["Docker", "Kubernetes"],
    )

    recs = recommend(skill_gap)

    check(
        "Alternative skills receive pathway verification",
        types(recs) == ["verification"],
    )

    text = str(recs[0].model_dump())

    check(
        "Both skill alternatives are preserved",
        "Docker" in text and "Kubernetes" in text,
    )

    mixed_gap = make_gap(
        component="certifications",
        category="certification_gap",
        requirement="CCNA or networking knowledge",
        skill_type="mixed",
        evidence_status="unverified",
        priority="medium",
        alternative_options=["CCNA", "Networking"],
    )

    recs = recommend(mixed_gap)

    check(
        "Mixed alternatives do not force certification",
        "certification" not in types(recs),
    )

    check(
        "Mixed alternatives receive verification",
        types(recs) == ["verification"],
    )

    education_gap = make_gap(
        component="qualifications",
        category="qualification_gap",
        requirement="Bachelor degree or equivalent experience",
        skill_type="not_applicable",
        evidence_status="unverified",
        priority="medium",
        alternative_options=[
            "Bachelor degree",
            "Equivalent experience",
        ],
    )

    recs = recommend(education_gap)

    check(
        "Education-experience alternatives receive verification",
        types(recs) == ["verification"],
    )

    text = str(recs[0].model_dump())

    check(
        "Both qualification pathways are preserved",
        "Bachelor degree" in text
        and "Equivalent experience" in text,
    )


def test_attachment():

    print("\n========== RECOMMENDATION ATTACHMENT ==========")

    gaps = [
        make_gap(requirement="Docker"),
        make_gap(requirement="Kubernetes"),
    ]

    original_gaps = [
        gap.model_dump()
        for gap in gaps
    ]

    original_profile = deepcopy(PROFILE)
    original_job = deepcopy(JOB)

    enriched = attach_gap_recommendations(
        gaps,
        PROFILE,
        JOB,
    )

    check(
        "All gaps receive recommendations",
        all(gap.recommendations for gap in enriched),
    )

    check(
        "Gap count is preserved",
        len(enriched) == len(gaps),
    )

    check(
        "Gap identifiers and order are preserved",
        [gap.gap_id for gap in enriched]
        == [gap.gap_id for gap in gaps],
    )

    check(
        "Original gap objects remain unchanged",
        [gap.model_dump() for gap in gaps]
        == original_gaps,
    )

    check(
        "Student profile remains unchanged",
        PROFILE == original_profile,
    )

    check(
        "Job posting remains unchanged",
        JOB == original_job,
    )

    check(
        "Output gap objects are independent",
        all(
            new is not old
            for new, old in zip(enriched, gaps)
        ),
    )

    repeated = attach_gap_recommendations(
        gaps,
        PROFILE,
        JOB,
    )

    check(
        "Recommendation generation is deterministic",
        [gap.model_dump() for gap in enriched]
        == [gap.model_dump() for gap in repeated],
    )

    check(
        "Empty gap list handled correctly",
        attach_gap_recommendations(
            [], PROFILE, JOB
        ) == [],
    )


def test_validation():

    print("\n========== INPUT VALIDATION ==========")

    gap = make_gap()

    check_raises(
        "Reject invalid gap list",
        lambda: attach_gap_recommendations(
            None, PROFILE, JOB
        ),
    )

    check_raises(
        "Reject invalid gap item",
        lambda: attach_gap_recommendations(
            [{}], PROFILE, JOB
        ),
    )

    check_raises(
        "Reject invalid profile",
        lambda: attach_gap_recommendations(
            [gap], None, JOB
        ),
    )

    check_raises(
        "Reject invalid job",
        lambda: attach_gap_recommendations(
            [gap], PROFILE, None
        ),
    )

    check_raises(
        "Reject duplicate gap identifiers",
        lambda: attach_gap_recommendations(
            [gap, gap], PROFILE, JOB
        ),
    )

    values = {
        "recommendation_type": "learning",
        "title": "Learn Docker",
        "description": "Develop relevant knowledge.",
        "action_steps": ["Complete a practical exercise"],
        "expected_outcome": "Demonstrate knowledge.",
        "completion_evidence": ["Exercise results"],
    }

    check_raises(
        "Reject empty recommendation title",
        lambda: create_recommendation(
            **{**values, "title": ""}
        ),
    )

    check_raises(
        "Reject empty action steps",
        lambda: create_recommendation(
            **{**values, "action_steps": []}
        ),
    )

    check_raises(
        "Reject empty completion evidence",
        lambda: create_recommendation(
            **{**values, "completion_evidence": []}
        ),
    )

    check_raises(
        "Reject invalid recommendation type",
        lambda: create_recommendation(
            **{**values, "recommendation_type": "invalid"}
        ),
    )

    rec = create_recommendation(
        **{
            **values,
            "action_steps": [
                "Complete exercise",
                "Complete exercise",
            ],
        }
    )

    check(
        "Duplicate action steps are removed",
        rec.action_steps == ["Complete exercise"],
    )


def main():

    results.clear()

    test_skill_recommendations()
    test_specialized_recommendations()
    test_alternative_recommendations()
    test_attachment()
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