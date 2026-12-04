
import hashlib
from collections import Counter

from app.interview_question_bank import (
    BEHAVIORAL_QUESTIONS,
    get_technical_questions,
    is_soft_skill,
    normalize_topic,
)


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

QUESTION_CATEGORIES = (
    "technical",
    "resume_based",
    "project_based",
    "role_specific",
    "hr_general",
)

DEFAULT_DISTRIBUTION = {
    "technical": 5,
    "resume_based": 3,
    "project_based": 3,
    "role_specific": 2,
    "hr_general": 2,
}

PRIORITY_ORDER = {
    "high": 0,
    "medium": 1,
    "low": 2,
}

DIFFICULTIES = {
    "beginner",
    "intermediate",
    "advanced",
}


# ---------------------------------------------------------
# Question allocation
# ---------------------------------------------------------

def allocate_question_counts(question_count):
    """Allocate questions across all five categories."""

    if (
        not isinstance(question_count, int)
        or isinstance(question_count, bool)
        or not 5 <= question_count <= 30
    ):
        raise ValueError(
            "Question count must be between 5 and 30."
        )

    counts = {
        category: 1
        for category in QUESTION_CATEGORIES
    }

    remaining = question_count - 5

    while remaining > 0:
        category = max(
            QUESTION_CATEGORIES,
            key=lambda item: (
                DEFAULT_DISTRIBUTION[item]
                * question_count / 15
                - counts[item]
            ),
        )

        counts[category] += 1
        remaining -= 1

    return counts


# ---------------------------------------------------------
# Question draft construction
# ---------------------------------------------------------

def build_question_id(category, question):
    """Generate a stable question identifier."""

    payload = (
        f"{category}|"
        f"{' '.join(question.casefold().split())}"
    )

    digest = hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()[:20]

    return f"interview_question_{digest}"


def create_question(
    category,
    difficulty,
    priority,
    question,
    purpose,
    related_topics=None,
    evidence_ids=None,
):
    """Create a standardized question draft."""

    return {
        "question_id": build_question_id(
            category,
            question,
        ),
        "category": category,
        "difficulty": difficulty,
        "priority": priority,
        "question": question.strip(),
        "purpose": purpose.strip(),
        "related_topics": list(
            dict.fromkeys(related_topics or [])
        ),
        "evidence_ids": list(
            dict.fromkeys(
                item
                for item in (evidence_ids or [])
                if item
            )
        ),
    }


def unique_questions(questions):
    """Remove duplicate question text."""

    seen = set()
    result = []

    for question in questions:
        key = " ".join(
            question["question"].casefold().split()
        )

        if key in seen:
            continue

        seen.add(key)
        result.append(question)

    return result


def prioritize_topics(topics):
    """Prioritize gaps within each preparation priority."""

    status_order = {
        "missing_evidence": 0,
        "confirmed_mismatch": 0,
        "partial_evidence": 1,
        "unverified": 2,
        None: 3,
    }

    return sorted(
        topics,
        key=lambda item: (
            PRIORITY_ORDER.get(
                item["priority"], 2
            ),
            status_order.get(
                item.get("evidence_status"), 3
            ),
            item["topic"].casefold(),
        ),
    )


# ---------------------------------------------------------
# Technical questions
# ---------------------------------------------------------

