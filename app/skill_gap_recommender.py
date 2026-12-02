from copy import deepcopy

from app.skill_gap_schema import (
    GapRecommendation,
    SkillGapItem,
)

from app.skill_gap_classifier import (
    normalize_text,
    unique_texts,
)


def create_recommendation(
    *,
    recommendation_type,
    title,
    description,
    action_steps,
    expected_outcome,
    completion_evidence,
):
    """Construct a validated improvement recommendation."""

    for name, value in (
        ("title", title),
        ("description", description),
        ("expected_outcome", expected_outcome),
    ):

        if not normalize_text(value):
            raise ValueError(
                f"{name} must be a non-empty string."
            )

    for name, values in (
        ("action_steps", action_steps),
        ("completion_evidence", completion_evidence),
    ):

        if not isinstance(values, list):
            raise ValueError(
                f"{name} must be a list."
            )

        if any(
            not normalize_text(value)
            for value in values
        ):
            raise ValueError(
                f"{name} must contain non-empty strings."
            )

        if not values:
            raise ValueError(
                f"{name} must not be empty."
            )

    return GapRecommendation(
        recommendation_type=recommendation_type,
        title=normalize_text(title),
        description=normalize_text(description),
        action_steps=unique_texts(action_steps),
        expected_outcome=normalize_text(
            expected_outcome
        ),
        completion_evidence=unique_texts(
            completion_evidence
        ),
    )


def get_recommendation_role(job):
    """Resolve the selected internship title."""

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

    return (
        normalize_text(job.get("job_title"))
        or normalize_text(job.get("title"))
        or "the selected internship"
    )


def get_recommendation_context(gap, profile, job):
    """Prepare evidence-aware recommendation context."""

    if not isinstance(gap, SkillGapItem):
        raise ValueError(
            "Gap must be a SkillGapItem."
        )

    if not isinstance(profile, dict):
        raise ValueError(
            "Profile must be a dictionary."
        )

    role = get_recommendation_role(job)

    return {
        "gap_id": gap.gap_id,
        "category": gap.category,
        "component": gap.component,
        "skill_type": gap.skill_type,
        "requirement": gap.requirement,
        "requirement_level": gap.requirement_level,
        "evidence_status": gap.evidence_status,
        "priority": gap.priority,
        "role": role,
        "domain": normalize_text(
            job.get("domain")
        ),
        "alternative_options": deepcopy(
            gap.alternative_options
        ),
        "matched_options": deepcopy(
            gap.matched_options
        ),
        "student_evidence": deepcopy(
            gap.student_evidence
        ),
        "job_evidence": deepcopy(
            gap.job_evidence
        ),
        "unresolved_constraints": deepcopy(
            gap.unresolved_constraints
        ),
        "student_skills": unique_texts(
            profile.get("skills", [])
        ),
        "role_importance": gap.role_importance,
    }
    
