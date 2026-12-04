
import hashlib

from app.interview_schema import RevisionTopic

from app.interview_question_bank import (
    get_revision_concepts,
    is_soft_skill,
    normalize_topic,
)


PRIORITY_ORDER = {
    "high": 0,
    "medium": 1,
    "low": 2,
}


# ---------------------------------------------------------
# Revision topic construction
# ---------------------------------------------------------

def build_revision_id(category, topic):
    """Generate a stable revision topic identifier."""

    payload = (
        f"{category}|{normalize_topic(topic)}"
    )

    digest = hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()[:20]

    return f"revision_topic_{digest}"


def unique_values(values):
    """Remove duplicate values while preserving order."""

    return list(
        dict.fromkeys(
            value for value in values if value
        )
    )


def create_revision_topic(
    topic,
    category,
    priority,
    reason,
    concepts,
    practice_tasks,
    expected_outcome,
    evidence_ids=None,
    related_question_ids=None,
):
    """Create a validated revision topic."""

    return RevisionTopic(
        topic_id=build_revision_id(
            category,
            topic,
        ),
        topic=topic,
        category=category,
        priority=priority,
        reason=reason,
        concepts_to_review=unique_values(concepts),
        practice_tasks=unique_values(practice_tasks),
        expected_outcome=expected_outcome,
        evidence_ids=unique_values(
            evidence_ids or []
        ),
        related_question_ids=unique_values(
            related_question_ids or []
        ),
    )


# ---------------------------------------------------------
# Skill revision
# ---------------------------------------------------------

def build_skill_reason(topic):
    """Explain why a preparation topic matters."""

    name = topic["topic"]
    status = topic.get("evidence_status")

    if status == "missing_evidence":
        return (
            f"{name} is relevant to the selected role, "
            "but sufficient supporting resume evidence "
            "was not identified."
        )

    if status == "partial_evidence":
        return (
            f"The profile contains partial evidence "
            f"related to {name}. Additional preparation "
            "can help demonstrate understanding."
        )

    if status == "confirmed_mismatch":
        return (
            f"A mismatch was identified for {name}. "
            "Review the requirement and determine "
            "what preparation or qualification is needed."
        )

    if status == "unverified":
        return (
            f"Evidence related to {name} requires "
            "clarification before proficiency "
            "or alignment can be established."
        )

    return (
        f"{name} is relevant to the selected internship "
        "and should be reviewed before the interview."
    )


def get_related_skill_questions(
    topic,
    questions,
):
    """Find questions associated with a preparation skill."""

    key = normalize_topic(topic)

    return [
        question
        for question in questions
        if question.category in {
            "technical",
            "resume_based",
            "hr_general",
        }
        and any(
            normalize_topic(item) == key
            for item in question.related_topics
        )
    ]


def build_skill_revision_topics(
    context,
    questions,
):
    """Create revision topics from role-relevant skills."""

    revision_topics = []

    student_skills = {
        normalize_topic(item["skill"])
        for item in context["student_skills"]
    }

    for preparation in context["preparation_topics"]:
        name = preparation["topic"]

        alternatives = preparation.get(
            "alternative_options", []
        )

        reason = build_skill_reason(preparation)
        if preparation.get("selected_alternatives"):
            reason += " Preparation focuses on one option from: " + ", ".join(preparation["selected_alternatives"]) + "."

        if len(alternatives) > 1:
            selected = next(
                (
                    option
                    for option in alternatives
                    if normalize_topic(option)
                    in student_skills
                ),
                alternatives[0],
            )

            name = selected

            reason += (
                f" The selected preparation option is "
                f"{selected}, within the alternatives: "
                f"{', '.join(alternatives)}."
            )

        soft_skill = is_soft_skill(name)

        related = get_related_skill_questions(
            name,
            questions,
        )

        concepts = get_revision_concepts(name)

        if soft_skill:
            practice = [
                f"Prepare a genuine example of {name}.",
                "Organize the example using STAR.",
                "Practice a hypothetical response if needed.",
            ]

            outcome = (
                f"Explain and demonstrate {name} "
                "using an accurate, relevant example."
            )

        else:
            practice = [
                f"Review the fundamentals of {name}.",
                f"Complete a small practical exercise using {name}.",
                "Explain the solution and its limitations.",
            ]

            outcome = (
                f"Demonstrate understanding of {name} "
                "through explanations and practical exercises."
            )

        for question in related:
            concepts.extend(
                question.guidance.key_points
            )

            practice.extend(
                question.guidance.preparation_steps
            )

        revision_topics.append(
            create_revision_topic(
                topic=name,
                category=(
                    "soft_skill"
                    if soft_skill
                    else "technical_skill"
                ),
                priority=preparation["priority"],
                reason=reason,
                concepts=concepts,
                practice_tasks=practice,
                expected_outcome=outcome,
                evidence_ids=(
                    preparation["evidence_ids"]
                    + [
                        evidence_id
                        for question in related
                        for evidence_id in question.evidence_ids
                    ]
                ),
                related_question_ids=[
                    question.question_id
                    for question in related
                ],
            )
        )

    return revision_topics