def generate_technical_questions(
    context,
    difficulty,
):
    """Generate questions from role-relevant technical topics."""

    topics = prioritize_topics(
        context["preparation_topics"]
    )

    question_groups = []
    seen_topics = set()

    student_skill_names = {
        normalize_topic(item["skill"])
        for item in context["student_skills"]
    }

    for topic in topics:
        name = topic["topic"]

        alternatives = topic.get(
            "alternative_options", []
        )

        selected_topic = name

        if len(alternatives) > 1:
            technical_options = [
                option
                for option in alternatives
                if not is_soft_skill(option)
            ]

            if not technical_options:
                continue

            selected_topic = next(
                (
                    option
                    for option in technical_options
                    if normalize_topic(option)
                    in student_skill_names
                ),
                technical_options[0],
            )

        if is_soft_skill(selected_topic):
            continue

        normalized = normalize_topic(
            selected_topic
        )

        if normalized in seen_topics:
            continue

        seen_topics.add(normalized)

        purpose = (
            "Assess understanding of a "
            "role-relevant technical topic."
        )

        if topic.get("evidence_status") == (
            "missing_evidence"
        ):
            purpose = (
                "Prepare for a role requirement "
                "without sufficient resume evidence."
            )

        elif topic.get("evidence_status") == (
            "partial_evidence"
        ):
            purpose = (
                "Strengthen the ability to demonstrate "
                "knowledge beyond existing resume mentions."
            )

        if len(alternatives) > 1:
            purpose += (
                " This is one preparation option "
                "within an alternative skill requirement."
            )

        group = []

        for question in get_technical_questions(
            selected_topic,
            difficulty,
        ):
            group.append(
                create_question(
                    category="technical",
                    difficulty=difficulty,
                    priority=topic["priority"],
                    question=question,
                    purpose=purpose,
                    related_topics=[selected_topic],
                    evidence_ids=topic["evidence_ids"],
                )
            )

        question_groups.append(group)

    # If no technical job topics exist, use documented
    # student skills without claiming proficiency.
    if not question_groups:
        for skill in context["student_skills"]:
            name = skill["skill"]

            if is_soft_skill(name):
                continue

            group = []

            for question in get_technical_questions(
                name,
                difficulty,
            ):
                group.append(
                    create_question(
                        "technical",
                        difficulty,
                        "medium",
                        question,
                        "Explore a skill appearing in "
                        "the student profile.",
                        [name],
                        skill["evidence_ids"],
                    )
                )

            question_groups.append(group)

    # Round-robin selection gives different topics
    # an opportunity before repeating a single topic.
    questions = []

    max_length = max(
        (
            len(group)
            for group in question_groups
        ),
        default=0,
    )

    for index in range(max_length):
        for group in question_groups:
            if index < len(group):
                questions.append(group[index])

    # Safe general technical practice.
    fallback_questions = {
        "beginner": [
            "How would you break a technical problem into smaller steps?",
            "How would you check whether a simple technical solution works?",
            "What information would you gather before starting a technical task?",
        ],
        "intermediate": [
            "How would you investigate an unexpected error in a technical system?",
            "How would you compare two possible solutions to a technical problem?",
            "How would you test a solution before delivering it?",
        ],
        "advanced": [
            "How would you investigate a reliability problem with limited diagnostic information?",
            "How would you evaluate trade-offs between performance and maintainability?",
            "How would you design a testing strategy for a complex technical solution?",
        ],
    }

    for question in fallback_questions[difficulty]:
        questions.append(
            create_question(
                "technical",
                difficulty,
                "low",
                question,
                "Practice general technical reasoning.",
                ["Technical problem-solving"],
            )
        )

    return unique_questions(questions)


# ---------------------------------------------------------
# Resume-based questions
# ---------------------------------------------------------

def generate_resume_questions(
    context,
    difficulty,
):
    """Generate questions grounded in resume evidence."""

    questions = []

    experience_groups = []

    for experience in context["experience"]:
        role = experience["role"]
        company = experience["company"]

        label = " at ".join(
            item
            for item in (role, company)
            if item
        )

        if not label:
            continue

        templates = [
            (
                f"Your profile lists {label}. "
                "What were your main responsibilities "
                "and individual contributions?"
            ),
            (
                f"What did you learn during your "
                f"experience listed as {label}?"
            ),
            (
                f"How is your experience listed as "
                f"{label} relevant to this internship?"
            ),
        ]

        group = []
        for question in templates:
            group.append(
                create_question(
                    "resume_based",
                    difficulty,
                    "high",
                    question,
                    "Explain documented experience "
                    "and its relevance to the role.",
                    [role or company],
                    experience["evidence_ids"],
                )
            )

        experience_groups.append(group)

    for index in range(3):
        for group in experience_groups:
            questions.append(group[index])

    for record in context.get(
        "unstructured_experience", []
    ):
        questions.append(
            create_question(
                "resume_based",
                difficulty,
                "medium",
                (
                    "Your resume includes the statement "
                    f"'{record['text']}'. "
                    "Can you explain its context "
                    "and your actual contribution?"
                ),
                "Clarify an original resume statement "
                "without assuming additional experience.",
                ["Resume experience"],
                [record["evidence_id"]],
            )
        )

    relevant_topics = {
        normalize_topic(item["topic"])
        for item in context["preparation_topics"]
    }

    skills = sorted(
        context["student_skills"],
        key=lambda item: (
            normalize_topic(item["skill"])
            not in relevant_topics,
            not item["explicitly_listed"],
            item["skill"].casefold(),
        ),
    )

    for skill in skills:
        name = skill["skill"]

        if skill["explicitly_listed"]:
            introduction = (
                f"Your resume lists {name}."
            )
        else:
            introduction = (
                f"Your profile contains evidence "
                f"related to {name}."
            )

        questions.append(
            create_question(
                "resume_based",
                difficulty,
                (
                    "high"
                    if normalize_topic(name)
                    in relevant_topics
                    else "medium"
                ),
                (
                    f"{introduction} "
                    "What is your current level of "
                    "knowledge, and can you provide "
                    "a genuine example if available?"
                ),
                "Clarify actual skill proficiency "
                "without assuming practical experience.",
                [name],
                skill["evidence_ids"],
            )
        )

    for section in (
        "education",
        "certifications",
        "awards",
    ):
        for record in context["resume_context"].get(
            section, []
        ):
            questions.append(
                create_question(
                    "resume_based",
                    difficulty,
                    "medium",
                    (
                        "Your resume includes "
                        f"'{record['text']}'. "
                        "How does this relate to your "
                        "preparation for this internship?"
                    ),
                    "Connect documented background "
                    "with the selected role.",
                    [section],
                    [record["evidence_id"]],
                )
            )

    fallback_questions = [
        "Which parts of your actual background are most relevant to this internship?",
        "What skills can you currently demonstrate with genuine examples?",
        "Which areas of your resume would you like to strengthen?",
        "How would you explain your current learning progress to an interviewer?",
        "What evidence would you provide to demonstrate your readiness for this role?",
        "How would you describe your academic and practical background?",
    ]

    for question in fallback_questions:
        questions.append(
            create_question(
                "resume_based",
                difficulty,
                "medium",
                question,
                "Practice presenting an accurate "
                "account of the student's background.",
                ["Resume preparation"],
            )
        )

    return unique_questions(questions)


