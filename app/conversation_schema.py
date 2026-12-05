from datetime import datetime, timezone
from typing import Literal, Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

Identifier = Annotated[str, Field(min_length=1, max_length=100)]
IntentName = Literal[
    'recommend_internships', 'explain_match', 'analyze_skill_gap',
    'improvement_plan', 'customize_resume', 'generate_cover_letter',
    'prepare_interview', 'job_information', 'compare_internships',
    'career_advice', 'general_conversation', 'clarification',
]
ToolName = Literal['recommendations', 'matching', 'skill_gap', 'application', 'interview', 'retrieval']


def utc_now():
    return datetime.now(timezone.utc)


class ConversationModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True, validate_assignment=True)


class ConversationRequest(ConversationModel):
    candidate_id: Identifier
    resume_id: Identifier
    conversation_id: UUID | None = None
    message: str = Field(min_length=1, max_length=4000)
    use_ai: bool = False


class ConversationMessage(ConversationModel):
    role: Literal['user', 'assistant']
    content: str = Field(min_length=1, max_length=24000)
    created_at: datetime = Field(default_factory=utc_now)


class InternshipReference(ConversationModel):
    job_id: Identifier
    job_title: str = Field(min_length=1, max_length=500)
    company: str = Field(min_length=1, max_length=500)


class ConversationIntent(ConversationModel):
    name: IntentName
    job_ids: list[Identifier] = Field(default_factory=list, max_length=20)
    clarification: str | None = Field(default=None, max_length=2000)


class ConversationEvidence(ConversationModel):
    evidence_id: Identifier
    source: Literal['student_profile', 'resume', 'internship', 'agent_result']
    text: str = Field(min_length=1, max_length=8000)
    job_id: Identifier | None = None


class ConversationToolResult(ConversationModel):
    tool: ToolName
    status: Literal['success', 'error']
    job_ids: list[Identifier] = Field(default_factory=list, max_length=20)
    data: dict[str, JsonValue] = Field(default_factory=dict)
    error: str | None = Field(default=None, max_length=2000)

    @model_validator(mode='after')
    def check_status(self):
        if self.status == 'error' and not self.error:
            raise ValueError('Failed tool requires an error message')
        if self.status == 'success' and self.error is not None:
            raise ValueError('Successful tool cannot have an error')
        return self


class ConversationContext(ConversationModel):
    conversation_id: UUID
    candidate_id: Identifier
    resume_id: Identifier
    messages: list[ConversationMessage] = Field(default_factory=list, max_length=40)
    recommended_internships: list[InternshipReference] = Field(default_factory=list, max_length=20)
    discussed_internships: list[InternshipReference] = Field(default_factory=list, max_length=100)
    active_job_id: Identifier | None = None
    preferences: dict[str, str] = Field(default_factory=dict, max_length=20)
    recent_results: list[ConversationToolResult] = Field(default_factory=list, max_length=5)
    revision: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @model_validator(mode='after')
    def check_references(self):
        for refs in (self.recommended_internships, self.discussed_internships):
            if len({ref.job_id for ref in refs}) != len(refs):
                raise ValueError('Duplicate internship references')
        known = {ref.job_id for ref in self.recommended_internships + self.discussed_internships}
        if self.active_job_id is not None and self.active_job_id not in known:
            raise ValueError('Active internship must be known')
        return self


class ConversationResponse(ConversationModel):
    conversation_id: UUID
    candidate_id: Identifier
    resume_id: Identifier
    answer: str = Field(min_length=1, max_length=24000)
    intents: list[ConversationIntent] = Field(min_length=1, max_length=8)
    tool_results: list[ConversationToolResult] = Field(default_factory=list, max_length=20)
    evidence: list[ConversationEvidence] = Field(default_factory=list, max_length=100)
    recommended_internships: list[InternshipReference] = Field(default_factory=list, max_length=20)
    active_job_id: Identifier | None = None
    generation_mode: Literal['deterministic', 'hybrid'] = 'deterministic'
    limitations: list[str] = Field(default_factory=list)
