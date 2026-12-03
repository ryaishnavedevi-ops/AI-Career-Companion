from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


EvidenceSection = Literal[
    "skills",
    "education",
    "experience",
    "projects",
    "certifications",
    "awards",
    "languages",
    "professional_summary",
]

GenerationMode = Literal[
    "deterministic",
    "hybrid",
]

ApplicationTone = Literal[
    "professional",
    "concise",
    "enthusiastic",
]


class ApplicationModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class ApplicationRequest(ApplicationModel):
    candidate_id: str = Field(min_length=1, max_length=100)
    resume_id: str = Field(min_length=1, max_length=100)
    job_id: str = Field(min_length=1, max_length=100)

    tone: ApplicationTone = "professional"
    use_ai: bool = True


class ApplicationEvidence(ApplicationModel):
    evidence_id: str = Field(min_length=1)
    section: EvidenceSection

    text: str = Field(min_length=1)

    matched_required_skills: list[str] = Field(
        default_factory=list
    )

    matched_preferred_skills: list[str] = Field(
        default_factory=list
    )

    relevance_score: int = Field(default=0, ge=0)


class ApplicationKeyword(ApplicationModel):
    keyword: str = Field(min_length=1)

    requirement_level: Literal[
        "required",
        "preferred",
    ]

    supported: bool

    evidence_ids: list[str] = Field(
        default_factory=list
    )


class ApplicationEvidenceReport(ApplicationModel):
    candidate_id: str
    resume_id: str
    job_id: str

    evidence: list[ApplicationEvidence] = Field(
        default_factory=list
    )

    keywords: list[ApplicationKeyword] = Field(
        default_factory=list
    )

    supported_keywords: list[str] = Field(
        default_factory=list
    )

    unsupported_keywords: list[str] = Field(
        default_factory=list
    )

    limitations: list[str] = Field(
        default_factory=list
    )


class CandidateContact(ApplicationModel):
    full_name: str = Field(min_length=1)
    email: str | None = None
    phone: str | None = None
    location: str | None = None


class TailoredBullet(ApplicationModel):
    original_text: str = Field(min_length=1)
    suggested_text: str = Field(min_length=1)

    evidence_ids: list[str] = Field(
        min_length=1
    )

    improvement_reason: str = Field(min_length=1)


class TailoredResumeSection(ApplicationModel):
    section: EvidenceSection
    heading: str = Field(min_length=1)

    bullets: list[TailoredBullet] = Field(
        default_factory=list
    )


class TailoredResume(ApplicationModel):
    contact: CandidateContact

    target_role: str = Field(min_length=1)

    sections: list[TailoredResumeSection] = Field(
        default_factory=list
    )

    plain_text: str = Field(min_length=1)


class CoverLetterParagraph(ApplicationModel):
    text: str = Field(min_length=1)

    evidence_ids: list[str] = Field(
        default_factory=list
    )


class TailoredCoverLetter(ApplicationModel):
    subject: str = Field(min_length=1)
    salutation: str = Field(min_length=1)

    paragraphs: list[CoverLetterParagraph] = Field(
        min_length=1
    )

    closing: str = Field(min_length=1)
    plain_text: str = Field(min_length=1)


class ApplicationValidation(ApplicationModel):
    passed: bool

    checked_claims: int = Field(default=0, ge=0)

    issues: list[str] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )


class ApplicationResponse(ApplicationModel):
    candidate_id: str
    resume_id: str
    job_id: str

    job_title: str
    company: str

    generation_mode: GenerationMode

    evidence_report: ApplicationEvidenceReport

    tailored_resume: TailoredResume
    cover_letter: TailoredCoverLetter

    validation: ApplicationValidation

    limitations: list[str] = Field(
        default_factory=list
    )

    review_required: bool = True