# ---------------------------------------------------------
# Project revision
# ---------------------------------------------------------

def build_project_revision_topics(
    context,
    questions,
):
    """Create revision topics from documented projects."""

    result = []

    for project in context["projects"]:
        title = project["title"]

        related = [
            question
            for question in questions
            if question.category == "project_based"
            and title in question.related_topics
        ]

        result.append(
            create_revision_topic(
                topic=title,
                category="project",
                priority="high",
                reason=(
                    "This project appears in the student "
                    "profile and may provide relevant "
                    "evidence during an interview."
                ),
                concepts=[
                    "Project objective",
                    "Architecture and implementation",
                    "Individual contribution",
                    "Testing and evaluation, if performed",
                    "Challenges and improvements",
                ] + project["technologies"],
                practice_tasks=[
                    f"Prepare a concise explanation of {title}.",
                    "Review the technologies actually used.",
                    "Draw a simple architecture diagram.",
                    "Identify your individual contribution.",
                    "Review actual results and possible improvements.",
                ],
                expected_outcome=(
                    "Explain the project accurately, "
                    "including technical decisions "
                    "and individual contributions."
                ),
                evidence_ids=project["evidence_ids"],
                related_question_ids=[
                    question.question_id
                    for question in related
                ],
            )
        )

    raw_projects = context.get(
        "unstructured_projects", []
    )

    if raw_projects:
        raw_ids = {
            record["evidence_id"]
            for record in raw_projects
        }

        related = [
            question
            for question in questions
            if question.category == "project_based"
            and raw_ids.intersection(
                question.evidence_ids
            )
        ]

        result.append(
            create_revision_topic(
                topic="Documented project statements",
                category="project",
                priority="medium",
                reason=(
                    "Original project statements are "
                    "available, but structured project "
                    "extraction was unavailable."
                ),
                concepts=[
                    "Original project statements",
                    "Actual project context",
                    "Individual contribution",
                    "Technologies and learning outcomes",
                ],
                practice_tasks=[
                    "Review the original project section.",
                    "Identify the context of each statement.",
                    "Prepare accurate project explanations.",
                    "Clarify missing details without inventing them.",
                ],
                expected_outcome=(
                    "Explain the original project evidence "
                    "without relying on speculative details."
                ),
                evidence_ids=list(
                    record["evidence_id"]
                    for record in raw_projects
                ),
                related_question_ids=[
                    question.question_id
                    for question in related
                ],
            )
        )

    return result


# ---------------------------------------------------------
# Experience revision
# ---------------------------------------------------------

def build_experience_revision_topics(
    context,
    questions,
):
    """Prepare revision topics for documented experience."""

    result = []

    for experience in context["experience"]:
        label = " at ".join(
            value
            for value in (
                experience["role"],
                experience["company"],
            )
            if value
        )

        if not label:
            continue

        evidence_ids = experience["evidence_ids"]

        related = [
            question
            for question in questions
            if question.category == "resume_based"
            and set(evidence_ids).intersection(
                question.evidence_ids
            )
        ]

        result.append(
            create_revision_topic(
                topic=label,
                category="experience",
                priority="high",
                reason=(
                    "This experience is documented "
                    "in the student profile and should "
                    "be explained accurately."
                ),
                concepts=[
                    "Role and responsibilities",
                    "Individual contributions",
                    "Relevant technical knowledge",
                    "Learning outcomes",
                    "Connection to the selected internship",
                ],
                practice_tasks=[
                    "Review the original experience statements.",
                    "Prepare a concise responsibility summary.",
                    "Identify genuine examples of your work.",
                    "Explain lessons learned and role relevance.",
                ],
                expected_outcome=(
                    "Present a clear and accurate account "
                    "of the documented experience."
                ),
                evidence_ids=evidence_ids,
                related_question_ids=[
                    question.question_id
                    for question in related
                ],
            )
        )

    raw_experience = context.get(
        "unstructured_experience", []
    )

    if raw_experience:
        evidence_ids = [
            record["evidence_id"]
            for record in raw_experience
        ]

        related = [
            question
            for question in questions
            if question.category == "resume_based"
            and set(evidence_ids).intersection(
                question.evidence_ids
            )
        ]

        result.append(
            create_revision_topic(
                topic="Documented experience statements",
                category="experience",
                priority="medium",
                reason=(
                    "Original experience statements "
                    "are available without complete "
                    "structured experience records."
                ),
                concepts=[
                    "Original experience evidence",
                    "Actual responsibilities",
                    "Individual contribution",
                    "Relevant learning outcomes",
                ],
                practice_tasks=[
                    "Review the original experience section.",
                    "Clarify the context of each statement.",
                    "Prepare genuine supporting examples.",
                ],
                expected_outcome=(
                    "Explain documented experience "
                    "without inventing missing details."
                ),
                evidence_ids=evidence_ids,
                related_question_ids=[
                    question.question_id
                    for question in related
                ],
            )
        )

    return result


