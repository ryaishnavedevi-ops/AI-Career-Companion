from app.internship_integrity import InternshipIntegrityError

from ..resume_evidence_normalizer import normalize_resume_evidence

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db

from ..models import (
    Candidate,
    Resume,
    ResumeExtraction,
)

from ..student_profile_builder import (
    load_student_profile,
)

from ..interview_schema import (
    InterviewRequest,
    InterviewResponse,
)

from ..interview_agent import (
    generate_interview_preparation,
)

from .skill_gap import (
    load_selected_internship,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/interviews",
    tags=["Interview Preparation"],
)


@router.post(
    "/generate",
    response_model=InterviewResponse,
)
def generate_internship_interview(
    request: InterviewRequest,
    db: Session = Depends(get_db),
):
    """
    Generate personalized interview questions,
    answer guidance and revision topics for a
    selected internship.
    """

    # -----------------------------------------------------
    # 1. Validate student
    # -----------------------------------------------------

    candidate = db.get(
        Candidate,
        request.candidate_id,
    )

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found",
        )

    # -----------------------------------------------------
    # 2. Validate resume
    # -----------------------------------------------------

    resume = db.get(
        Resume,
        request.resume_id,
    )

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found",
        )

    if resume.candidate_id != request.candidate_id:
        raise HTTPException(
            status_code=403,
            detail="Resume does not belong to this student",
        )

    if resume.parsing_status != "completed":
        raise HTTPException(
            status_code=409,
            detail=(
                "Resume must be processed before "
                "generating interview preparation"
            ),
        )

    # -----------------------------------------------------
    # 3. Load extracted resume data
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # 4. Load structured student profile
    # -----------------------------------------------------

    try:
        profile = load_student_profile(
            db,
            request.candidate_id,
            request.resume_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    # -----------------------------------------------------
    # 5. Load selected internship
    # -----------------------------------------------------

    try:
        job = load_selected_internship(
            request.job_id
        )

    except InternshipIntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    except (OSError, ValueError) as exc:
        logger.exception(
            "Unable to load internship dataset"
        )

        raise HTTPException(
            status_code=503,
            detail="Internship dataset is unavailable",
        ) from exc

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Internship not found",
        )

    # -----------------------------------------------------
    # 6. Generate interview preparation
    # -----------------------------------------------------

    try:
        result = generate_interview_preparation(
            profile=profile,
            extracted_data=normalize_resume_evidence(extraction.extracted_data),
            job=job,
            difficulty=request.difficulty,
            question_count=request.question_count,
            use_ai=request.use_ai,
        )

    except Exception as exc:
        logger.exception(
            "Interview preparation generation failed"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to generate interview "
                "preparation at this time"
            ),
        ) from exc

    # -----------------------------------------------------
    # 7. Return validated response
    # -----------------------------------------------------

    return result
