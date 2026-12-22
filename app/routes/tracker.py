"""Candidate-scoped tracking API. Candidate IDs are not authentication tokens.

For the existing local single-user prototype only; production needs authenticated
identity and authorization on each route.
"""
from datetime import date
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..internship_integrity import InternshipIntegrityError
from ..models import Candidate, Resume, TrackedApplication, current_time
from ..tracker_schema import (
    ApplicationStatus, CLOSED_STATUSES, MaterialSave, TrackerCreate, TrackerDashboard,
    TrackerResponse, TrackerUpdate,
)
from ..tracker_service import apply_changes, build_dashboard
from .skill_gap import load_selected_internship

router = APIRouter(prefix="/tracker/{candidate_id}", tags=["Application Tracker"])


def require_candidate(db, candidate_id):
    if db.get(Candidate, candidate_id) is None:
        raise HTTPException(404, "Student not found")


def owned_application(db, candidate_id, application_id):
    require_candidate(db, candidate_id)
    row = db.query(TrackedApplication).filter_by(
        candidate_id=candidate_id, application_id=application_id
    ).first()
    if row is None:
        raise HTTPException(404, "Tracked application not found")
    return row


def safe_url(value):
    if not isinstance(value, str):
        return None
    # Some historical records contain Markdown-formatted source URLs.
    if value.startswith("[") and "](" in value and value.endswith(")"):
        value = value.split("](", 1)[1][:-1]
    try:
        url = urlsplit(value)
        return value if url.scheme in {"http", "https"} and url.netloc else None
    except ValueError:
        return None


def verified_job(job_id):
    try:
        job = load_selected_internship(job_id)
    except InternshipIntegrityError as exc:
        raise HTTPException(409, str(exc)) from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(503, "Internship catalog is unavailable") from exc
    if job is None:
        raise HTTPException(404, "Internship not found")
    return job


@router.post("/applications", response_model=TrackerResponse, status_code=201)
def create_application(candidate_id: str, request: TrackerCreate, response: Response,
                       db: Session = Depends(get_db)):
    require_candidate(db, candidate_id)
    values = request.model_dump()
    if request.job_id:
        job = verified_job(request.job_id)
        existing = db.query(TrackedApplication).filter_by(
            candidate_id=candidate_id, job_id=request.job_id
        ).first()
        if existing:
            response.status_code = 200
            return existing
        values.update(company=job["company"], job_title=job["job_title"],
                      description=str(job.get("job_description") or ""),
                      source_url=safe_url(job.get("source_url")))
    row = TrackedApplication(candidate_id=candidate_id, **values)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = db.query(TrackedApplication).filter_by(
            candidate_id=candidate_id, job_id=request.job_id
        ).first() if request.job_id else None
        if existing:
            response.status_code = 200
            return existing
        raise HTTPException(409, "Could not save the application") from exc
    db.refresh(row)
    return row


@router.get("/applications", response_model=list[TrackerResponse])
def list_applications(candidate_id: str, search: str = Query("", max_length=255),
                      status: ApplicationStatus | None = None,
                      activity: str = Query("all", pattern="^(all|active|completed)$"),
                      deadline_from: date | None = None, deadline_to: date | None = None,
                      applied_from: date | None = None, applied_to: date | None = None,
                      db: Session = Depends(get_db)):
    require_candidate(db, candidate_id)
    if ((deadline_from and deadline_to and deadline_from > deadline_to)
            or (applied_from and applied_to and applied_from > applied_to)):
        raise HTTPException(422, "Date range start must not exceed end")
    query = db.query(TrackedApplication).filter_by(candidate_id=candidate_id)
    if status:
        query = query.filter(TrackedApplication.status == status)
    if activity == "active":
        query = query.filter(~TrackedApplication.status.in_(CLOSED_STATUSES))
    elif activity == "completed":
        query = query.filter(TrackedApplication.status.in_(CLOSED_STATUSES))
    for attr, low, high in ((TrackedApplication.deadline, deadline_from, deadline_to),
                            (TrackedApplication.application_date, applied_from, applied_to)):
        if low:
            query = query.filter(attr >= low)
        if high:
            query = query.filter(attr <= high)
    rows = query.order_by(TrackedApplication.updated_at.desc(), TrackedApplication.application_id).all()
    term = search.strip().casefold()
    return [row for row in rows if not term or term in row.company.casefold() or term in row.job_title.casefold()]


@router.get("/dashboard", response_model=TrackerDashboard)
def dashboard(candidate_id: str, as_of: date | None = None,
              horizon_days: int = Query(7, ge=1, le=90), db: Session = Depends(get_db)):
    require_candidate(db, candidate_id)
    rows = db.query(TrackedApplication).filter_by(candidate_id=candidate_id).all()
    return build_dashboard(rows, as_of or date.today(), horizon_days)


@router.get("/applications/{application_id}", response_model=TrackerResponse)
def get_application(candidate_id: str, application_id: str, db: Session = Depends(get_db)):
    return owned_application(db, candidate_id, application_id)


@router.patch("/applications/{application_id}", response_model=TrackerResponse)
def update_application(candidate_id: str, application_id: str, request: TrackerUpdate,
                       db: Session = Depends(get_db)):
    row = owned_application(db, candidate_id, application_id)
    changes = request.model_dump(exclude_unset=True)
    if row.job_id and changes.keys() & {"company", "job_title", "description"}:
        raise HTTPException(422, "Catalog job details cannot be changed")
    try:
        apply_changes(row, changes, date.today())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    db.commit()
    db.refresh(row)
    return row


@router.put("/applications/{application_id}/materials", response_model=TrackerResponse)
def save_materials(candidate_id: str, application_id: str, request: MaterialSave,
                   db: Session = Depends(get_db)):
    row = owned_application(db, candidate_id, application_id)
    resume = db.get(Resume, request.resume_id)
    if resume is None or resume.candidate_id != candidate_id:
        raise HTTPException(404, "Resume not found for this student")
    if resume.parsing_status != "completed":
        raise HTTPException(409, "Resume must be processed before attaching materials")
    if row.job_id:
        verified_job(row.job_id)
    row.material_resume_id = request.resume_id
    row.tailored_resume = request.tailored_resume
    row.cover_letter = request.cover_letter
    row.materials_saved_at = current_time()
    db.commit()
    db.refresh(row)
    return row


@router.delete("/applications/{application_id}", status_code=204)
def delete_application(candidate_id: str, application_id: str, db: Session = Depends(get_db)):
    row = owned_application(db, candidate_id, application_id)
    db.delete(row)
    db.commit()
    return Response(status_code=204)