# ---------------------------------------------------------
# Qualification and other non-skill gaps
# ---------------------------------------------------------

def build_qualification_revision_topics(
    context,
    questions,
):
    """Prepare clarification tasks for non-skill gaps."""

    result = []

    for gap in context["skill_gaps"]:
        if gap["component"] in {
            "required_skills",
            "preferred_skills",
        }:
            continue

        requirement = gap["requirement"]

        evidence_ids = gap["evidence_ids"]

        related = [
            question
            for question in questions
            if question.category == "role_specific"
            and set(evidence_ids).intersection(
                question.evidence_ids
            )
        ]

        key = normalize_topic(requirement).rstrip(".")
        practical = {
            "debugging": ("Debugging", ["Reproducing errors", "Tracing execution", "Regression tests"], ["Reproduce a bug in a small program.", "Use logs or a debugger to isolate the cause.", "Fix the bug and add a regression test."]),
            "documentation": ("Documentation", ["API contracts", "Usage examples", "Clear technical explanations"], ["Document a small API or function.", "Write and verify a usage example."]),
        }
        if key in practical:
            name, concepts, tasks = practical[key]
            result.append(create_revision_topic(
                topic=name, category="technical_skill", priority=gap["priority"],
                reason="The role calls for practical preparation in " + name + ".",
                concepts=concepts, practice_tasks=tasks,
                expected_outcome="Demonstrate the skill with a working example.",
                evidence_ids=evidence_ids,
                related_question_ids=[q.question_id for q in related],
            ))
            continue

        # Merge only narrowly recognized overlapping skill requirements.
        aliases = {
            "excellent verbal and written communication skills": "Communication",
            "can effectively articulate complex ideas and influence others through well-reasoned explanations": "Communication",
            "strong technical background with analytical and problem-solving skills": "Problem-Solving",
        }
        target = aliases.get(key)
        if target and any(normalize_topic(item["topic"]) == normalize_topic(target)
                          for item in context["preparation_topics"]):
            result.append(create_revision_topic(
                topic=target, category="soft_skill", priority=gap["priority"],
                reason="Related posting requirement: " + requirement,
                concepts=[requirement],
                practice_tasks=["Prepare a genuine example addressing the stated requirement."],
                expected_outcome="Explain relevant knowledge using a truthful example.",
                evidence_ids=evidence_ids,
                related_question_ids=[q.question_id for q in related],
            ))
            continue

        result.append(
            create_revision_topic(
                topic=requirement,
                category="qualification",
                priority=gap["priority"],
                reason=(
                    "The skill gap analysis identified "
                    "an area requiring clarification "
                    "or additional preparation."
                ),
                concepts=[
                    "Actual internship requirement",
                    "Available supporting evidence",
                    "Unresolved eligibility or qualification details",
                ],
                practice_tasks=[
                    "Review the original requirement.",
                    "Identify genuine supporting documentation.",
                    "Clarify any missing or uncertain information.",
                    "Determine whether further preparation "
                    "or formal qualification is necessary.",
                ],
                expected_outcome=(
                    "Explain actual alignment with the "
                    "requirement and acknowledge unresolved gaps."
                ),
                evidence_ids=evidence_ids,
                related_question_ids=[
                    question.question_id
                    for question in related
                ],
            )
        )

    return result


# ---------------------------------------------------------
# Role and behavioral preparation
# ---------------------------------------------------------

