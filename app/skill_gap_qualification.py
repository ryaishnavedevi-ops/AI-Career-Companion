import re

from app.skill_vocabulary import extract_skills

from app.job_extractor import (
    is_preferred_qualification,
)

from app.job_matching_refinement import (
    detect_additional_eligibility,
)

from app.skill_gap_classifier import (
    normalize_text,
    unique_texts,
    classify_skill_type,
)


QUALIFICATION_PATTERNS = {

    "education": re.compile(
        r"\b(?:degree|bachelor|master|phd|doctorate|"
        r"doctoral|gpa|enrolled|enrollment|"
        r"graduation|graduated|undergraduate|"
        r"postgraduate|college|university|"
        r"academic|currently studying)\b",
        re.IGNORECASE,
    ),

    "experience": re.compile(
        r"\b(?:experience|experienced|"
        r"professional background|"
        r"prior internship|previous internship|"
        r"work history)\b",
        re.IGNORECASE,
    ),

    "certification": re.compile(
        r"\b(?:certification|certifications|"
        r"certified|credential|credentials|"
        r"professional license)\b",
        re.IGNORECASE,
    ),

    "eligibility": re.compile(
        r"\b(?:citizenship|citizen|"
        r"work authorization|"
        r"authorized to work|"
        r"visa sponsorship|"
        r"security clearance|"
        r"optional practical training|"
        r"OPT|CPT|"
        r"availability|available to work|"
        r"available to commit|"
        r"hours per week|"
        r"internship schedule|"
        r"commit to the internship|"
        r"full.time onsite|"
        r"minimum age)\b",
        re.IGNORECASE,
    ),
}


REQUIRED_QUALIFICATION_PATTERN = re.compile(
    r"\b(?:must|required|mandatory|"
    r"minimum qualification|"
    r"minimum requirement|"
    r"prerequisite)\b",
    re.IGNORECASE,
)


NON_MANDATORY_PATTERN = re.compile(
    r"\b(?:not required|not mandatory|"
    r"not necessary|no experience required|"
    r"optional)\b",
    re.IGNORECASE,
)


FUTURE_CERTIFICATION_PATTERN = re.compile(
    r"\b(?:willing to work towards?|"
    r"willingness to obtain|"
    r"willing to obtain|"
    r"willing to pursue|"
    r"opportunity to earn|"
    r"opportunity to obtain)\b",
    re.IGNORECASE,
)


BOILERPLATE_PATTERNS = [

    re.compile(
        r"^we value diversity at our company[.!]?$",
        re.IGNORECASE,
    ),

    re.compile(
        r"^learn more[.!]?$",
        re.IGNORECASE,
    ),

    re.compile(
        r"^all qualified applicants will receive "
        r"consideration for employment\b",
        re.IGNORECASE,
    ),

    re.compile(
        r"^we do not discriminate based on\b",
        re.IGNORECASE,
    ),

    re.compile(
        r"^our compensation reflects\b",
        re.IGNORECASE,
    ),

    re.compile(
        r"^your recruiter can share more about "
        r"the specific pay rate\b",
        re.IGNORECASE,
    ),

    re.compile(
        r"^\$\s*\d+(?:\.\d+)?"
        r"(?:\s*[-]\s*\$?\s*\d+(?:\.\d+)?)?"
        r"\s*(?:an hour|per hour|hourly|"
        r"per year|annually)[.!]?$",
        re.IGNORECASE,
    ),
]


HIGH_CONFIDENCE_BOILERPLATE_PATTERNS = [
    # Equal employment opportunity notices.
    r"^[\w .&,'’-]+ is (?:proud to be )?an? "
    r"equal (?:employment )?opportunity"
    r"(?: and affirmative action)? employer[.!]?$",

    # Employer diversity policies.
    r"^we welcome and encourage diversity "
    r"in the workplace regardless of\b[^;]+$",

    # Employer compensation information.
    r"^(?:the )?(?:U\.S\.\s+)?"
    r"(?:pay|salary|compensation) range "
    r"for this position is\b[^;]+$",

    r"^U\.S\. geographic markets, and we pay "
    r"differently based on those defined markets[.!]?$",

    # Employer promotional content.
    r"^if you['’]re looking to make an impact, "
    r"[\w .&,'’-]+['’]s the place for you[.!]?$",

    r"^discover what our employees are saying "
    r"about their career experiences\b[^;]+$",

    # Corporate website accessibility notices.
    r"^[\w .&,'’-]+ aims to make "
    r"[\w.-]+\.[a-z]{2,} accessible "
    r"to any and all users[.!]?$",

    # Application accommodation instructions.
    r"^if you have a disability or special need "
    r"that requires accommodation\b"
    r".*\b(?:email|call|contact)\b[^;]+$",

    # Corporate recruitment policies.
    r"^[\w .&,'’-]+ values a free and open "
    r"marketplace for all employees\b"
    r".*\bpolicies in place\b[^;]+$",
]

