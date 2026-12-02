from copy import deepcopy

from app.job_project_matcher import (
    match_job_projects,
)

from app.skill_gap_classifier import (
    classify_project_gaps,
)

from app.skill_gap_schema import SkillGapItem


results = []


def check(name, condition):

    success = bool(condition)
    results.append((name, success))

    print(
        f"[{'PASS' if success else 'FAIL'}] {name}"
    )


def expect_invalid(name, *args):

    try:
        classify_project_gaps(*args)

    except ValueError:
        check(name, True)

    else:
        check(name, False)


def make_project(
    title,
    description,
    technologies=None,
    category="Academic Project",
):

    return {
        "title": title,
        "category": category,
        "technologies": technologies or [],
        "description": description,
        "link": "",
    }


def make_profile(*projects):

    return {
        "skills": ["Python"],
        "experience": [],
        "projects": list(projects),
    }


def make_job(responsibilities):

    return {
        "job_id": "TEST-PROJ01",
        "job_title": "Software Engineering Intern",
        "domain": "Software Development",
        "required_skills": ["Python"],
        "preferred_skills": [],
        "responsibilities": responsibilities,
    }


def main():

    results.clear()

    application = make_project(
        "Application Project",
        ["Developed a Python application."],
        ["Python"],
    )

    testing = make_project(
        "Testing Project",
        ["Performed software testing."],
        ["Python"],
    )

    integration = make_project(
        "Integration Project",
        ["Integrated REST APIs."],
        ["Python"],
    )

    empty = make_profile()

    complete = make_profile(
        make_project(
            "Python Application",
            [
                "Developed a Python application.",
                "Performed software testing.",
                "Integrated REST APIs.",
            ],
            ["Python"],
        )
    )

    partial = make_profile(application)

    unrelated = make_profile(
        make_project(
            "Sales Dashboard",
            ["Created data visualizations."],
            ["Power BI"],
        )
    )

    technology_only = make_profile(
        make_project(
            "Python Project",
            [],
            ["Python", "REST APIs"],
        )
    )

    multiple = make_profile(
        application,
        testing,
        integration,
    )

    title_only = make_profile(
        make_project(
            "Software Testing",
            [],
            ["Python"],
        )
    )

    security = make_profile(
        make_project(
            "Network Security Lab",
            [
                "Performed security monitoring.",
                "Conducted vulnerability assessment.",
                "Practiced incident response.",
            ],
            ["Linux", "Wireshark"],
            "Cybersecurity",
        )
    )

    design = make_profile(
        make_project(
            "Mobile Design Project",
            [
                "Conducted user research.",
                "Developed interactive prototypes.",
                "Designed user interfaces.",
            ],
            ["Figma"],
            "UI/UX Design",
        )
    )

    string_description = make_profile(
        make_project(
            "Testing Project",
            "Performed software testing.",
            ["Python"],
        )
    )

    responsibilities = [
        "Develop Python applications.",
        "Perform software testing.",
        "Integrate REST APIs.",
    ]

    all_activities = [
        "Application Development",
        "Software Testing",
        "API Integration",
    ]

    print("\n========== PROJECT CLASSIFICATION ==========")

    cases = [
        (
            "Unspecified responsibilities",
            [],
            empty,
            [],
            None,
        ),
        (
            "Unrecognized responsibilities",
            ["Attend weekly team meetings."],
            empty,
            [],
            None,
        ),
        (
            "All activities demonstrated",
            responsibilities,
            complete,
            [],
            None,
        ),
        (
            "Partially demonstrated activities",
            responsibilities,
            partial,
            ["API Integration", "Software Testing"],
            "unverified",
        ),
        (
            "No recorded projects",
            responsibilities,
            empty,
            all_activities,
            "missing_evidence",
        ),
        (
            "Unrelated project records",
            responsibilities,
            unrelated,
            all_activities,
            "unverified",
        ),
        (
            "Technologies without activity evidence",
            ["Integrate REST APIs."],
            technology_only,
            ["API Integration"],
            "unverified",
        ),
        (
            "Multiple complementary projects",
            responsibilities,
            multiple,
            [],
            None,
        ),
        (
            "Repeated responsibilities",
            ["Perform software testing."] * 3,
            empty,
            ["Software Testing"],
            "missing_evidence",
        ),
        (
            "Project title alone is insufficient",
            ["Perform software testing."],
            title_only,
            ["Software Testing"],
            "unverified",
        ),
        (
            "Cybersecurity activities demonstrated",
            [
                "Perform security monitoring.",
                "Conduct vulnerability assessment.",
                "Assist with incident response.",
            ],
            security,
            [],
            None,
        ),
        (
            "UI UX activities demonstrated",
            [
                "Conduct user research.",
                "Develop prototypes.",
                "Design user interfaces.",
            ],
            design,
            [],
            None,
        ),
        (
            "Backend development evidence missing",
            ["Assist with backend development."],
            partial,
            ["Backend Development"],
            "unverified",
        ),
        (
            "String-based responsibilities",
            "Perform software testing.",
            empty,
            ["Software Testing"],
            "missing_evidence",
        ),
        (
            "String-based project description",
            ["Perform software testing."],
            string_description,
            [],
            None,
        ),
    ]

    for (
        name,
        statements,
        profile,
        expected_activities,
        expected_status,
    ) in cases:

        job = make_job(statements)

        original_profile = deepcopy(profile)
        original_job = deepcopy(job)

        comparison = match_job_projects(
            profile,
            job,
        )

        original_comparison = deepcopy(comparison)

        gaps = classify_project_gaps(
            comparison,
            profile,
            job,
        )

        check(
            name,
            isinstance(gaps, list)
            and sorted(
                gap.requirement for gap in gaps
            ) == sorted(expected_activities)
            and all(
                isinstance(gap, SkillGapItem)
                and gap.category == "project_evidence_gap"
                and gap.component == "projects"
                and gap.requirement_level == "responsibility"
                and gap.evidence_status == expected_status
                and gap.priority == "medium"
                and gap.skill_type == "not_applicable"
                and job["job_title"] in gap.role_importance
                for gap in gaps
            ),
        )

        check(
            f"{name}: inputs unchanged",
            profile == original_profile
            and job == original_job
            and comparison == original_comparison,
        )


    print("\n========== EVIDENCE AND SCHEMA INTEGRITY ==========")

    job = make_job(responsibilities)

    comparison = match_job_projects(
        empty,
        job,
    )

    original_comparison = deepcopy(comparison)
    original_job = deepcopy(job)

    gaps = classify_project_gaps(
        comparison,
        empty,
        job,
    )

    repeat = classify_project_gaps(
        comparison,
        empty,
        job,
    )

    check(
        "Unknown M2 status preserved",
        comparison["status"] == "unknown",
    )

    check(
        "Empty unmatched activities handled correctly",
        comparison["unmatched_activities"] == []
        and len(gaps) == 3,
    )

    check(
        "All recognized activities receive gaps",
        {gap.requirement for gap in gaps}
        == set(comparison["required_activities"]),
    )

    check(
        "Original responsibility evidence retained",
        all(
            gap.job_evidence
            and all(
                statement in responsibilities
                for statement in gap.job_evidence
            )
            for gap in gaps
        ),
    )

    check(
        "Student evidence is not fabricated",
        all(
            gap.student_evidence == []
            for gap in gaps
        ),
    )

    check(
        "Missing project constraint retained",
        all(
            "student_project_records_missing"
            in gap.unresolved_constraints
            for gap in gaps
        ),
    )

    check(
        "No confirmed mismatch generated",
        all(
            gap.evidence_status != "confirmed_mismatch"
            for gap in gaps
        ),
    )

    check(
        "No high or critical priority generated",
        all(
            gap.priority == "medium"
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

    check(
        "Gap identifiers are unique",
        len({gap.gap_id for gap in gaps})
        == len(gaps),
    )

    check(
        "Deterministic classification",
        gaps == repeat,
    )

    check(
        "Schema serialization successful",
        all(
            SkillGapItem.model_validate(
                gap.model_dump()
            ) == gap
            for gap in gaps
        ),
    )

    check(
        "Deterministic requirement ordering",
        [gap.requirement for gap in gaps]
        == sorted(
            [gap.requirement for gap in gaps],
            key=str.casefold,
        ),
    )

    gaps[0].job_evidence.append(
        "Modified test evidence."
    )

    check(
        "Returned evidence independently copied",
        gaps != repeat
        and comparison == original_comparison
        and job == original_job,
    )


    print("\n========== CONSERVATIVE CLASSIFICATION ==========")

    evaluated = match_job_projects(
        partial,
        job,
    )

    partial_gaps = classify_project_gaps(
        evaluated,
        partial,
        job,
    )

    check(
        "Matched activity does not create a gap",
        "Application Development"
        not in [
            gap.requirement
            for gap in partial_gaps
        ],
    )

    check(
        "Existing projects do not imply missing ability",
        len(partial_gaps) == 2
        and all(
            gap.evidence_status == "unverified"
            for gap in partial_gaps
        ),
    )

    check(
        "Unverified activity constraint retained",
        all(
            "project_activity_evidence_unverified"
            in gap.unresolved_constraints
            for gap in partial_gaps
        ),
    )

    check(
        "Unrelated evidence is not misrepresented",
        all(
            gap.student_evidence == []
            for gap in partial_gaps
        ),
    )

    check(
        "Original M2 project match ratio unchanged",
        comparison["match_ratio"]
        == original_comparison["match_ratio"],
    )

    check(
        "Project gaps represent responsibilities",
        all(
            gap.requirement_level == "responsibility"
            for gap in partial_gaps
        ),
    )


    print("\n========== INPUT VALIDATION ==========")

    expect_invalid(
        "Invalid comparison rejected",
        None,
        empty,
        job,
    )

    expect_invalid(
        "Invalid profile rejected",
        comparison,
        None,
        job,
    )

    expect_invalid(
        "Invalid job rejected",
        comparison,
        empty,
        None,
    )

    for status in [
        None,
        "",
        "matched",
        "mismatch",
    ]:

        expect_invalid(
            f"Unsupported status: {status!r}",
            {**comparison, "status": status},
            empty,
            job,
        )

    for projects in [
        None,
        {},
        "Python project",
        [None],
    ]:

        expect_invalid(
            f"Invalid project collection: {projects!r}",
            comparison,
            {**empty, "projects": projects},
            job,
        )

    for statements in [
        None,
        {},
        123,
        [None],
    ]:

        expect_invalid(
            f"Invalid responsibilities: {statements!r}",
            comparison,
            empty,
            {**job, "responsibilities": statements},
        )

    for field in [
        "required_activities",
        "matched_activities",
        "unmatched_activities",
    ]:

        expect_invalid(
            f"Invalid activity collection: {field}",
            {**comparison, field: None},
            empty,
            job,
        )

        expect_invalid(
            f"Invalid activity value: {field}",
            {**comparison, field: [""]},
            empty,
            job,
        )

        expect_invalid(
            f"Duplicate activities: {field}",
            {
                **comparison,
                field: [
                    "Software Testing",
                    "Software Testing",
                ],
            },
            empty,
            job,
        )

    for field in [
        "project_matches",
        "matched_evidence",
    ]:

        expect_invalid(
            f"Invalid record collection: {field}",
            {**comparison, field: {}},
            empty,
            job,
        )

        expect_invalid(
            f"Invalid evidence record: {field}",
            {**comparison, field: [None]},
            empty,
            job,
        )


    print("\n========== COMPARISON CONSISTENCY ==========")

    invalid_cases = [
        (
            "Matched activity outside requirements",
            {
                **evaluated,
                "matched_activities": ["Unknown Activity"],
            },
        ),
        (
            "Unmatched activity outside requirements",
            {
                **evaluated,
                "unmatched_activities": ["Unknown Activity"],
            },
        ),
        (
            "Overlapping matched and unmatched activities",
            {
                **evaluated,
                "unmatched_activities":
                    evaluated["matched_activities"],
            },
        ),
        (
            "Incorrect total activity count",
            {**evaluated, "total_activities": 99},
        ),
        (
            "Boolean activity count rejected",
            {**evaluated, "matched_count": True},
        ),
        (
            "Incorrect matched count",
            {**evaluated, "matched_count": 99},
        ),
        (
            "Incorrect unmatched count",
            {**evaluated, "unmatched_count": 99},
        ),
        (
            "Incomplete activity partition",
            {
                **evaluated,
                "unmatched_activities": [],
                "unmatched_count": 0,
            },
        ),
    ]

    for name, invalid in invalid_cases:

        expect_invalid(
            name,
            invalid,
            partial,
            job,
        )

    for ratio in [
        None,
        True,
        "0.5",
        -0.1,
        1.1,
        0.5,
        float("inf"),
        float("nan"),
    ]:

        expect_invalid(
            f"Invalid evaluated ratio: {ratio!r}",
            {**evaluated, "match_ratio": ratio},
            partial,
            job,
        )

    expect_invalid(
        "Evaluated comparison without projects",
        evaluated,
        empty,
        job,
    )

    expect_invalid(
        "Unknown comparison with existing projects",
        comparison,
        partial,
        job,
    )

    for field, value in [
        ("match_ratio", 0.0),
        ("unmatched_count", 0),
        ("project_matches", [{}]),
        ("matched_evidence", [{}]),
    ]:

        expect_invalid(
            f"Unevaluated comparison contains {field}",
            {**comparison, field: value},
            empty,
            job,
        )

    expect_invalid(
        "Unspecified comparison with responsibilities",
        {**comparison, "status": "not_specified"},
        empty,
        job,
    )


    print("\n========== ADDITIONAL EDGE CASES ==========")

    absent_job = make_job([])
    absent_job.pop("responsibilities")

    absent_result = match_job_projects(
        empty,
        absent_job,
    )

    check(
        "Absent responsibilities treated as unspecified",
        absent_result["status"] == "not_specified"
        and classify_project_gaps(
            absent_result,
            empty,
            absent_job,
        ) == [],
    )

    absent_profile = deepcopy(empty)
    absent_profile.pop("projects")

    check(
        "Absent projects treated as empty portfolio",
        classify_project_gaps(
            comparison,
            absent_profile,
            job,
        ) == repeat,
    )

    check(
        "Standard title field supported",
        all(
            "Research Intern" in gap.role_importance
            for gap in classify_project_gaps(
                comparison,
                empty,
                {
                    **job,
                    "title": "Research Intern",
                },
            )
        ),
    )

    check(
        "Missing title receives safe fallback",
        all(
            "the selected role" in gap.role_importance
            for gap in classify_project_gaps(
                comparison,
                empty,
                {
                    **job,
                    "job_title": "",
                },
            )
        ),
    )

    duplicate_job = make_job(
        responsibilities * 2
    )

    duplicate_result = match_job_projects(
        empty,
        duplicate_job,
    )

    check(
        "Duplicate responsibility evidence removed",
        classify_project_gaps(
            duplicate_result,
            empty,
            duplicate_job,
        ) == repeat,
    )

    reversed_job = make_job(
        list(reversed(responsibilities))
    )

    reversed_result = match_job_projects(
        empty,
        reversed_job,
    )

    check(
        "Gap identifiers stable across responsibility order",
        [
            gap.gap_id
            for gap in classify_project_gaps(
                reversed_result,
                empty,
                reversed_job,
            )
        ] == [
            gap.gap_id
            for gap in repeat
        ],
    )

    mixed_job = make_job(
        [
            "Perform software testing.",
            "Attend weekly team meetings.",
        ]
    )

    mixed_result = match_job_projects(
        empty,
        mixed_job,
    )

    mixed_gaps = classify_project_gaps(
        mixed_result,
        empty,
        mixed_job,
    )

    check(
        "Unrecognized activity does not become a gap",
        len(mixed_gaps) == 1
        and mixed_gaps[0].requirement
        == "Software Testing",
    )

    check(
        "Missing evidence explanation avoids rejection",
        all(
            "does not establish" in gap.explanation
            for gap in repeat
        ),
    )

    check(
        "Unverified explanation acknowledges matcher limits",
        all(
            "not documented or recognized"
            in gap.explanation
            for gap in partial_gaps
        ),
    )

    check(
        "Same activity has stable identity across evidence states",
        {
            gap.requirement: gap.gap_id
            for gap in partial_gaps
        } == {
            gap.requirement: gap.gap_id
            for gap in repeat
            if gap.requirement in {
                "API Integration",
                "Software Testing",
            }
        },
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

        print("\nFailed checks:")

        for name, success in results:

            if not success:
                print(f" - {name}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
