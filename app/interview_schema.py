
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------
# Supported interview preparation types
# ---------------------------------------------------------

QuestionCategory = Literal[
    "technical",
    "resume_based",
    "project_based",
    "role_specific",
    "hr_general",
]

QuestionDifficulty = Literal[
    "beginner",
    "intermediate",
    "advanced",
]

PreparationPriority = Literal[
    "high",
    "medium",
    "low",
]

EvidenceSource = Literal[
    "student_profile",
    "resume",
    "job_requirement",
    "job_responsibility",
    "skill_gap",
    "general_interview",
]

RevisionCategory = Literal[
    "technical_skill",
    "soft_skill",
    "project",
    "experience",
    "role_knowledge",
    "behavioral",
    "qualification",
]

GenerationMode = Literal[
    "deterministic",
    "hybrid",
]


# ---------------------------------------------------------
# Base schema
# ---------------------------------------------------------

class InterviewModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


# ---------------------------------------------------------
# Interview preparation request
# ---------------------------------------------------------

class InterviewRequest(InterviewModel):
    candidate_id: str = Field(
        min_length=1,
        max_length=100,
    )

    resume_id: str = Field(
        min_length=1,
        max_length=100,
    )

    job_id: str = Field(
        min_length=1,
        max_length=100,
    )

    difficulty: QuestionDifficulty = "intermediate"

    question_count: int = Field(
        default=15,
        ge=5,
        le=30,
    )

    use_ai: bool = False


# ---------------------------------------------------------
# Supporting evidence
# ---------------------------------------------------------

class InterviewEvidence(InterviewModel):
    evidence_id: str = Field(min_length=1)

    source: EvidenceSource

    text: str = Field(min_length=1)

    reference: str | None = None


# ---------------------------------------------------------
# Preparation guidance
# ---------------------------------------------------------

class QuestionGuidance(InterviewModel):
    answer_approach: str = Field(min_length=1)

    key_points: list[str] = Field(min_length=1)

    preparation_steps: list[str] = Field(min_length=1)

    common_mistakes: list[str] = Field(
        default_factory=list,
    )


# ---------------------------------------------------------
# Individual interview question
# ---------------------------------------------------------

class InterviewQuestion(InterviewModel):
    question_id: str = Field(min_length=1)

    category: QuestionCategory

    difficulty: QuestionDifficulty

    priority: PreparationPriority

    question: str = Field(min_length=1)

    purpose: str = Field(min_length=1)

    related_topics: list[str] = Field(
        default_factory=list,
    )

    evidence_ids: list[str] = Field(
        default_factory=list,
    )

    guidance: QuestionGuidance


# ---------------------------------------------------------
# Revision topics
# ---------------------------------------------------------

class RevisionTopic(InterviewModel):
    topic_id: str = Field(min_length=1)

    topic: str = Field(min_length=1)

    category: RevisionCategory

    priority: PreparationPriority

    reason: str = Field(min_length=1)

    concepts_to_review: list[str] = Field(
        min_length=1,
    )

    practice_tasks: list[str] = Field(
        min_length=1,
    )

    expected_outcome: str = Field(min_length=1)

    evidence_ids: list[str] = Field(
        default_factory=list,
    )

    related_question_ids: list[str] = Field(
        default_factory=list,
    )


# ---------------------------------------------------------
# Interview preparation summary
# ---------------------------------------------------------

class InterviewSummary(InterviewModel):
    total_questions: int = Field(ge=0)

    technical_questions: int = Field(ge=0)

    resume_based_questions: int = Field(ge=0)

    project_based_questions: int = Field(ge=0)

    role_specific_questions: int = Field(ge=0)

    hr_general_questions: int = Field(ge=0)

    total_revision_topics: int = Field(ge=0)

    high_priority_topics: int = Field(ge=0)

    medium_priority_topics: int = Field(ge=0)

    low_priority_topics: int = Field(ge=0)

    preparation_focus: list[str] = Field(
        default_factory=list,
    )


# ---------------------------------------------------------
# Interview preparation validation
# ---------------------------------------------------------

class InterviewValidation(InterviewModel):
    passed: bool

    checked_questions: int = Field(
        default=0,
        ge=0,
    )

    checked_revision_topics: int = Field(
        default=0,
        ge=0,
    )

    issues: list[str] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )


# ---------------------------------------------------------
# Complete interview preparation response
# ---------------------------------------------------------

class InterviewResponse(InterviewModel):
    candidate_id: str = Field(min_length=1)

    resume_id: str = Field(min_length=1)

    job_id: str = Field(min_length=1)

    job_title: str = Field(min_length=1)

    company: str = Field(min_length=1)

    difficulty: QuestionDifficulty

    generation_mode: GenerationMode

    summary: InterviewSummary

    questions: list[InterviewQuestion] = Field(
        min_length=1,
    )

    revision_topics: list[RevisionTopic] = Field(
        default_factory=list,
    )

    evidence: list[InterviewEvidence] = Field(
        default_factory=list,
    )

    validation: InterviewValidation

    limitations: list[str] = Field(
        default_factory=list,
    )