def generate_skill_recommendations(context):
    """Generate evidence-aware skill improvement recommendations."""

    requirement = context["requirement"]
    role = context["role"]
    skill_type = context["skill_type"]
    evidence_status = context["evidence_status"]

    options = context["alternative_options"]
    matched_options = context["matched_options"]

    if context["component"] not in {
        "required_skills",
        "preferred_skills",
    }:
        raise ValueError(
            "Expected a skill-related recommendation context."
        )

    if skill_type == "certification":
        raise ValueError(
            "Credential gaps require specialized recommendations."
        )

    if evidence_status == "confirmed_mismatch":
        raise ValueError(
            "Confirmed mismatches require specialized guidance."
        )

    recommendations = []

    if options:

        recommendations.append(
            create_recommendation(
                recommendation_type="verification",
                title="Choose an acceptable skill pathway",
                description=(
                    f"The {role} requirement accepts alternative "
                    "skills. Focus on one suitable option rather "
                    "than assuming every option is mandatory."
                ),
                action_steps=[
                    "Review the accepted options: "
                    + ", ".join(options),
                    (
                        "Review existing evidence for: "
                        + ", ".join(matched_options)
                        if matched_options
                        else "Identify the option closest to your "
                             "current knowledge and career goals."
                    ),
                    "Confirm the expected proficiency level.",
                    "Develop or document evidence for the "
                    "selected option.",
                ],
                expected_outcome=(
                    "Demonstrate one acceptable pathway "
                    "for the internship requirement."
                ),
                completion_evidence=[
                    "Selected skill and supporting evidence",
                    "Relevant project or assessment results",
                ],
            )
        )

        return recommendations

    if evidence_status == "unverified":

        recommendations.append(
            create_recommendation(
                recommendation_type="verification",
                title=f"Verify existing {requirement} knowledge",
                description=(
                    f"Clarify your existing knowledge of "
                    f"{requirement} before starting additional "
                    f"training for {role}."
                ),
                action_steps=[
                    "Review relevant coursework, projects "
                    "and experience.",
                    f"Identify activities that demonstrate "
                    f"{requirement}.",
                    "Compare your evidence with the employer's "
                    "expected proficiency.",
                    "Document genuine supporting evidence.",
                ],
                expected_outcome=(
                    "Establish a clearer understanding of "
                    "current skill proficiency."
                ),
                completion_evidence=[
                    "Relevant learning or practical records",
                    "Documented skill demonstration",
                ],
            )
        )

        return recommendations

    if skill_type == "soft":

        recommendations.append(
            create_recommendation(
                recommendation_type="practice",
                title=f"Strengthen {requirement}",
                description=(
                    f"Develop demonstrable {requirement} "
                    f"through activities relevant to {role}."
                ),
                action_steps=[
                    f"Identify situations where {requirement} "
                    "is important.",
                    "Participate in a team, academic or "
                    "volunteer activity that uses this skill.",
                    "Request constructive feedback.",
                    "Record a specific example using the "
                    "Situation, Task, Action, Result format.",
                ],
                expected_outcome=(
                    f"Demonstrate {requirement} through "
                    "specific real-world examples."
                ),
                completion_evidence=[
                    "Documented STAR example",
                    "Feedback or activity records",
                ],
            )
        )

    elif evidence_status == "missing_evidence":

        recommendations.append(
            create_recommendation(
                recommendation_type="learning",
                title=f"Develop {requirement} fundamentals",
                description=(
                    f"Build foundational knowledge of "
                    f"{requirement} relevant to {role}, "
                    "starting from your current proficiency."
                ),
                action_steps=[
                    "Assess your current knowledge before "
                    "selecting learning material.",
                    f"Study the core concepts of {requirement}.",
                    "Complete progressively challenging "
                    "practical exercises.",
                    "Apply the concepts to a task relevant "
                    "to the selected internship.",
                ],
                expected_outcome=(
                    f"Develop demonstrable foundational "
                    f"knowledge of {requirement}."
                ),
                completion_evidence=[
                    "Completed learning exercises",
                    "Practical assessment or demonstration",
                ],
            )
        )

    else:

        recommendations.append(
            create_recommendation(
                recommendation_type="practice",
                title=f"Strengthen practical {requirement} evidence",
                description=(
                    f"Build on your existing {requirement} "
                    f"knowledge through practical work "
                    f"relevant to {role}."
                ),
                action_steps=[
                    "Review existing supporting evidence.",
                    "Identify areas where practical "
                    "demonstration is limited.",
                    f"Complete a realistic task using "
                    f"{requirement}.",
                    "Document your contribution, approach "
                    "and results.",
                ],
                expected_outcome=(
                    f"Provide stronger practical evidence "
                    f"of {requirement} proficiency."
                ),
                completion_evidence=[
                    "Completed practical task",
                    "Documented approach and results",
                ],
            )
        )

    recommendations.append(
        create_recommendation(
            recommendation_type="resume_evidence",
            title=f"Document genuine {requirement} evidence",
            description=(
                f"Improve how your resume demonstrates "
                f"{requirement} for {role}."
            ),
            action_steps=[
                "Identify completed activities that "
                "genuinely demonstrate the skill.",
                "Describe your individual contribution.",
                "Include measurable results where available.",
                "Update your resume only after obtaining "
                "the supporting evidence.",
            ],
            expected_outcome=(
                "Present relevant and truthful skill "
                "evidence in the resume."
            ),
            completion_evidence=[
                "Updated evidence-backed resume bullet",
                "Supporting activity or project records",
            ],
        )
    )

    return recommendations

