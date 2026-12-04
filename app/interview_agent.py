
import logging

from app.interview_context import (
    build_interview_context,
)

from app.interview_question_generator import (
    generate_interview_questions,
)

from app.interview_guidance import (
    attach_question_guidance,
)

from app.interview_revision import (
    generate_revision_topics,
)

from app.interview_validator import (
    build_interview_summary,
    validate_interview_preparation,
)

from app.interview_ai import (
    request_interview_plan,
    apply_interview_plan,
)

from app.interview_schema import (
    InterviewRequest,
    InterviewResponse,
)


logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# Complete interview preparation agent
# ---------------------------------------------------------

def generate_interview_preparation(
    profile,
    extracted_data,
    job,
    difficulty="intermediate",
    question_count=15,
    use_ai=False,
    reference_year=None,
):
    """Generate a validated personalized preparation plan."""

    if not isinstance(profile, dict):
        raise ValueError(
            "Student profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Internship must be a dictionary."
        )

    # Validate request parameters before generation.
    request = InterviewRequest(
        candidate_id=profile.get("candidate_id"),
        resume_id=profile.get("resume_id"),
        job_id=job.get("job_id"),
        difficulty=difficulty,
        question_count=question_count,
        use_ai=use_ai,
    )

    # -----------------------------------------------------
    # 1. Build interview context
    # -----------------------------------------------------

    context = build_interview_context(
        profile,
        extracted_data,
        job,
        reference_year=reference_year,
    )

    evidence = context["evidence"]

    # -----------------------------------------------------
    # 2. Generate personalized questions
    # -----------------------------------------------------

    drafts = generate_interview_questions(
        context,
        difficulty=request.difficulty,
        question_count=request.question_count,
    )

    # -----------------------------------------------------
    # 3. Attach preparation guidance
    # -----------------------------------------------------

    questions = attach_question_guidance(
        drafts
    )

    # -----------------------------------------------------
    # 4. Generate personalized revision topics
    # -----------------------------------------------------

    revision_topics = generate_revision_topics(
        context,
        questions,
    )

    # -----------------------------------------------------
    # 5. Validate deterministic baseline
    # -----------------------------------------------------

    summary = build_interview_summary(
        questions,
        revision_topics,
    )

    validation = validate_interview_preparation(
        questions=questions,
        revision_topics=revision_topics,
        evidence=evidence,
        summary=summary,
        expected_question_count=request.question_count,
        expected_difficulty=request.difficulty,
    )

    if not validation.passed:
        raise ValueError(
            "Interview preparation validation failed: "
            + "; ".join(validation.issues)
        )

    generation_mode = "deterministic"

    limitations = list(dict.fromkeys(
        context.get("limitations", [])
    ))

    # -----------------------------------------------------
    # 6. Optional Gemini enhancement
    # -----------------------------------------------------

    if request.use_ai:
        try:
            plan = request_interview_plan(
                context,
                questions,
                revision_topics,
            )

            candidate_questions, candidate_topics = (
                apply_interview_plan(
                    questions,
                    revision_topics,
                    plan,
                )
            )

            candidate_summary = build_interview_summary(
                candidate_questions,
                candidate_topics,
            )

            candidate_validation = (
                validate_interview_preparation(
                    questions=candidate_questions,
                    revision_topics=candidate_topics,
                    evidence=evidence,
                    summary=candidate_summary,
                    expected_question_count=(
                        request.question_count
                    ),
                    expected_difficulty=request.difficulty,
                )
            )

            if not candidate_validation.passed:
                raise ValueError(
                    "AI-enhanced preparation failed validation."
                )

            questions = candidate_questions
            revision_topics = candidate_topics
            summary = candidate_summary
            validation = candidate_validation

            generation_mode = "hybrid"

        except Exception as exc:
            logger.warning(
                "Interview AI enhancement unavailable: %s",
                type(exc).__name__,
            )

            limitations.append(
                "AI preparation ordering was unavailable "
                "or invalid. The validated deterministic "
                "preparation plan was returned instead."
            )

    # -----------------------------------------------------
    # 7. Disclose preparation limitations
    # -----------------------------------------------------

    limitations.extend([
        "Generated questions are practice questions, "
        "not verified questions previously asked "
        "by the selected company.",

        "Preparation guidance is based on available "
        "resume evidence and internship requirements.",

        "Missing resume evidence does not necessarily "
        "mean the student lacks the corresponding skill.",

        "Difficulty levels are approximate, and some "
        "nontechnical questions share templates.",

        "Technical topics outside the curated question "
        "bank use general preparation templates.",

        "Students should use genuine examples and "
        "avoid presenting hypothetical work as completed.",

        "Internship requirements may be historical "
        "and should be verified before applying.",
    ])

    # -----------------------------------------------------
    # 8. Return validated response
    # -----------------------------------------------------

    return InterviewResponse(
        candidate_id=request.candidate_id,
        resume_id=request.resume_id,
        job_id=request.job_id,
        job_title=context["job_title"],
        company=context["company"],
        difficulty=request.difficulty,
        generation_mode=generation_mode,
        summary=summary,
        questions=questions,
        revision_topics=revision_topics,
        evidence=evidence,
        validation=validation,
        limitations=list(dict.fromkeys(limitations)),
    )
