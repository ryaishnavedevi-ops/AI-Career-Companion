from collections import Counter
from math import isclose
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


GapCategory = Literal[
    "critical_skill_gap",
    "partial_skill_evidence",
    "preferred_skill_gap",
    "experience_gap",
    "education_gap",
    "certification_gap",
    "project_evidence_gap",
    "qualification_gap",
    "eligibility_review",
]


SkillType = Literal[
    "technical",
    "soft",
    "certification",
    "mixed",
    "not_applicable",
    "unknown",
]


EvidenceStatus = Literal[
    "missing_evidence",
    "partial_evidence",
    "confirmed_mismatch",
    "unverified",
]


RequirementLevel = Literal[
    "required",
    "preferred",
    "responsibility",
    "unknown",
]


GapPriority = Literal[
    "critical",
    "high",
    "medium",
    "low",
]


GapComponent = Literal[
    "required_skills",
    "preferred_skills",
    "education",
    "experience",
    "projects",
    "certifications",
    "qualifications",
    "additional_eligibility",
]


RecommendationType = Literal[
    "learning",
    "practice",
    "project",
    "certification",
    "experience",
    "resume_evidence",
    "verification",
    "application_strategy",
]


class SkillGapRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    candidate_id: str = Field(
        min_length=1,
        max_length=100
    )

    resume_id: str = Field(
        min_length=1,
        max_length=100
    )

    job_id: str = Field(
        min_length=1,
        max_length=100
    )


class GapRecommendation(BaseModel):

    model_config = ConfigDict(extra="forbid")

    recommendation_type: RecommendationType

    title: str = Field(min_length=1)

    description: str = Field(min_length=1)

    action_steps: list[str] = Field(
        default_factory=list
    )

    expected_outcome: str = Field(min_length=1)

    completion_evidence: list[str] = Field(
        default_factory=list
    )


class SkillGapItem(BaseModel):

    model_config = ConfigDict(extra="forbid")

    gap_id: str = Field(min_length=1)

    category: GapCategory

    component: GapComponent

    skill_type: SkillType = "not_applicable"

    requirement: str = Field(min_length=1)

    requirement_level: RequirementLevel

    evidence_status: EvidenceStatus

    priority: GapPriority

    alternative_options: list[str] = Field(
        default_factory=list
    )

    matched_options: list[str] = Field(
        default_factory=list
    )

    job_evidence: list[str] = Field(
        default_factory=list
    )

    student_evidence: list[dict[str, Any]] = Field(
        default_factory=list
    )

    unresolved_constraints: list[str] = Field(
        default_factory=list
    )

    explanation: str = Field(min_length=1)

    role_importance: str = Field(min_length=1)

    recommendations: list[GapRecommendation] = Field(
        default_factory=list
    )


class SkillGapSummary(BaseModel):

    model_config = ConfigDict(extra="forbid")

    total_gaps: int = Field(ge=0)

    critical_priority_count: int = Field(ge=0)

    high_priority_count: int = Field(ge=0)

    medium_priority_count: int = Field(ge=0)

    low_priority_count: int = Field(ge=0)

    required_skill_requirements: int = Field(ge=0)

    matched_required_skill_requirements: int = Field(
        ge=0
    )

    preferred_skill_requirements: int = Field(ge=0)

    matched_preferred_skill_requirements: int = Field(
        ge=0
    )

    required_skill_match_ratio: float | None = Field(
        default=None,
        ge=0,
        le=1
    )

    preferred_skill_match_ratio: float | None = Field(
        default=None,
        ge=0,
        le=1
    )

    mandatory_eligibility_mismatch: bool = False

    eligibility_review_required: bool = False

    gap_counts_by_category: dict[
        GapCategory, int
    ] = Field(default_factory=dict)

    gap_counts_by_evidence_status: dict[
        EvidenceStatus, int
    ] = Field(default_factory=dict)


    @model_validator(mode="after")
    def validate_summary_consistency(self):

        priority_total = (
            self.critical_priority_count
            + self.high_priority_count
            + self.medium_priority_count
            + self.low_priority_count
        )

        if priority_total != self.total_gaps:
            raise ValueError(
                "Priority counts must equal total gaps."
            )

        for label, total, matched, ratio in [
            (
                "required",
                self.required_skill_requirements,
                self.matched_required_skill_requirements,
                self.required_skill_match_ratio,
            ),
            (
                "preferred",
                self.preferred_skill_requirements,
                self.matched_preferred_skill_requirements,
                self.preferred_skill_match_ratio,
            ),
        ]:

            if matched > total:
                raise ValueError(
                    f"Matched {label} requirements "
                    "cannot exceed total requirements."
                )

            if total == 0:

                if ratio is not None:
                    raise ValueError(
                        f"{label.capitalize()} skill ratio "
                        "must be None when no requirements exist."
                    )

            else:

                expected_ratio = matched / total

                if ratio is None or not isclose(
                    ratio,
                    expected_ratio,
                    rel_tol=1e-9,
                    abs_tol=1e-9,
                ):
                    raise ValueError(
                        f"Inconsistent {label} skill match ratio."
                    )

        for label, counts in [
            (
                "category",
                self.gap_counts_by_category,
            ),
            (
                "evidence status",
                self.gap_counts_by_evidence_status,
            ),
        ]:

            if any(
                count < 0
                for count in counts.values()
            ):
                raise ValueError(
                    f"Negative {label} counts are invalid."
                )

            if sum(counts.values()) != self.total_gaps:
                raise ValueError(
                    f"Gap counts by {label} "
                    "must equal total gaps."
                )

        if (
            self.mandatory_eligibility_mismatch
            and not self.eligibility_review_required
        ):
            raise ValueError(
                "Mandatory eligibility mismatch "
                "requires eligibility review."
            )

        return self


class SkillGapResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    candidate_id: str

    resume_id: str

    job_id: str

    job_title: str

    company: str

    domain: str | None = None

    reference_year: int = Field(
        ge=1900,
        le=2200
    )

    summary: SkillGapSummary

    gaps: list[SkillGapItem] = Field(
        default_factory=list
    )

    strengths: list[str] = Field(
        default_factory=list
    )

    requirement_adjustments: list[
        dict[str, Any]
    ] = Field(default_factory=list)

    component_statuses: dict[str, str] = Field(
        default_factory=dict
    )

    analysis_limitations: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_report_consistency(self):

        if len(self.gaps) != self.summary.total_gaps:
            raise ValueError(
                "Actual gap count does not match summary."
            )

        gap_ids = [
            gap.gap_id
            for gap in self.gaps
        ]

        if len(gap_ids) != len(set(gap_ids)):
            raise ValueError(
                "Duplicate gap IDs are not allowed."
            )

        priorities = Counter(
            gap.priority
            for gap in self.gaps
        )

        for priority in [
            "critical",
            "high",
            "medium",
            "low",
        ]:

            expected = getattr(
                self.summary,
                f"{priority}_priority_count"
            )

            if priorities[priority] != expected:
                raise ValueError(
                    f"Inconsistent {priority} priority count."
                )

        categories = Counter(
            gap.category
            for gap in self.gaps
        )

        statuses = Counter(
            gap.evidence_status
            for gap in self.gaps
        )

        if categories != Counter(
            self.summary.gap_counts_by_category
        ):
            raise ValueError(
                "Gap category counts do not match report."
            )

        if statuses != Counter(
            self.summary.gap_counts_by_evidence_status
        ):
            raise ValueError(
                "Evidence status counts do not match report."
            )

        return self