def generate_alternative_recommendations(context):
    """Guide students through acceptable alternative pathways."""

    role = context["role"]
    options = context["alternative_options"]
    matched = context["matched_options"]

    return [
        create_recommendation(
            recommendation_type="verification",
            title="Review acceptable qualification pathways",
            description=(
                f"The requirement for {role} permits alternative "
                "pathways. You do not necessarily need to "
                "satisfy every option."
            ),
            action_steps=[
                "Review the accepted alternatives: "
                + ", ".join(options),
                (
                    "Review existing matches: " + ", ".join(matched)
                    if matched
                    else "Identify which pathway best aligns "
                         "with your existing qualifications."
                ),
                "Review available supporting evidence.",
                "Confirm the employer's acceptance criteria.",
                "Address only the remaining gaps in your "
                "selected pathway.",
            ],
            expected_outcome=(
                "Establish whether an acceptable qualification "
                "pathway can be demonstrated."
            ),
            completion_evidence=[
                "Selected qualification pathway",
                "Supporting education, experience or skill records",
                "Employer clarification where necessary",
            ],
        )
    ]


def generate_education_recommendations(context):
    """Generate education-related improvement guidance."""

    requirement = context["requirement"]
    role = context["role"]

    if context["evidence_status"] == "confirmed_mismatch":

        return [
            create_recommendation(
                recommendation_type="application_strategy",
                title="Review mandatory education eligibility",
                description=(
                    f"The documented education profile does not "
                    f"match a mandatory requirement for {role}."
                ),
                action_steps=[
                    "Review the original requirement: "
                    + requirement,
                    "Confirm whether the employer accepts "
                    "equivalent qualifications.",
                    "Identify internships compatible with your "
                    "current education level.",
                    "Reassess this opportunity if your "
                    "qualifications change.",
                ],
                expected_outcome=(
                    "Prioritize opportunities aligned with "
                    "your documented qualifications."
                ),
                completion_evidence=[
                    "Verified education requirements",
                    "Suitable alternative internship shortlist",
                ],
            )
        ]

    return [
        create_recommendation(
            recommendation_type="verification",
            title="Clarify education qualifications",
            description=(
                f"Review your education records against "
                f"the requirements for {role}."
            ),
            action_steps=[
                "Review the requirement: " + requirement,
                "Document your degree, field of study and "
                "current enrollment or completion status.",
                "Check relevant graduation dates and coursework.",
                "Clarify any unresolved employer criteria.",
                "Update your profile using accurate records.",
            ],
            expected_outcome=(
                "Provide sufficient education evidence "
                "for a more reliable assessment."
            ),
            completion_evidence=[
                "Accurate education records",
                "Relevant academic documentation",
            ],
        )
    ]