HIGH_CONFIDENCE_BOILERPLATE_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in HIGH_CONFIDENCE_BOILERPLATE_PATTERNS
]


INDEPENDENT_REQUIREMENT_PATTERN = re.compile(
    r"\b(?:"
    r"(?:you|candidates?|applicants?|interns?)\s+"
    r"(?:must|should|need to|are required to)"
    r"|(?:must|required to)\s+"
    r"(?:have|possess|demonstrate|hold|be|complete)"
    r"|(?:experience|proficiency|knowledge|degree|"
    r"certification|skills|work authorization)"
    r"\s+(?:is |are )?(?:required|mandatory|preferred)"
    r")\b",
    re.IGNORECASE,
)


def is_qualification_boilerplate(statement):
    """Recognize employer text without hiding candidate requirements."""

    text = normalize_text(statement)

    if not text:
        return False

    # Standalone compensation and geographic pay-band labels are not qualifications.
    if re.fullmatch(r'\$[\d,.]+(?:\s*[–—-]\s*\$?[\d,.]+)?\s*(?:USD)?', text, re.I):
        return True
    if (text == 'WA' or re.fullmatch(r'[A-Z]{2}(?:\s*,\s*[A-Z]{2})+', text)) or text.casefold() == 'all other states':
        return True
    if re.fullmatch(r'(?:Please (?:read more about our benefits offerings|review our Flex First remote work policy) here|For US based candidates, the base pay ranges for a successful candidate are listed below|Instacart provides highly market-competitive compensation and benefits in each location where our employees work|This role is remote and the base pay range for a successful candidate is dependent on their permanent work location)[.!]?', text, re.I):
        return True

    # Preserve independent candidate requirements,
    # including requirements embedded in employer text.
    if INDEPENDENT_REQUIREMENT_PATTERN.search(text):
        return False

    # High-confidence employer statements may contain
    # words such as experience, accessibility or skills
    # without imposing candidate qualifications.
    if any(
        pattern.fullmatch(text)
        for pattern in HIGH_CONFIDENCE_BOILERPLATE_PATTERNS
    ):
        return True

    # Preserve the original conservative safeguards.
    if REQUIRED_QUALIFICATION_PATTERN.search(text):
        return False

    if any(
        pattern.search(text)
        for pattern in QUALIFICATION_PATTERNS.values()
    ):
        return False

    if extract_skills(text):
        return False

    return any(
        pattern.search(text)
        for pattern in BOILERPLATE_PATTERNS
    )


def assess_qualification_level(statement):
    """Identify explicit requirement-level wording."""

    text = normalize_text(statement)

    if not text:
        return "unknown"

    # Optional Practical Training is a program name,
    # not an indication that a requirement is optional.
    context_text = re.sub(
        r"\boptional\s+practical\s+training\b",
        "OPT",
        text,
        flags=re.IGNORECASE,
    )


    preferred = is_preferred_qualification(context_text)

    required = bool(
        REQUIRED_QUALIFICATION_PATTERN.search(context_text)
    )

    non_mandatory = bool(
        NON_MANDATORY_PATTERN.search(context_text)
    )

    # Do not promote mixed or contradictory wording.
    if required and (preferred or non_mandatory):
        return "unknown"

    if preferred:
        return "preferred"

    if required:
        return "required"

    return "unknown"


