"""Validated request/response contracts for the local application tracker."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ApplicationStatus = Literal[
    "saved", "planning", "applied", "under_review", "shortlisted",
    "interview_scheduled", "interview_completed", "offer_received", "rejected", "withdrawn",
]
InterviewStatus = Literal["none", "scheduled", "completed", "cancelled"]
CLOSED_STATUSES = frozenset({"offer_received", "rejected", "withdrawn"})
PENDING_STATUSES = frozenset({"saved", "planning"})


class TrackerModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TrackerCreate(TrackerModel):
    job_id: str | None = Field(default=None, min_length=1, max_length=100)
    company: str | None = Field(default=None, min_length=1, max_length=255)
    job_title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str = Field(default="", max_length=30000)
    deadline: date | None = None
    notes: str = Field(default="", max_length=10000)

    @model_validator(mode="after")
    def check_source(self):
        if self.job_id and (self.company is not None or self.job_title is not None or self.description):
            raise ValueError("Catalog applications use the original job details.")
        if not self.job_id and (not self.company or not self.job_title):
            raise ValueError("Manual applications require a company and job title.")
        return self


class TrackerUpdate(TrackerModel):
    status: ApplicationStatus | None = None
    application_date: date | None = None
    deadline: date | None = None
    interview_date: date | None = None
    interview_status: InterviewStatus | None = None
    interview_outcome: str | None = Field(default=None, max_length=10000)
    follow_up_date: date | None = None
    notes: str | None = Field(default=None, max_length=10000)
    company: str | None = Field(default=None, min_length=1, max_length=255)
    job_title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=30000)

    @model_validator(mode="after")
    def check_fields(self):
        for key in ("status", "interview_status", "interview_outcome", "notes", "company", "job_title", "description"):
            if key in self.model_fields_set and getattr(self, key) is None:
                raise ValueError(f"{key} cannot be null.")
        if not self.model_fields_set:
            raise ValueError("Provide at least one change.")
        return self


class MaterialSave(TrackerModel):
    resume_id: str = Field(min_length=1, max_length=100)
    tailored_resume: str = Field(min_length=1, max_length=100000)
    cover_letter: str = Field(min_length=1, max_length=100000)
    # These are student-provided or reviewed copies, not new validated claims.


class TrackerResponse(TrackerModel):
    model_config = ConfigDict(from_attributes=True)
    application_id: str
    candidate_id: str
    job_id: str | None
    company: str
    job_title: str
    description: str
    source_url: str | None
    status: ApplicationStatus
    application_date: date | None
    deadline: date | None
    interview_date: date | None
    interview_status: InterviewStatus
    interview_outcome: str
    follow_up_date: date | None
    notes: str
    material_resume_id: str | None
    tailored_resume: str | None
    cover_letter: str | None
    materials_saved_at: datetime | None
    created_at: datetime
    updated_at: datetime


class Reminder(TrackerModel):
    application_id: str
    company: str
    job_title: str
    kind: Literal["deadline", "interview", "follow_up", "pending_application"]
    due_date: date | None
    overdue: bool


class TrackerDashboard(TrackerModel):
    total: int
    active: int
    completed: int
    upcoming_deadlines: int
    overdue_deadlines: int
    interviews_scheduled: int
    offers_received: int
    rejected: int
    pending_applications: int
    reminders: list[Reminder]
    as_of: date
    horizon_days: int
