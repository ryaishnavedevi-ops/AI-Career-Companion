
from app.interview_schema import (
    InterviewQuestion,
    QuestionGuidance,
)

from app.interview_question_bank import (
    get_revision_concepts,
    normalize_topic,
)


# ---------------------------------------------------------
# Question-specific technical guidance
# ---------------------------------------------------------

TECHNICAL_GUIDANCE = {
    "software development": [
        {"keywords": ("bug", "deployment"), "key_points": ["Reproduce the failure", "Compare environments and logs", "Isolate the change", "Verify a fix with regression tests"], "practice": ["Debug a deliberately broken local application."], "mistakes": ["Changing several variables at once."]},
        {"keywords": ("api feature",), "key_points": ["Request and response contract", "Input validation", "Success and error tests"], "practice": ["Design and test a small endpoint."], "mistakes": ["Testing only the happy path."]},
        {"keywords": ("merging",), "key_points": ["Review the diff", "Check tests and edge cases", "Check compatibility and security"], "practice": ["Review a sample pull request."], "mistakes": ["Approving without checking behavior."]},
    ],
    "java": [
        {"keywords": ("interface", "abstract class"), "key_points": ["Interface contracts", "Shared implementation and state", "Multiple interface implementation", "Composition versus inheritance"], "practice": ["Implement a small interface and abstract base class."], "mistakes": ["Assuming interfaces cannot contain default methods."]},
        {"keywords": ("arraylist", "hashmap"), "key_points": ["Ordered indexed collection versus key-value mapping", "Lookup and insertion trade-offs", "Equality and hashing"], "practice": ["Implement indexed and keyed lookups."], "mistakes": ["Assuming HashMap preserves insertion order."]},
    ],
    "docker": [
        {
            "keywords": ("containerize",),
            "key_points": [
                "Base image and Dockerfile instructions",
                "Application dependency installation",
                "Container startup command",
                "Port mapping and environment variables",
                "Building, running and testing the image",
            ],
            "practice": [
                "Create a Dockerfile for a small Flask application.",
                "Build the image and run a container.",
                "Verify the application through its mapped port.",
            ],
            "mistakes": [
                "Confusing images with containers.",
                "Hardcoding sensitive credentials.",
                "Ignoring application dependencies.",
            ],
        },
        {
            "keywords": ("volumes", "bind mounts"),
            "key_points": [
                "Container filesystem lifecycle",
                "Docker-managed volumes",
                "Host filesystem bind mounts",
                "Persistence and portability",
            ],
            "practice": [
                "Run a container using a named volume.",
                "Repeat using a bind mount.",
                "Compare data persistence after container removal.",
            ],
            "mistakes": [
                "Assuming container data always persists.",
                "Confusing host paths with container paths.",
            ],
        },
    ],

    "python": [
        {
            "keywords": ("generators",),
            "key_points": [
                "The yield keyword",
                "Lazy evaluation",
                "Iterator protocol",
                "Memory usage",
                "Generator exhaustion",
            ],
            "practice": [
                "Implement a generator using yield.",
                "Compare it with a function returning a list.",
                "Test iteration and generator exhaustion.",
            ],
            "mistakes": [
                "Confusing yield with return.",
                "Assuming generators can always be reused.",
            ],
        },
        {
            "keywords": ("exceptions", "exception handling"),
            "key_points": [
                "try and except blocks",
                "Specific exception types",
                "finally and cleanup",
                "Raising exceptions",
                "Useful error messages",
            ],
            "practice": [
                "Write a function that handles invalid input.",
                "Test expected and unexpected exceptions.",
                "Practice resource cleanup using finally.",
            ],
            "mistakes": [
                "Silently suppressing exceptions.",
                "Using overly broad exception handlers.",
            ],
        },
    ],

    "git": [
        {
            "keywords": ("merge conflict",),
            "key_points": [
                "Conflicting changes between branches",
                "Conflict markers",
                "Reviewing both versions",
                "Staging resolved files",
                "Testing the merged result",
            ],
            "practice": [
                "Create two branches in a practice repository.",
                "Make conflicting changes to the same file.",
                "Resolve the conflict and verify the result.",
            ],
            "mistakes": [
                "Deleting changes without reviewing them.",
                "Committing unresolved conflict markers.",
            ],
        },
    ],
}


# ---------------------------------------------------------
# Technical guidance helpers
# ---------------------------------------------------------

def find_specific_guidance(topic, question):
    """Find curated guidance for a known question pattern."""

    entries = TECHNICAL_GUIDANCE.get(
        normalize_topic(topic),
        [],
    )

    question_text = question.casefold()

    for entry in entries:
        if any(
            keyword in question_text
            for keyword in entry["keywords"]
        ):
            return entry

    return None