def build_general_revision_topics(
    context,
    questions,
):
    """Create role-specific and behavioral preparation topics."""

    role_questions = [
        question
        for question in questions
        if question.category == "role_specific"
    ]

    hr_questions = [
        question
        for question in questions
        if question.category == "hr_general"
    ]

    result = [
        create_revision_topic(
            topic=f"{context['job_title']} preparation",
            category="role_knowledge",
            priority="high",
            reason=(
                "Understanding the selected internship "
                "helps connect preparation to actual "
                "role requirements."
            ),
            concepts=[
                "Internship responsibilities",
                "Required and preferred skills",
                "Relevant qualifications",
                "Expected contribution and learning goals",
            ],
            practice_tasks=[
                "Review the selected internship posting.",
                "Summarize its main responsibilities.",
                "Prepare realistic approaches to role-specific tasks.",
                "Identify requirements needing further preparation.",
            ],
            expected_outcome=(
                "Explain the role and demonstrate "
                "a realistic preparation strategy."
            ),
            evidence_ids=[
                evidence_id
                for question in role_questions
                for evidence_id in question.evidence_ids
            ],
            related_question_ids=[
                question.question_id
                for question in role_questions
            ],
        ),
        create_revision_topic(
            topic="Behavioral interview preparation",
            category="behavioral",
            priority="medium",
            reason=(
                "Behavioral preparation helps communicate "
                "genuine experiences and professional motivation."
            ),
            concepts=[
                "STAR response framework",
                "Professional communication",
                "Career motivation",
                "Self-awareness and learning",
            ],
            practice_tasks=[
                "Prepare a concise self-introduction.",
                "Identify genuine behavioral examples.",
                "Practice STAR responses.",
                "Prepare questions to ask the interviewer.",
            ],
            expected_outcome=(
                "Deliver clear, relevant and truthful "
                "behavioral interview responses."
            ),
            evidence_ids=[
                evidence_id
                for question in hr_questions
                for evidence_id in question.evidence_ids
            ],
            related_question_ids=[
                question.question_id
                for question in hr_questions
            ],
        ),
    ]

    return result


# ---------------------------------------------------------
# Revision consolidation
# ---------------------------------------------------------

def revision_importance_key(topic):
    """Rank missing skill evidence first, then practical preparation."""
    if topic.category in {"technical_skill", "soft_skill"} and "sufficient supporting resume evidence was not identified" in topic.reason:
        return 0
    return {"technical_skill": 1, "soft_skill": 2, "project": 3,
            "experience": 4, "role_knowledge": 5, "qualification": 6,
            "behavioral": 7}.get(topic.category, 8)


def consolidate_revision_topics(topics):
    """Merge repeated topics without losing evidence."""

    merged = {}

    for topic in topics:
        key = (
            topic.category,
            normalize_topic(topic.topic),
        )

        if key not in merged:
            merged[key] = topic.model_copy(deep=True)
            continue

        existing = merged[key]

        priority = min(
            (existing.priority, topic.priority),
            key=lambda value: PRIORITY_ORDER[value],
        )

        reasons = unique_values([
            existing.reason,
            topic.reason,
        ])

        merged[key] = existing.model_copy(
            update={
                "priority": priority,
                "reason": " ".join(reasons),
                "concepts_to_review": unique_values(
                    existing.concepts_to_review
                    + topic.concepts_to_review
                ),
                "practice_tasks": unique_values(
                    existing.practice_tasks
                    + topic.practice_tasks
                ),
                "evidence_ids": unique_values(
                    existing.evidence_ids
                    + topic.evidence_ids
                ),
                "related_question_ids": unique_values(
                    existing.related_question_ids
                    + topic.related_question_ids
                ),
            }
        )

    return sorted(
        merged.values(),
        key=lambda topic: (
            PRIORITY_ORDER[topic.priority],
            revision_importance_key(topic),
            topic.topic.casefold(),
        ),
    )


# ---------------------------------------------------------
# Complete revision engine
# ---------------------------------------------------------

def generate_revision_topics(
    context,
    questions,
):
    """Generate a consolidated interview revision plan."""

    topics = []

    topics.extend(
        build_skill_revision_topics(
            context, questions
        )
    )

    topics.extend(
        build_project_revision_topics(
            context, questions
        )
    )

    topics.extend(
        build_experience_revision_topics(
            context, questions
        )
    )

    topics.extend(
        build_qualification_revision_topics(
            context, questions
        )
    )

    topics.extend(
        build_general_revision_topics(
            context, questions
        )
    )

    return consolidate_revision_topics(topics)