def generate_experience_recommendations(context):
    """Generate relevant experience-building guidance."""

    role = context["role"]
    requirement = context["requirement"]

    recommendations = [
        create_recommendation(
            recommendation_type="verification",
            title="Review relevant experience evidence",
            description=(
                f"Clarify how your existing experience "
                f"aligns with {role}."
            ),
            action_steps=[
                "Review the requirement: " + requirement,
                "Identify relevant internships, employment, "
                "training or accepted alternative experience.",
                "Document actual responsibilities and dates.",
                "Confirm which experience types the employer accepts.",
            ],
            expected_outcome=(
                "Establish the relevance and duration "
                "of documented experience."
            ),
            completion_evidence=[
                "Accurate experience records",
                "Relevant responsibilities and achievements",
            ],
        )
    ]

    if context["evidence_status"] in {
        "missing_evidence",
        "partial_evidence",
    }:

        recommendations.append(
            create_recommendation(
                recommendation_type="experience",
                title="Build relevant practical experience",
                description=(
                    f"Develop additional experience aligned "
                    f"with the responsibilities of {role} "
                    "if the existing evidence is insufficient."
                ),
                action_steps=[
                    "Identify responsibilities requiring "
                    "additional practical exposure.",
                    "Seek relevant internships, supervised "
                    "activities or volunteer opportunities.",
                    "Complete tasks with measurable outcomes.",
                    "Record actual contributions and duration.",
                ],
                expected_outcome=(
                    "Develop stronger evidence of relevant "
                    "practical experience."
                ),
                completion_evidence=[
                    "Completed activity records",
                    "Documented responsibilities and outcomes",
                ],
            )
        )

    return recommendations


def generate_certification_recommendations(context):
    """Generate credential preparation or verification guidance."""

    requirement = context["requirement"]
    role = context["role"]
    constraints = context["unresolved_constraints"]

    uncertain = (
        context["evidence_status"] == "unverified"
        or context["requirement_level"] == "unknown"
        or "conflicting_credential_requirements" in constraints
        or "credential_requirement_level_discrepancy" in constraints
        or "certification_requirement_scope_unverified" in constraints
    )

    if uncertain:

        return [
            create_recommendation(
                recommendation_type="verification",
                title="Clarify certification requirements",
                description=(
                    f"Verify the credential expectations for "
                    f"{role} before committing to certification "
                    "training or examination costs."
                ),
                action_steps=[
                    "Review the original requirement: "
                    + requirement,
                    "Check existing credential records.",
                    "Confirm whether the credential is mandatory, "
                    "preferred or an acceptable alternative.",
                    "Verify credential validity and completion status.",
                ],
                expected_outcome=(
                    "Clarify whether additional certification "
                    "work is necessary."
                ),
                completion_evidence=[
                    "Verified credential requirement",
                    "Current certification records where applicable",
                ],
            )
        ]

    return [
        create_recommendation(
            recommendation_type="certification",
            title=f"Plan preparation for {requirement}",
            description=(
                f"Evaluate preparation for the credential "
                f"associated with {role}, considering its "
                "requirement level and your existing progress."
            ),
            action_steps=[
                "Check whether you already hold the credential.",
                "Review official certification objectives.",
                "Assess preparation time, eligibility and cost.",
                "Complete relevant training and practice assessments.",
                "Record the credential only after earning it.",
            ],
            expected_outcome=(
                "Develop a realistic credential preparation "
                "plan and demonstrate completion when achieved."
            ),
            completion_evidence=[
                "Certification preparation records",
                "Official credential after successful completion",
            ],
        )
    ]


def generate_project_recommendations(context):
    """Generate role-specific project evidence guidance."""

    requirement = context["requirement"]
    role = context["role"]

    return [
        create_recommendation(
            recommendation_type="project",
            title=f"Demonstrate {requirement} through a project",
            description=(
                f"Review existing projects or develop a "
                f"focused practical demonstration relevant "
                f"to {role}."
            ),
            action_steps=[
                "Review existing projects for relevant activities.",
                f"Identify a practical task demonstrating {requirement}.",
                "Extend an existing project where appropriate, "
                "or create a small new project.",
                "Document the implementation, individual "
                "contribution and results.",
                "Prepare a clear project demonstration.",
            ],
            expected_outcome=(
                f"Provide practical project evidence "
                f"supporting {requirement}."
            ),
            completion_evidence=[
                "Project source files or deliverables",
                "Project documentation",
                "Demonstration or evaluation results",
            ],
        )
    ]