def build_technical_guidance(question):
    """Prepare technical answer guidance."""

    topics = question["related_topics"]

    topic = (
        topics[0]
        if topics
        else "Technical problem-solving"
    )

    specific = find_specific_guidance(
        topic,
        question["question"],
    )

    if specific:
        key_points = list(specific["key_points"])
        preparation_steps = list(specific["practice"])
        mistakes = list(specific["mistakes"])

    else:
        key_points = get_revision_concepts(topic)

        preparation_steps = [
            f"Review the relevant fundamentals of {topic}.",
            "Prepare a small example addressing the question.",
            "Explain the example and its limitations aloud.",
        ]

        mistakes = [
            "Giving definitions without explaining their application.",
            "Ignoring the specific question being asked.",
        ]

    if question["difficulty"] == "advanced":
        preparation_steps.append(
            "Compare alternative approaches, trade-offs "
            "and possible failure scenarios."
        )

    elif question["difficulty"] == "beginner":
        preparation_steps.append(
            "Practice explaining the concept using "
            "simple terminology."
        )

    mistakes.append(
        "Claiming practical experience or proficiency "
        "that you cannot demonstrate."
    )

    return QuestionGuidance(
        answer_approach=(
            f"Answer the specific question about {topic}. "
            "Explain the relevant concept, describe "
            "how it works, and provide a genuine or "
            "clearly hypothetical example. Discuss "
            "limitations where appropriate."
        ),
        key_points=key_points,
        preparation_steps=preparation_steps,
        common_mistakes=mistakes,
    )


# ---------------------------------------------------------
# Resume-based guidance
# ---------------------------------------------------------

def build_resume_guidance(question):
    """Guide students in explaining documented background."""

    return QuestionGuidance(
        answer_approach=(
            "Begin with the relevant resume statement. "
            "Explain its context, your actual involvement, "
            "what you learned and its relevance to the role. "
            "Clarify any limitations honestly."
        ),
        key_points=[
            "Relevant documented background",
            "Individual responsibilities and contribution",
            "Knowledge or skills demonstrated",
            "Learning outcomes",
            "Relevance to the selected internship",
        ],
        preparation_steps=[
            "Locate the corresponding statement in your resume.",
            "Prepare an accurate explanation of the statement.",
            "Identify a genuine example that supports it.",
            "Practice a concise response without exaggeration.",
        ],
        common_mistakes=[
            "Repeating the resume without explanation.",
            "Presenting team achievements as individual work.",
            "Inventing responsibilities or measurable outcomes.",
            "Overstating proficiency in listed skills.",
        ],
    )


# ---------------------------------------------------------
# Project-based guidance
# ---------------------------------------------------------

def build_project_guidance(question):
    """Prepare documented or hypothetical project guidance."""

    hypothetical = question["question"].casefold().startswith(
        "hypothetically"
    )

    if hypothetical:
        return QuestionGuidance(
            answer_approach=(
                "Clearly identify the answer as a proposed "
                "project rather than completed work. "
                "Describe the problem, planned solution, "
                "tools, implementation steps and evaluation."
            ),
            key_points=[
                "Proposed project objective",
                "Requirements and scope",
                "Suitable tools and technologies",
                "Implementation strategy",
                "Testing and evaluation plan",
            ],
            preparation_steps=[
                "Outline a small project relevant to the role.",
                "Choose tools and explain their suitability.",
                "Define realistic implementation milestones.",
                "Describe how the proposed solution would be tested.",
            ],
            common_mistakes=[
                "Presenting a hypothetical project as completed.",
                "Inventing implementation results.",
                "Proposing unrealistic project scope.",
            ],
        )

    return QuestionGuidance(
        answer_approach=(
            "Explain the documented project objective, "
            "your actual contribution and relevant "
            "technical decisions. Describe testing, "
            "results and challenges only when applicable. "
            "If something was not implemented, explain "
            "how you would approach it."
        ),
        key_points=[
            "Project objective and problem statement",
            "Actual individual contribution",
            "Architecture and technology choices",
            "Testing or evaluation, if performed",
            "Challenges and possible improvements",
        ],
        preparation_steps=[
            "Review the original project evidence.",
            "Prepare a simple architecture explanation.",
            "Identify your own contribution accurately.",
            "Review the technologies actually used.",
            "Prepare realistic improvement suggestions.",
        ],
        common_mistakes=[
            "Claiming ownership of work completed by others.",
            "Inventing evaluation metrics or results.",
            "Listing technologies without explaining their use.",
            "Confusing proposed improvements with completed work.",
        ],
    )