# ---------------------------------------------------------
# Project-based questions
# ---------------------------------------------------------

def generate_project_questions(
    context,
    difficulty,
):
    """Generate grounded or explicitly hypothetical questions."""

    groups = []

    for project in context["projects"]:
        title = project["title"]

        templates = [
            (
                f"Your profile lists '{title}'. "
                "What was its objective and what "
                "was your individual contribution?"
            ),
            (
                f"How did you approach the design "
                f"and implementation of '{title}'?"
            ),
            (
                f"How did you evaluate '{title}', "
                "and what would you improve if "
                "you continued working on it?"
            ),
            (
                f"What challenges, if any, did you "
                f"encounter while working on '{title}'?"
            ),
        ]

        if project["technologies"]:
            technology = project["technologies"][0]

            templates.append(
                f"Your profile associates {technology} "
                f"with '{title}'. How was it used, "
                "and what alternatives did you consider?"
            )

        group = []

        for question in templates:
            group.append(
                create_question(
                    "project_based",
                    difficulty,
                    "high",
                    question,
                    "Explain project decisions, "
                    "contributions and learning.",
                    [title] + project["technologies"],
                    project["evidence_ids"],
                )
            )

        groups.append(group)

    questions = []

    for index in range(
        max(
            (len(group) for group in groups),
            default=0,
        )
    ):
        for group in groups:
            if index < len(group):
                questions.append(group[index])

    for record in context.get(
        "unstructured_projects", []
    ):
        questions.append(
            create_question(
                "project_based",
                difficulty,
                "medium",
                (
                    "Your resume's project section "
                    f"includes '{record['text']}'. "
                    "Can you explain the project "
                    "context and your contribution?"
                ),
                "Clarify project evidence without "
                "inventing structured project details.",
                ["Project explanation"],
                [record["evidence_id"]],
            )
        )

    role = context["job_title"]

    hypothetical_questions = [
        f"Hypothetically, what small project would you build to prepare for the {role} position?",
        "Hypothetically, how would you define the requirements for a new project?",
        "Hypothetically, how would you choose suitable tools for a new project?",
        "Hypothetically, how would you test and evaluate a project before presenting it?",
        "Hypothetically, how would you document a project for another student to reproduce?",
        "Hypothetically, how would you manage a project with limited time and resources?",
    ]

    for question in hypothetical_questions:
        questions.append(
            create_question(
                "project_based",
                difficulty,
                "medium",
                question,
                "Practice project planning without "
                "assuming previous project experience.",
                ["Hypothetical project"],
            )
        )

    return unique_questions(questions)


# ---------------------------------------------------------
# Role-specific questions
# ---------------------------------------------------------

