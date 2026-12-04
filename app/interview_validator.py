
from collections import Counter

from app.interview_schema import (
    InterviewSummary,
    InterviewValidation,
)

from app.interview_question_generator import (
    QUESTION_CATEGORIES,
)


def build_interview_summary(questions, revision_topics):
    """Build summary statistics from generated content."""

    categories = Counter(
        question.category for question in questions
    )

    priorities = Counter(
        topic.priority for topic in revision_topics
    )

    focus = list(dict.fromkeys(
        topic.topic
        for topic in revision_topics
        if topic.priority == "high"
    ))[:5]

    return InterviewSummary(
        total_questions=len(questions),
        technical_questions=categories["technical"],
        resume_based_questions=categories["resume_based"],
        project_based_questions=categories["project_based"],
        role_specific_questions=categories["role_specific"],
        hr_general_questions=categories["hr_general"],
        total_revision_topics=len(revision_topics),
        high_priority_topics=priorities["high"],
        medium_priority_topics=priorities["medium"],
        low_priority_topics=priorities["low"],
        preparation_focus=focus,
    )


def validate_interview_preparation(
    questions,
    revision_topics,
    evidence,
    summary,
    expected_question_count,
    expected_difficulty,
):
    """Validate structural consistency and evidence references."""

    issues = []
    warnings = []

    evidence_ids = [
        item.evidence_id for item in evidence
    ]

    evidence_lookup = set(evidence_ids)

    question_ids = [
        item.question_id for item in questions
    ]

    question_lookup = set(question_ids)

    topic_ids = [
        item.topic_id for item in revision_topics
    ]

    # -----------------------------------------------------
    # Counts and unique identifiers
    # -----------------------------------------------------

    if len(questions) != expected_question_count:
        issues.append(
            "Generated question count does not match the request."
        )

    if len(evidence_ids) != len(evidence_lookup):
        issues.append("Duplicate evidence identifiers.")

    if len(question_ids) != len(question_lookup):
        issues.append("Duplicate question identifiers.")

    if len(topic_ids) != len(set(topic_ids)):
        issues.append("Duplicate revision topic identifiers.")

    normalized_questions = [
        " ".join(item.question.casefold().split())
        for item in questions
    ]

    if len(normalized_questions) != len(
        set(normalized_questions)
    ):
        issues.append("Duplicate question text.")

    # -----------------------------------------------------
    # Category coverage
    # -----------------------------------------------------

    categories = {
        question.category for question in questions
    }

    missing_categories = (
        set(QUESTION_CATEGORIES) - categories
    )

    if missing_categories:
        issues.append(
            "Missing question categories: "
            + ", ".join(sorted(missing_categories))
        )

    # -----------------------------------------------------
    # Individual question validation
    # -----------------------------------------------------

    for question in questions:

        if question.difficulty != expected_difficulty:
            issues.append(
                f"{question.question_id}: "
                "Incorrect difficulty."
            )

        unknown_evidence = (
            set(question.evidence_ids) - evidence_lookup
        )

        if unknown_evidence:
            issues.append(
                f"{question.question_id}: "
                "Unknown evidence references."
            )

        guidance = question.guidance

        if not guidance.answer_approach.strip():
            issues.append(
                f"{question.question_id}: "
                "Missing answer approach."
            )

        for field in (
            "key_points",
            "preparation_steps",
            "common_mistakes",
        ):
            values = getattr(guidance, field)

            if not values or any(
                not value.strip() for value in values
            ):
                issues.append(
                    f"{question.question_id}: "
                    f"Invalid guidance field: {field}."
                )

        if (
            question.category == "project_based"
            and not question.evidence_ids
            and not question.question.casefold().startswith(
                "hypothetically"
            )
        ):
            issues.append(
                f"{question.question_id}: "
                "Unsupported project question."
            )

    # -----------------------------------------------------
    # Revision topic validation
    # -----------------------------------------------------

    if not revision_topics:
        issues.append("No revision topics generated.")

    for topic in revision_topics:

        if set(topic.evidence_ids) - evidence_lookup:
            issues.append(
                f"{topic.topic_id}: "
                "Unknown evidence references."
            )

        if set(topic.related_question_ids) - question_lookup:
            issues.append(
                f"{topic.topic_id}: "
                "Unknown related question references."
            )

        for field in (
            "concepts_to_review",
            "practice_tasks",
        ):
            values = getattr(topic, field)

            if not values or any(
                not value.strip() for value in values
            ):
                issues.append(
                    f"{topic.topic_id}: "
                    f"Invalid revision field: {field}."
                )

        if not topic.expected_outcome.strip():
            issues.append(
                f"{topic.topic_id}: "
                "Missing expected outcome."
            )

    # -----------------------------------------------------
    # Summary consistency
    # -----------------------------------------------------

    expected_summary = build_interview_summary(
        questions,
        revision_topics,
    )

    if summary != expected_summary:
        issues.append(
            "Summary statistics do not match generated content."
        )

    # -----------------------------------------------------
    # Non-blocking limitations
    # -----------------------------------------------------

    unlinked_topics = [
        topic.topic
        for topic in revision_topics
        if not topic.related_question_ids
    ]

    if unlinked_topics:
        warnings.append(
            f"{len(unlinked_topics)} revision topic(s) "
            "are not linked to a generated question."
        )

    warnings.append(
        "Validation checks structural consistency and "
        "evidence references, not independently verified "
        "student proficiency or interview accuracy."
    )

    return InterviewValidation(
        passed=not issues,
        checked_questions=len(questions),
        checked_revision_topics=len(revision_topics),
        issues=issues,
        warnings=warnings,
    )