def route_qualification_statement(statement):
    """Identify possible assessment routes without
    determining whether a requirement is satisfied.
    """

    text = normalize_text(statement)

    if not text:
        raise ValueError(
            "Qualification statement must be non-empty."
        )

    recognized_skills = unique_texts(
        extract_skills(text)
    )

    if is_qualification_boilerplate(text):

        return {
            "statement": text,
            "ignored": True,
            "ignore_reason": "non_requirement_boilerplate",
            "requirement_level": "unknown",
            "routes": [],
            "recognized_skills": [],
            "future_certification_mention": False,
            "eligibility_constraints": [],
            "coverage_verified": False,
        }

    routes = []

    non_credential_skills = [
        skill
        for skill in recognized_skills
        if classify_skill_type(skill) != "certification"
    ]

    credential_skills = [
        skill
        for skill in recognized_skills
        if classify_skill_type(skill) == "certification"
    ]

    if non_credential_skills:
        routes.append("skills")

    for category, pattern in (
        QUALIFICATION_PATTERNS.items()
    ):

        if pattern.search(text):
            routes.append(category)

    if credential_skills:
        routes.append("certification")

    eligibility_reviews = (
        detect_additional_eligibility({
            "qualifications": [text],
        })
    )

    eligibility_constraints = unique_texts([
        constraint
        for review in eligibility_reviews
        for constraint in review.get(
            "constraints",
            [],
        )
    ])

    if eligibility_constraints:
        routes.append("eligibility")

    routes = unique_texts(routes)

    future_certification = (
        "certification" in routes
        and bool(
            FUTURE_CERTIFICATION_PATTERN.search(text)
        )
    )

    if not routes:
        routes.append("other")

    return {
        "statement": text,
        "ignored": False,
        "ignore_reason": None,
        "requirement_level": (
            assess_qualification_level(text)
        ),
        "routes": routes,
        "recognized_skills": recognized_skills,
        "future_certification_mention": (
            future_certification
        ),
        "eligibility_constraints": (
            eligibility_constraints
        ),
        "coverage_verified": False,
    }


def collect_compared_skill_requirements(comparison):
    """Collect skills already represented in M2 comparisons."""

    if not isinstance(comparison, dict):
        raise ValueError(
            "Comparison must be a dictionary."
        )

    components = comparison.get("components")

    if not isinstance(components, dict):
        raise ValueError(
            "Comparison components must be a dictionary."
        )

    requirements = []

    for component in (
        "required_skills",
        "preferred_skills",
    ):

        component_result = components.get(component)

        if not isinstance(component_result, dict):
            raise ValueError(
                f"Missing or invalid component: {component}"
            )

        status = component_result.get("status")

        if status == "not_specified":
            continue

        if status != "evaluated":
            raise ValueError(
                f"Unsupported skill comparison status: {status}"
            )

        records = component_result.get(
            "requirement_results"
        )

        if not isinstance(records, list):
            raise ValueError(
                "Requirement results must be a list."
            )

        for record in records:

            if not isinstance(record, dict):
                raise ValueError(
                    "Requirement record must be a dictionary."
                )

            requirement_type = record.get("type")

            if requirement_type not in (
                "individual",
                "any_of",
            ):
                raise ValueError(
                    "Unsupported skill requirement type."
                )

            skills = unique_texts(
                record.get("skills")
            )

            requirement = normalize_text(
                record.get("requirement")
            )

            satisfied = record.get("satisfied")

            if (
                not skills
                or not requirement
                or not isinstance(satisfied, bool)
            ):
                raise ValueError(
                    "Invalid skill requirement record."
                )

            if (
                requirement_type == "individual"
                and len(skills) != 1
            ):
                raise ValueError(
                    "Individual requirement needs one skill."
                )

            if (
                requirement_type == "any_of"
                and len(skills) < 2
            ):
                raise ValueError(
                    "Alternative requirement needs multiple skills."
                )

            requirements.append({
                "component": component,
                "requirement": requirement,
                "type": requirement_type,
                "skills": skills,
                "satisfied": satisfied,
            })

    return requirements


def is_simple_skill_qualification(statement, skill):
    """Recognize narrow single-skill qualification wording."""

    text = normalize_text(statement)

    skill = normalize_text(skill)

    if not text or not skill:
        return False

    if NON_MANDATORY_PATTERN.search(text):
        return False

    if re.search(
        r"\\b(?:and|or|including|such as|"
        r"equivalent|similar|minimum|advanced|"
        r"expert|years?|months?)\\b",
        text,
        re.IGNORECASE,
    ):
        return False

    skill_pattern = re.escape(skill)

    patterns = [
        rf"{skill_pattern}",
        rf"knowledge of {skill_pattern}",
        rf"proficiency in {skill_pattern}",
        rf"familiarity with {skill_pattern}",
        rf"understanding of {skill_pattern}",
        rf"{skill_pattern} skills",
        rf"must have knowledge of {skill_pattern}",
        rf"{skill_pattern} is required",
        rf"{skill_pattern} is preferred",
        rf"familiarity with {skill_pattern} is a plus",
    ]

    return any(
        re.fullmatch(
            pattern + r"[.!]?",
            text,
            re.IGNORECASE,
        )
        for pattern in patterns
    )