def generate_role_questions(
    context,
    difficulty,
):
    """Generate questions based on internship requirements."""

    questions = []

    job_context = context["job_context"]

    for record in job_context["responsibilities"]:
        responsibility = record["text"].rstrip(" .;:")

        questions.append(
            create_question(
                "role_specific",
                difficulty,
                "high",
                (
                    "The internship lists the "
                    f"responsibility '{responsibility}'. "
                    "How would you approach this task?"
                ),
                "Assess understanding of an actual "
                "internship responsibility.",
                [responsibility],
                [record["evidence_id"]],
            )
        )

    for gap in context["skill_gaps"]:
        if gap["component"] in {
            "required_skills",
            "preferred_skills",
        }:
            continue

        requirement = gap["requirement"].rstrip(" .;:")

        questions.append(
            create_question(
                "role_specific",
                difficulty,
                gap["priority"],
                (
                    "The role includes the requirement "
                    f"'{requirement}'. "
                    "What relevant evidence can you "
                    "provide, and how would you "
                    "address any remaining gaps?"
                ),
                "Prepare an accurate explanation "
                "of role alignment and limitations.",
                [requirement],
                gap["evidence_ids"],
            )
        )

    for record in job_context["qualifications"]:
        qualification = record["text"].rstrip(" .;:")

        questions.append(
            create_question(
                "role_specific",
                difficulty,
                "medium",
                (
                    "The posting mentions "
                    f"'{qualification}'. "
                    "How would you explain your "
                    "alignment with this requirement?"
                ),
                "Prepare for role-specific "
                "qualification discussions.",
                [qualification],
                [record["evidence_id"]],
            )
        )

    role = context["job_title"]
    company = context["company"]

    fallback_questions = [
        f"What interests you about the {role} position at {company}?",
        f"How would you prepare for your first week as a {role}?",
        "Which requirements in this posting are you most prepared to demonstrate?",
        "Which requirements would require additional learning before starting this role?",
        "How would you clarify expectations for an unfamiliar internship task?",
        "How would you measure your progress during this internship?",
    ]

    for question in fallback_questions:
        questions.append(
            create_question(
                "role_specific",
                difficulty,
                "medium",
                question,
                "Assess understanding of the "
                "selected internship.",
                [role],
            )
        )

    return unique_questions(questions)


# ---------------------------------------------------------
# HR and general questions
# ---------------------------------------------------------

def generate_hr_questions(
    context,
    difficulty,
):
    """Generate behavioral and general interview questions."""

    questions = []

    for topic in prioritize_topics(
        context["preparation_topics"]
    ):
        name = topic["topic"]

        if not is_soft_skill(name):
            continue

        questions.append(
            create_question(
                "hr_general",
                difficulty,
                topic["priority"],
                (
                    f"Can you describe a genuine example "
                    f"of {name}? If you do not have one, "
                    "explain how you would demonstrate "
                    "it in a hypothetical situation."
                ),
                "Prepare for a role-relevant "
                "behavioral skill.",
                [name],
                topic["evidence_ids"],
            )
        )

    for question in BEHAVIORAL_QUESTIONS:
        questions.append(
            create_question(
                "hr_general",
                difficulty,
                "medium",
                question,
                "Practice professional communication, "
                "self-awareness and behavioral responses.",
                ["Behavioral interview"],
            )
        )

    return unique_questions(questions)


# ---------------------------------------------------------
# Complete question generator
# ---------------------------------------------------------

def generate_interview_questions(
    context,
    difficulty="intermediate",
    question_count=15,
):
    """Generate a balanced, deterministic question set."""

    if not isinstance(context, dict):
        raise ValueError(
            "Interview context must be a dictionary."
        )

    if difficulty not in DIFFICULTIES:
        raise ValueError(
            "Unsupported interview difficulty."
        )

    counts = allocate_question_counts(
        question_count
    )

    generators = {
        "technical": generate_technical_questions,
        "resume_based": generate_resume_questions,
        "project_based": generate_project_questions,
        "role_specific": generate_role_questions,
        "hr_general": generate_hr_questions,
    }

    pools = {
        category: generator(context, difficulty)
        for category, generator in generators.items()
    }

    selected = []
    seen = set()

    def add_question(question):
        key = " ".join(
            question["question"].casefold().split()
        )

        if key in seen:
            return False

        seen.add(key)
        selected.append(question)

        return True

    # Initial balanced allocation.
    for category in QUESTION_CATEGORIES:
        added = 0

        for question in pools[category]:
            if added >= counts[category]:
                break

            if add_question(question):
                added += 1

    # Redistribute unused slots when a category
    # has insufficient distinct questions.
    while len(selected) < question_count:
        previous_count = len(selected)

        for category in QUESTION_CATEGORIES:
            for question in pools[category]:
                if add_question(question):
                    break

            if len(selected) >= question_count:
                break

        if len(selected) == previous_count:
            break

    if len(selected) != question_count:
        raise ValueError(
            "Unable to generate the requested "
            "number of distinct interview questions."
        )

    category_order = {
        category: index
        for index, category in enumerate(
            QUESTION_CATEGORIES
        )
    }

    return sorted(
        selected,
        key=lambda item: category_order[
            item["category"]
        ],
    )


def summarize_question_distribution(questions):
    """Count generated questions by category."""

    counts = Counter(
        question["category"]
        for question in questions
    )

    return {
        category: counts.get(category, 0)
        for category in QUESTION_CATEGORIES
    }
