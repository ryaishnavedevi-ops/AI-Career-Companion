
import logging

from app.application_schema import (
    ApplicationResponse,
    CandidateContact,
)

from app.application_evidence import (
    select_application_evidence,
    normalize_text,
)

from app.resume_customizer import (
    generate_tailored_resume,
    get_target_role,
)

from app.cover_letter_generator import (
    generate_cover_letter,
    get_company_name,
    VALID_TONES,
)

from app.application_validator import (
    validate_application_materials,
)


logger = logging.getLogger(__name__)


def generate_application_materials(
    profile,
    extracted_data,
    job,
    contact,
    tone="professional",
    use_ai=True,
):
    if not isinstance(contact, CandidateContact):
        raise ValueError(
            "Invalid candidate contact."
        )

    if tone not in VALID_TONES:
        raise ValueError(
            "Unsupported application tone."
        )

    if type(use_ai) is not bool:
        raise ValueError(
            "use_ai must be a boolean."
        )

    role = get_target_role(job)
    company = get_company_name(job)

    evidence_report = (
        select_application_evidence(
            profile,
            extracted_data,
            job,
        )
    )

    source_positions = {}

    for section, values in extracted_data.items():
        if isinstance(values, list):
            for index, value in enumerate(values):
                key = (
                    section,
                    normalize_text(value).casefold(),
                )

                source_positions.setdefault(
                    key,
                    index,
                )

    evidence_report.evidence.sort(
        key=lambda item: (
            item.section,
            source_positions.get(
                (
                    item.section,
                    normalize_text(item.text).casefold(),
                ),
                0,
            ),
        )
    )

    evidence_report.evidence.sort(
        key=lambda item: (
            -item.relevance_score
            if item.section == "skills"
            else 0
        )
    )

    resume = generate_tailored_resume(
        contact,
        evidence_report,
        job,
    )

    cover_letter = generate_cover_letter(
        contact,
        evidence_report,
        job,
        tone=tone,
    )

    validation = validate_application_materials(
        resume,
        cover_letter,
        evidence_report,
        job,
        tone=tone,
        expected_contact=contact,
    )

    if not validation.passed:
        raise ValueError(
            "Deterministic application validation failed: "
            + "; ".join(validation.issues)
        )

    generation_mode = "deterministic"

    limitations = list(
        evidence_report.limitations
    )

    if use_ai:
        try:
            from app.application_ai import (
                customize_application_with_ai,
            )

            ai_resume, ai_letter = (
                customize_application_with_ai(
                    resume,
                    cover_letter,
                    evidence_report,
                    job,
                    tone,
                )
            )

            ai_validation = (
                validate_application_materials(
                    ai_resume,
                    ai_letter,
                    evidence_report,
                    job,
                    tone=tone,
                    expected_contact=contact,
                )
            )

            if not ai_validation.passed:
                raise ValueError(
                    "AI customization failed validation."
                )

            resume = ai_resume
            cover_letter = ai_letter
            validation = ai_validation

            generation_mode = "hybrid"

        except Exception as exc:
            logger.warning(
                "AI application customization "
                "unavailable or rejected: %s",
                type(exc).__name__,
            )

            limitations.append(
                "AI-assisted customization was "
                "unavailable or rejected. "
                "Validated deterministic materials "
                "were returned instead."
            )

    limitations.extend([
        "Resume wording changes are restricted "
        "to approved transformations.",

        "Cover letter content is generated from "
        "controlled templates and documented evidence.",

        "Keyword support does not establish "
        "independent skill proficiency.",

        "Extracted resume information may be "
        "incomplete or inaccurate.",

        "The tailored resume is a plain-text version, "
        "not a reproduction of the original layout.",

        "Historical internship postings may "
        "no longer represent active vacancies.",

        "Students must review and refine generated "
        "materials before submitting applications.",
    ])

    return ApplicationResponse(
        candidate_id=evidence_report.candidate_id,
        resume_id=evidence_report.resume_id,
        job_id=evidence_report.job_id,
        job_title=role,
        company=company,
        generation_mode=generation_mode,
        evidence_report=evidence_report,
        tailored_resume=resume,
        cover_letter=cover_letter,
        validation=validation,
        limitations=list(
            dict.fromkeys(limitations)
        ),
        review_required=True,
    )