def generate_qualification_recommendations(context):
    """Generate guidance for unresolved qualifications."""

    requirement = context["requirement"]
    role = context["role"]

    return [
        create_recommendation(
            recommendation_type="verification",
            title="Clarify the internship qualification",
            description=(
                f"Determine whether your existing qualifications "
                f"satisfy the employer's expectations for {role}."
            ),
            action_steps=[
                "Review the original qualification: "
                + requirement,
                "Identify each distinct qualification criterion.",
                "Compare the criteria with existing student evidence.",
                "Clarify ambiguous or combined requirements.",
                "Address only confirmed improvement needs.",
            ],
            expected_outcome=(
                "Obtain a clearer assessment of qualification "
                "alignment without assuming a deficiency."
            ),
            completion_evidence=[
                "Qualification assessment notes",
                "Relevant supporting records",
                "Employer clarification where necessary",
            ],
        )
    ]


def generate_eligibility_recommendations(context):
    """Generate verification guidance for eligibility constraints."""

    requirement = context["requirement"]
    role = context["role"]

    return [
        create_recommendation(
            recommendation_type="verification",
            title="Verify internship eligibility",
            description=(
                f"The available profile does not establish "
                f"whether this eligibility condition for "
                f"{role} is satisfied."
            ),
            action_steps=[
                "Review the eligibility condition: "
                + requirement,
                "Check the employer's official eligibility criteria.",
                "Confirm your relevant circumstances using "
                "appropriate authoritative information.",
                "Contact the employer if clarification is needed.",
                "Avoid assuming eligibility or ineligibility "
                "from incomplete resume information.",
            ],
            expected_outcome=(
                "Make a better-informed application decision "
                "based on verified eligibility information."
            ),
            completion_evidence=[
                "Confirmed employer eligibility criteria",
                "Relevant eligibility confirmation",
            ],
        )
    ]


def generate_gap_recommendations(gap, profile, job):
    """Route an individual gap to its recommendation generator."""

    context = get_recommendation_context(
        gap,
        profile,
        job,
    )

    component = context["component"]

    if component == "additional_eligibility":

        return generate_eligibility_recommendations(context)

    if context["evidence_status"] == "confirmed_mismatch":

        if component == "education":
            return generate_education_recommendations(context)

        return generate_qualification_recommendations(context)

    if context["alternative_options"]:

        return generate_alternative_recommendations(context)

    if component in {
        "required_skills",
        "preferred_skills",
    }:

        if context["skill_type"] == "certification":

            return generate_certification_recommendations(
                context
            )

        return generate_skill_recommendations(context)

    generators = {
        "education": generate_education_recommendations,
        "experience": generate_experience_recommendations,
        "certifications": generate_certification_recommendations,
        "projects": generate_project_recommendations,
        "qualifications": generate_qualification_recommendations,
    }

    generator = generators.get(component)

    if generator is None:
        raise ValueError(
            f"Unsupported gap component: {component}"
        )

    return generator(context)


def attach_gap_recommendations(gaps, profile, job):
    """Return validated gaps with personalized recommendations."""

    if not isinstance(gaps, list):
        raise ValueError("Gaps must be a list.")

    if not isinstance(profile, dict):
        raise ValueError("Profile must be a dictionary.")

    if not isinstance(job, dict):
        raise ValueError("Job must be a dictionary.")

    if any(
        not isinstance(gap, SkillGapItem)
        for gap in gaps
    ):
        raise ValueError(
            "Every gap must be a SkillGapItem."
        )

    if len({
        gap.gap_id for gap in gaps
    }) != len(gaps):
        raise ValueError(
            "Gap identifiers must be unique."
        )

    enriched = deepcopy(gaps)

    for gap in enriched:

        gap.recommendations = generate_gap_recommendations(
            gap,
            profile,
            job,
        )

    return [
        SkillGapItem.model_validate(gap.model_dump())
        for gap in enriched
    ]