def is_simple_alternative_skill_qualification(
    statement,
    skills,
):
    """Recognize narrow skill-only OR requirements."""

    text = normalize_text(statement)

    options = unique_texts(skills)

    if not text or len(options) < 2:
        return False

    if NON_MANDATORY_PATTERN.search(text):
        return False

    if re.search(
        r"\b(?:and|including|such as|"
        r"equivalent|similar|minimum|advanced|"
        r"expert|years?|months?)\b",
        text,
        re.IGNORECASE,
    ):
        return False

    option_expression = r"\s+or\s+".join(
        re.escape(skill)
        for skill in options
    )

    patterns = [
        rf"{option_expression}",
        rf"knowledge of {option_expression}",
        rf"proficiency in {option_expression}",
        rf"familiarity with {option_expression}",
        rf"understanding of {option_expression}",
        rf"must have knowledge of {option_expression}",
        rf"{option_expression} is required",
        rf"{option_expression} is preferred",
        rf"familiarity with {option_expression} is a plus",
    ]

    return any(
        re.fullmatch(
            pattern + r"[.!]?",
            text,
            re.IGNORECASE,
        )
        for pattern in patterns
    )


def assess_qualification_coverage(
    statement,
    comparison,
):
    """Assess existing coverage without inferring satisfaction."""

    routing = route_qualification_statement(
        statement
    )

    requirements = collect_compared_skill_requirements(
        comparison
    )

    result = {
        **routing,
        "coverage_status": "uncovered",
        "covered_skills": [],
        "uncovered_skills": [],
        "related_requirements": [],
        "coverage_reason": "",
    }

    if routing["ignored"]:

        result["coverage_status"] = "ignored"

        result["coverage_reason"] = (
            "Non-requirement boilerplate."
        )

        return result

    recognized_skills = routing["recognized_skills"]

    recognized_keys = {
        skill.casefold()
        for skill in recognized_skills
    }

    related = [
        record
        for record in requirements
        if any(
            skill.casefold() in recognized_keys
            for skill in record["skills"]
        )
    ]

    result["related_requirements"] = related

    covered_keys = {
        skill.casefold()
        for record in related
        for skill in record["skills"]
    }

    result["covered_skills"] = [
        skill
        for skill in recognized_skills
        if skill.casefold() in covered_keys
    ]

    result["uncovered_skills"] = [
        skill
        for skill in recognized_skills
        if skill.casefold() not in covered_keys
    ]

    fully_covered = False

    if (
        routing["routes"] == ["skills"]
        and len(recognized_skills) == 1
        and not result["uncovered_skills"]
    ):

        skill = recognized_skills[0]

        level = routing["requirement_level"]

        for record in related:

            if record["type"] != "individual":
                continue

            if level == "required" and (
                record["component"] != "required_skills"
            ):
                continue

            if level == "preferred" and (
                record["component"] != "preferred_skills"
            ):
                continue

            if is_simple_skill_qualification(
                routing["statement"],
                skill,
            ):

                fully_covered = True
                break

    if (
        routing["routes"] == ["skills"]
        and len(recognized_skills) >= 2
        and not result["uncovered_skills"]
        and is_simple_alternative_skill_qualification(
            routing["statement"],
            recognized_skills,
        )
    ):

        level = routing["requirement_level"]

        expected_options = {
            skill.casefold()
            for skill in recognized_skills
        }

        for record in related:

            if record["type"] != "any_of":
                continue

            actual_options = {
                skill.casefold()
                for skill in record["skills"]
            }

            if actual_options != expected_options:
                continue

            if level == "required" and (
                record["component"] != "required_skills"
            ):
                continue

            if level == "preferred" and (
                record["component"] != "preferred_skills"
            ):
                continue

            fully_covered = True

            break

    if fully_covered:

        result["coverage_status"] = "fully_covered"

        result["coverage_verified"] = True

        result["coverage_reason"] = (
            "The simple skill requirement "
            "is already represented in the skill comparison. "
            "Coverage does not imply satisfaction."
        )

    elif related:

        result["coverage_status"] = "partially_covered"

        result["coverage_reason"] = (
            "Recognized skills overlap with existing "
            "comparison requirements, but full qualification "
            "coverage has not been established."
        )

    else:

        result["coverage_reason"] = (
            "No existing skill comparison coverage "
            "has been established for this qualification."
        )

    return result