# ---------------------------------------------------------
# Role-specific guidance
# ---------------------------------------------------------

def build_role_guidance(question):
    """Prepare guidance for actual internship requirements."""

    return QuestionGuidance(
        answer_approach=(
            "Explain your understanding of the requirement "
            "or responsibility. Describe a realistic approach "
            "to fulfilling it, connect genuine relevant "
            "knowledge where available, and acknowledge "
            "any preparation still needed."
        ),
        key_points=[
            "Understanding of the role requirement",
            "Proposed approach to the task",
            "Relevant tools or knowledge",
            "Quality checks and expected outcomes",
            "Current limitations and learning needs",
        ],
        preparation_steps=[
            "Review the corresponding internship requirement.",
            "Break the responsibility into practical steps.",
            "Identify relevant knowledge from your background.",
            "Practice explaining how you would perform the task.",
        ],
        common_mistakes=[
            "Giving an answer unrelated to the selected role.",
            "Claiming knowledge of internal company processes.",
            "Pretending to satisfy an unsupported qualification.",
            "Ignoring testing or quality considerations.",
        ],
    )


# ---------------------------------------------------------
# Behavioral guidance
# ---------------------------------------------------------

def build_hr_guidance(question):
    """Prepare behavioral and general interview guidance."""

    text = question["question"].casefold()

    if "tell me about yourself" in text:
        return QuestionGuidance(
            answer_approach=(
                "Use a present-past-future structure: "
                "introduce your current academic or career "
                "position, summarize relevant background, "
                "and explain your interest in the role."
            ),
            key_points=[
                "Current academic or career position",
                "Relevant skills and genuine experience",
                "Career interests",
                "Connection to the internship",
            ],
            preparation_steps=[
                "Prepare a 60 to 90 second introduction.",
                "Select two or three relevant background details.",
                "Practice a clear and natural delivery.",
            ],
            common_mistakes=[
                "Reciting the entire resume.",
                "Including irrelevant personal details.",
                "Inventing achievements.",
            ],
        )

    if "why are you interested" in text:
        return QuestionGuidance(
            answer_approach=(
                "Connect your genuine career interests "
                "and learning goals to the responsibilities "
                "and requirements in the internship posting."
            ),
            key_points=[
                "Genuine motivation",
                "Understanding of the internship",
                "Relevant background",
                "Learning goals",
            ],
            preparation_steps=[
                "Review the selected internship description.",
                "Identify responsibilities that interest you.",
                "Prepare an explanation of your motivation.",
            ],
            common_mistakes=[
                "Giving generic praise about the company.",
                "Inventing company-specific facts.",
                "Providing an unrelated motivation.",
            ],
        )

    return QuestionGuidance(
        answer_approach=(
            "For experience-based questions, use STAR: "
            "Situation, Task, Action and Result. "
            "Use a genuine example where available. "
            "For hypothetical questions, clearly explain "
            "what you would do and why."
        ),
        key_points=[
            "Situation and relevant context",
            "Task or responsibility",
            "Individual actions",
            "Actual result or expected outcome",
            "Lessons learned",
        ],
        preparation_steps=[
            "Identify a genuine academic, project or work example.",
            "Organize the example using STAR where appropriate.",
            "Practice explaining your own actions clearly.",
            "Prepare a hypothetical response if no example exists.",
        ],
        common_mistakes=[
            "Inventing a personal story.",
            "Giving vague answers without individual actions.",
            "Fabricating results.",
            "Presenting hypothetical outcomes as real achievements.",
        ],
    )


# ---------------------------------------------------------
# Complete guidance engine
# ---------------------------------------------------------

GUIDANCE_BUILDERS = {
    "technical": build_technical_guidance,
    "resume_based": build_resume_guidance,
    "project_based": build_project_guidance,
    "role_specific": build_role_guidance,
    "hr_general": build_hr_guidance,
}


def generate_question_guidance(question):
    """Generate preparation guidance for a question draft."""

    if not isinstance(question, dict):
        raise ValueError("Question must be a dictionary.")

    category = question.get("category")

    builder = GUIDANCE_BUILDERS.get(category)

    if builder is None:
        raise ValueError(
            f"Unsupported question category: {category}"
        )

    return builder(question)


def attach_question_guidance(questions):
    """Convert question drafts into validated question models."""

    result = []

    for question in questions:
        guidance = generate_question_guidance(question)

        result.append(
            InterviewQuestion(
                **question,
                guidance=guidance,
            )
        )

    return result
