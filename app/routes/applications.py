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

from ..application_schema import (
    ApplicationRequest,
    ApplicationResponse,
    CandidateContact,
)

from ..application_agent import (
    generate_application_materials,
)

from .skill_gap import (
    load_selected_internship,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/applications",
    tags=["Application Customization"],
)


@router.post(
    "/generate",
    response_model=ApplicationResponse,
)
def generate_internship_application(
    request: ApplicationRequest,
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
                "generating application materials"
            ),
        )

    # Retrieve original extracted resume data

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

    # Build student profile and contact information

    try:
        profile = load_student_profile(
            db,
            request.candidate_id,
            request.resume_id,
        )

        contact = CandidateContact(
            full_name=candidate.full_name,
            email=candidate.email,
            phone=candidate.phone,
            location=candidate.location,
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

    # Generate customized application materials

    try:
        result = generate_application_materials(
            profile=profile,
            extracted_data=normalize_resume_evidence(extraction.extracted_data),
            job=job,
            contact=contact,
            tone=request.tone,
            use_ai=request.use_ai,
        )

    except ValueError:
        logger.warning(
            "Application generation validation failed"
        )

        raise HTTPException(
            status_code=422,
            detail=(
                "Unable to generate valid application "
                "materials from the available evidence"
            ),
        )

    except Exception:
        logger.exception(
            "Application customization failed"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Application customization service "
                "is currently unavailable. "
                "Please try again later."
            ),
        )

    return result