from app.skill_gap_classifier import (
    create_gap,
    collect_student_skill_evidence,
    classify_requirement_skill_type,
)


SPECIALIZED_QUALIFICATION_ROUTES = {
    "education",
    "experience",
    "certification",
    "eligibility",
}


def classify_qualification_gap(
    statement,
    profile,
    job,
    comparison,
):
    """Classify unresolved qualifications conservatively."""

    if not isinstance(profile, dict):
        raise ValueError(
            "Profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

    assessment = assess_qualification_coverage(
        statement,
        comparison,
    )

    coverage = assessment["coverage_status"]

    if coverage in (
        "ignored",
        "fully_covered",
    ):
        return None

    requirement = assessment["statement"]

    if NON_MANDATORY_PATTERN.search(requirement):

        # Only suppress narrow, standalone negated
        # requirements. Preserve mixed statements.
        if re.fullmatch(
            r"(?:no (?:prior |previous )?experience "
            r"(?:is )?required|"
            r"[^,;.!?]+ is not "
            r"(?:required|mandatory|necessary))[.!]?",
            requirement,
            re.IGNORECASE,
        ) and not re.search(
            r"\b(?:and|or|but|however)\b",
            requirement,
            re.IGNORECASE,
        ):
            return None

    routes = set(
        assessment["routes"]
    )

    if (
        len(routes) == 1
        and routes.issubset(
            SPECIALIZED_QUALIFICATION_ROUTES
        )
    ):

        # Dedicated component classifiers will
        # handle these requirements.
        return None

    level = assessment["requirement_level"]

    priority = (
        "low"
        if level == "preferred"
        else "medium"
    )

    recognized_skills = assessment[
        "recognized_skills"
    ]

    student_evidence = (
        collect_student_skill_evidence(
            profile,
            recognized_skills,
        )
    )

    profile_skills = profile.get(
        "skills",
        [],
    )

    if not isinstance(profile_skills, list):
        raise ValueError(
            "Profile skills must be a list."
        )

    profile_skill_keys = {
        skill.casefold()
        for skill in unique_texts(
            profile_skills
        )
    }

    matched_skills = [
        skill
        for skill in recognized_skills
        if skill.casefold()
        in profile_skill_keys
    ]

    skill_type = (
        classify_requirement_skill_type(
            recognized_skills
        )
        if recognized_skills
        else "not_applicable"
    )

    job_title = (
        normalize_text(job.get("title"))
        or normalize_text(job.get("job_title"))
        or "the selected role"
    )

    simple_individual = (
        routes == {"skills"}
        and len(recognized_skills) == 1
        and is_simple_skill_qualification(
            requirement,
            recognized_skills[0],
        )
    )

    if (
        simple_individual
        and coverage == "uncovered"
        and matched_skills
        and not re.search(
            r"\bproficiency\b",
            requirement,
            re.IGNORECASE,
        )
    ):

        # Basic skill presence is supported.
        # Do not create a missing-skill gap.
        return None

    constraints = []

    if (
        simple_individual
        and coverage == "uncovered"
        and not matched_skills
        and not student_evidence
    ):

        evidence_status = "missing_evidence"

        if level == "required":
            priority = "high"

        explanation = (
            "This qualification contains a skill "
            "that is not represented in the existing "
            "skill comparison. Matching evidence was "
            "not identified in the available student "
            "profile. This does not establish that "
            "the student lacks the skill."
        )

        role_importance = (
            f"Demonstrating this qualification may "
            f"improve alignment with {job_title}."
        )

        constraints.append(
            "qualification_skill_evidence_missing"
        )

    else:

        evidence_status = "unverified"

        if coverage == "partially_covered":

            constraints.append(
                "qualification_partially_covered"
            )

            explanation = (
                "Part of this qualification overlaps "
                "with existing skill requirements, "
                "but complete coverage has not been "
                "established. Additional criteria "
                "or requirement relationships need "
                "verification."
            )

        else:

            constraints.append(
                "qualification_coverage_unverified"
            )

            explanation = (
                "The existing comparison does not "
                "establish whether this qualification "
                "is satisfied. Additional evidence "
                "or clarification is needed. This "
                "is not a confirmed deficiency."
            )

        if len(routes) > 1:

            constraints.append(
                "mixed_qualification_criteria"
            )

        if assessment[
            "future_certification_mention"
        ]:

            constraints.append(
                "future_certification_mention"
            )

        role_importance = (
            f"Clarifying this qualification may "
            f"help assess suitability for {job_title}."
        )

    return create_gap(
        category="qualification_gap",
        component="qualifications",
        requirement=requirement,
        requirement_level=level,
        evidence_status=evidence_status,
        priority=priority,
        skill_type=skill_type,
        job_evidence=[requirement],
        student_evidence=student_evidence,
        unresolved_constraints=constraints,
        explanation=explanation,
        role_importance=role_importance,
    )


def classify_job_qualifications(
    profile,
    job,
    comparison,
):
    """Assess all unique qualifications for a job.

    Delegation records preserve specialized requirements
    for subsequent component-level assessment.
    """

    from app.skill_gap_classifier import sort_gaps

    if not isinstance(profile, dict):
        raise ValueError(
            "Profile must be a dictionary."
        )

    if not isinstance(job, dict):
        raise ValueError(
            "Job must be a dictionary."
        )

    # Validate the comparison even when the job
    # has no qualification statements.
    collect_compared_skill_requirements(
        comparison
    )

    raw_qualifications = job.get(
        "qualifications",
        [],
    )

    if not isinstance(raw_qualifications, list):
        raise ValueError(
            "Job qualifications must be a list."
        )

    if any(
        not normalize_text(statement)
        for statement in raw_qualifications
    ):
        raise ValueError(
            "Qualification statements must be "
            "non-empty strings."
        )

    qualifications = []
    seen = set()
    for statement in unique_texts(raw_qualifications):
        key = statement.rstrip(". ").casefold()
        if key not in seen:
            seen.add(key)
            qualifications.append(statement)

    gaps = []
    delegated = []
    covered = []
    ignored = []
    no_gap = []
    assessments = []

    for statement in qualifications:

        assessment = assess_qualification_coverage(
            statement,
            comparison,
        )

        assessments.append(assessment)

        coverage = assessment["coverage_status"]

        if coverage == "ignored":

            ignored.append(statement)

            continue

        if coverage == "fully_covered":

            covered.append(statement)

            continue

        gap = classify_qualification_gap(
            statement,
            profile,
            job,
            comparison,
        )

        if gap is not None:

            gaps.append(gap)

            continue

        routes = set(
            assessment["routes"]
        )

        if (
            len(routes) == 1
            and routes.issubset(
                SPECIALIZED_QUALIFICATION_ROUTES
            )
        ):

            delegated.append({
                "statement": statement,
                "route": assessment["routes"][0],
                "requirement_level": (
                    assessment["requirement_level"]
                ),
                "recognized_skills": list(
                    assessment["recognized_skills"]
                ),
                "future_certification_mention": (
                    assessment[
                        "future_certification_mention"
                    ]
                ),
                "eligibility_constraints": list(
                    assessment[
                        "eligibility_constraints"
                    ]
                ),
                "assessment_status": (
                    "pending_specialized_assessment"
                ),
            })

            continue

        no_gap.append(statement)

    gaps = sort_gaps(gaps)

    summary = {
        "total_statements": len(
            raw_qualifications
        ),
        "unique_statements": len(
            qualifications
        ),
        "duplicate_statements": (
            len(raw_qualifications)
            - len(qualifications)
        ),
        "gap_count": len(gaps),
        "delegated_count": len(delegated),
        "covered_count": len(covered),
        "ignored_count": len(ignored),
        "no_gap_count": len(no_gap),
    }

    classified_count = (
        summary["gap_count"]
        + summary["delegated_count"]
        + summary["covered_count"]
        + summary["ignored_count"]
        + summary["no_gap_count"]
    )

    if classified_count != len(qualifications):
        raise RuntimeError(
            "Qualification assessment counts "
            "are inconsistent."
        )

    return {
        "status": (
            "assessed"
            if qualifications
            else "not_specified"
        ),
        "summary": summary,
        "gaps": gaps,
        "delegated_requirements": delegated,
        "covered_requirements": covered,
        "ignored_statements": ignored,
        "no_gap_statements": no_gap,
        "assessments": assessments,
    }

