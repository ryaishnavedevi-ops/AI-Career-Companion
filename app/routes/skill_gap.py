from app.internship_integrity import require_clean, InternshipIntegrityError
from app.internship_normalizer import normalize_internship
import logging
import json

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db

from ..models import (
    Candidate,
    Resume,
    ResumeExtraction,
)

from ..student_profile_builder import load_student_profile

from ..skill_gap_schema import (
    SkillGapRequest,
    SkillGapResponse,
)

from ..skill_gap_agent import analyze_skill_gaps


logger = logging.getLogger(__name__)


BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = BASE_DIR / "data" / "internships.json"


router = APIRouter(
    prefix="/skill-gap",
    tags=["Skill Gap Analysis"],
)


def load_selected_internship(job_id):
    """Retrieve a selected internship from the local dataset."""

    with DATASET_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:

        jobs = json.load(file)

    if not isinstance(jobs, list):
        raise ValueError(
            "Internship dataset must contain a list."
        )

    matches = [
        job
        for job in jobs
        if isinstance(job, dict)
        and str(job.get("job_id", "")) == job_id
    ]

    if len(matches) > 1:
        raise ValueError(
            "Duplicate internship identifiers found."
        )

    if matches:
        require_clean(matches[0])
    return normalize_internship(matches[0]) if matches else None


@router.post(
    "/analyze",
    response_model=SkillGapResponse,
)
def analyze_internship_skill_gap(
    request: SkillGapRequest,
    db: Session = Depends(get_db),
):

    # Validate student existence

    candidate = db.get(
        Candidate,
        request.candidate_id,
    )

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found",
        )

    # Validate resume existence

    resume = db.get(
        Resume,
        request.resume_id,
    )

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found",
        )

    # Validate resume ownership

    if resume.candidate_id != request.candidate_id:
        raise HTTPException(
            status_code=403,
            detail="Resume does not belong to this student",
        )

    # Ensure resume processing is complete

    if resume.parsing_status != "completed":
        raise HTTPException(
            status_code=409,
            detail=(
                "Resume must be processed before "
                "performing skill gap analysis"
            ),
        )

    # Verify extracted resume data

    extraction = (
        db.query(ResumeExtraction)
        .filter(
            ResumeExtraction.resume_id
            == request.resume_id
        )
        .first()
    )

    if extraction is None:
        raise HTTPException(
            status_code=409,
            detail="No extracted resume data found",
        )

    # Build structured student profile

    try:

        profile = load_student_profile(
            db,
            request.candidate_id,
            request.resume_id,
        )

    except ValueError:

        logger.exception(
            "Student profile construction failed"
        )

        raise HTTPException(
            status_code=422,
            detail=(
                "Unable to construct a valid student "
                "profile from the extracted resume"
            ),
        )

    # Retrieve the selected internship

    try:

        job = load_selected_internship(
            request.job_id
        )

    except InternshipIntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    except (OSError, ValueError):

        logger.exception(
            "Internship dataset loading failed"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Internship dataset is currently "
                "unavailable"
            ),
        )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Internship not found",
        )

    # Execute Skill Gap Analysis Agent

    try:

        report = analyze_skill_gaps(
            profile,
            job,
        )

    except Exception:

        logger.exception(
            "Skill gap analysis failed"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Skill gap analysis service is "
                "currently unavailable. "
                "Please try again later."
            ),
        )

    return report