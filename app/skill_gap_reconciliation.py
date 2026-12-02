import re
from copy import deepcopy

from app.skill_gap_schema import SkillGapItem

from app.skill_gap_classifier import (
    normalize_text,
    unique_texts,
    sort_gaps,
    assess_skill_evidence,
)

from app.skill_gap_certification import (
    extract_named_certifications,
    assess_student_certification,
    collect_certification_requirements,
    classify_certification_gaps,
)


SKILL_COMPONENTS = {
    "required_skills",
    "preferred_skills",
}


def get_individual_credential(gap):
    """Identify an individual credential skill gap."""

    if gap.component not in SKILL_COMPONENTS:
        return None

    if gap.skill_type != "certification":
        return None

    if gap.alternative_options:
        return None

    credentials = extract_named_certifications(
        gap.requirement
    )

    if len(credentials) != 1:
        return None

    return credentials[0]


def collect_explicit_credential_exclusions(collected):
    """Identify narrowly scoped credential exclusions."""

    exclusions = {}

    for statement in collected["ignored_statements"]:

        credentials = extract_named_certifications(
            statement
        )

        if len(credentials) != 1:
            continue

        if re.search(
            r"\b(?:and|or|but|however|whereas)\b",
            statement,
            re.IGNORECASE,
        ):
            continue

        if not re.search(
            r"\b(?:not required|not mandatory|not necessary)\b",
            statement,
            re.IGNORECASE,
        ):
            continue

        credential = credentials[0]

        credential_pattern = re.escape(credential)

        direct_exclusion = re.fullmatch(
            rf"{credential_pattern}"
            r"(?:\s+certification)?"
            r"\s+(?:is\s+)?"
            r"(?:not required|not mandatory|not necessary)"
            r"\s*[.!]?",
            normalize_text(statement),
            re.IGNORECASE,
        )

        if not direct_exclusion:
            continue

        exclusions.setdefault(
            credential,
            [],
        ).append(statement)

    return exclusions


def merge_gap_evidence(target, source):
    """Preserve evidence without changing assessment meaning."""

    target.job_evidence = unique_texts(
        target.job_evidence + source.job_evidence
    )

    for evidence in source.student_evidence:

        if evidence not in target.student_evidence:

            target.student_evidence.append(
                deepcopy(evidence)
            )

    target.unresolved_constraints = unique_texts(
        target.unresolved_constraints
        + source.unresolved_constraints
    )


def reconcile_credential_gaps(gaps, profile, job):
    """Reconcile credential-related skill assessments."""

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
            "Input gap identifiers must be unique."
        )

    working = deepcopy(gaps)

    collected = collect_certification_requirements(job)

    expected_certification_gaps = (
        classify_certification_gaps(profile, job)
    )

    expected_ids = {
        gap.gap_id
        for gap in expected_certification_gaps
    }

    actual_ids = {
        gap.gap_id
        for gap in working
        if gap.component == "certifications"
    }

    if expected_ids != actual_ids:

        raise ValueError(
            "Complete specialized certification "
            "assessments are required."
        )

    requirements = collected["requirements"]

    exclusions = collect_explicit_credential_exclusions(
        collected
    )

    future_credentials = {}

    for record in collected["future_requirements"]:

        for credential in record["certifications"]:

            future_credentials.setdefault(
                credential,
                [],
            ).append(record["statement"])

    specialized = [
        gap for gap in working
        if gap.component == "certifications"
    ]

    adjustments = []
    removed_ids = set()


    # Reconcile conflicting employer statements.

    for gap in specialized:

        relevant = [
            requirement
            for requirement in requirements
            if requirement["requirement"]
            == gap.requirement
        ]

        conflicting_evidence = []

        for requirement in relevant:

            if requirement["kind"] != "individual":
                continue

            for credential in requirement["certifications"]:

                conflicting_evidence.extend(
                    exclusions.get(credential, [])
                )

        if not conflicting_evidence:
            continue

        previous_priority = gap.priority

        gap.requirement_level = "unknown"
        gap.evidence_status = "unverified"
        gap.priority = "medium"

        gap.job_evidence = unique_texts(
            gap.job_evidence + conflicting_evidence
        )

        gap.unresolved_constraints = unique_texts(
            gap.unresolved_constraints
            + ["conflicting_credential_requirements"]
        )

        gap.explanation = (
            "The posting contains conflicting credential "
            "requirements. The available evidence does not "
            "establish whether this credential is mandatory. "
            "The employer's expectations require clarification."
        )

        adjustments.append({
            "type": "conflicting_credential_requirements",
            "gap_id": gap.gap_id,
            "previous_priority": previous_priority,
            "new_priority": gap.priority,
            "source_text": unique_texts(
                conflicting_evidence
            ),
            "reason": (
                "Conflicting employer statements require "
                "verification rather than a mandatory "
                "credential conclusion."
            ),
        })


    # Reconcile individual credential skill gaps.

    for gap in working:

        credential = get_individual_credential(gap)

        if not credential:
            continue

        related = [
            requirement
            for requirement in requirements
            if credential
            in requirement["certifications"]
        ]

        ambiguous = [
            requirement
            for requirement in related
            if requirement["kind"]
            not in {"individual", "any_of"}
        ]

        # Mixed and open alternatives cannot safely
        # be reduced to individual credential ownership.

        if ambiguous:
            continue

        if related:

            covered = True
            targets = []
            evidence = []

            for requirement in related:

                evidence.extend(
                    requirement["job_evidence"]
                )

                if requirement["kind"] == "individual":

                    for option in requirement["certifications"]:

                        evidence.extend(
                            exclusions.get(option, [])
                        )

                matching = [
                    item for item in specialized
                    if item.requirement
                    == requirement["requirement"]
                ]

                if len(matching) == 1:

                    targets.append(matching[0])
                    continue

                if len(matching) > 1:

                    covered = False
                    break

                assessments = [
                    assess_student_certification(
                        profile,
                        option,
                    )
                    for option
                    in requirement["certifications"]
                ]

                documented = any(
                    item["status"] == "documented"
                    for item in assessments
                )

                if not documented:

                    covered = False
                    break

            if not covered:
                continue

            for target in targets:

                merge_gap_evidence(
                    target,
                    gap,
                )

                if (
                    gap.requirement_level in {'required', 'preferred'}
                    and target.requirement_level in {'required', 'preferred'}
                    and gap.requirement_level != target.requirement_level
                ):
                    adjustments.append({
                        'type': 'credential_requirement_level_discrepancy',
                        'gap_id': gap.gap_id,
                        'retained_gap_id': target.gap_id,
                        'structured_requirement_level': gap.requirement_level,
                        'certification_requirement_level': target.requirement_level,
                        'source_text': unique_texts(target.job_evidence),
                        'reason': 'Structured skills and certification wording disagree.',
                    })
                    target.requirement_level = 'unknown'
                    target.priority = 'medium'
                    target.evidence_status = 'unverified'
                    target.unresolved_constraints = unique_texts(
                        target.unresolved_constraints
                        + ['credential_requirement_level_discrepancy']
                    )
                    target.explanation = (
                        'The structured skill requirements and certification wording disagree. '
                        'The credential requirement level requires clarification.'
                    )

            removed_ids.add(gap.gap_id)

            adjustments.append({
                "type": (
                    "credential_gap_consolidated"
                    if targets
                    else "documented_credential_requirement"
                ),
                "gap_id": gap.gap_id,
                "credential": credential,
                "retained_gap_ids": unique_texts([
                    target.gap_id
                    for target in targets
                ]),
                "source_text": unique_texts(
                    evidence + gap.job_evidence
                ),
                "reason": (
                    "The specialized certification "
                    "assessment accounts for this "
                    "credential requirement."
                ),
            })

            continue


        # Exclude a credential only when no active
        # specialized requirement remains.

        exclusion_evidence = exclusions.get(
            credential,
            [],
        )

        future_evidence = future_credentials.get(
            credential,
            [],
        )

        if exclusion_evidence or future_evidence:

            removed_ids.add(gap.gap_id)

            adjustments.append({
                "type": (
                    "credential_not_required"
                    if exclusion_evidence
                    else "future_credential_objective"
                ),
                "gap_id": gap.gap_id,
                "credential": credential,
                "retained_gap_ids": [],
                "source_text": unique_texts(
                    exclusion_evidence
                    + future_evidence
                    + gap.job_evidence
                ),
                "reason": (
                    "The posting does not establish "
                    "a current credential ownership "
                    "requirement."
                ),
            })
            
                # Reconcile narrowly scoped mixed alternatives.

    for requirement in requirements:

        if requirement["kind"] != "mixed":
            continue

        statement = normalize_text(
            requirement["requirement"]
        )

        credentials = requirement["certifications"]

        if len(credentials) != 1:
            continue

        if requirement["requirement_level"] != "required":
            continue

        credential = credentials[0]

        pattern = (
            rf"{re.escape(credential)}"
            r"(?:\s+certification)?"
            r"\s+or\s+"
            r"(?:knowledge of|familiarity with|understanding of)"
            r"\s+(.+?)"
            r"\s+is required[.!]?"
        )

        match = re.fullmatch(
            pattern,
            statement,
            re.IGNORECASE,
        )

        if not match:
            continue

        technical_skill = normalize_text(match.group(1))

        if re.search(
            r"\b(?:and|or|but|however|unless)\b",
            technical_skill,
            re.IGNORECASE,
        ):
            continue

        options = {
            credential.casefold(),
            technical_skill.casefold(),
        }

        structured_skills = {
            skill.casefold()
            for skill in unique_texts(
                job.get("required_skills", [])
            )
        }

        if not options.issubset(structured_skills):
            continue

        other_statements = []

        for field in (
            "qualifications",
            "responsibilities",
            "job_description",
            "education_requirements",
            "experience_requirements",
        ):
            other_statements.extend(
                unique_texts(job.get(field))
            )

        independent_evidence = [
            text for text in other_statements
            if normalize_text(text).casefold()
            != statement.casefold()
            and any(
                re.search(
                    rf"(?<!\w){re.escape(option)}(?!\w)",
                    text,
                    re.IGNORECASE,
                )
                for option in options
            )
        ]

        if independent_evidence:
            continue

        targets = [
            gap for gap in specialized
            if gap.requirement == requirement["requirement"]
        ]

        if len(targets) != 1:
            continue

        target = targets[0]

        related_gaps = [
            gap for gap in working
            if gap.component == "required_skills"
            and not gap.alternative_options
            and gap.requirement.casefold() in options
            and gap.gap_id not in removed_ids
        ]

        if not related_gaps:
            continue

        target.alternative_options = [
            credential,
            technical_skill,
        ]

        target.skill_type = "mixed"
        target.priority = "medium"
        target.evidence_status = "unverified"

        target.unresolved_constraints = unique_texts(
            target.unresolved_constraints
            + ["mixed_alternative_evidence_unverified"]
        )

        target.explanation = (
            "The employer specifies alternative ways "
            "to satisfy this requirement. Evidence for "
            "either option requires assessment rather "
            "than treating both as mandatory deficiencies."
        )
        
                # Preserve evidence for the technical alternative,
        # even when no separate skill gap was generated.

        technical_assessment = assess_skill_evidence(
            profile,
            technical_skill,
        )

        for evidence in technical_assessment["student_evidence"]:

            if evidence not in target.student_evidence:

                target.student_evidence.append(
                    deepcopy(evidence)
                )

        if technical_assessment["evidence_level"] == "practical_support":

            target.unresolved_constraints = unique_texts(
                target.unresolved_constraints
                + ["technical_alternative_practical_support"]
            )

            target.explanation = (
                "The employer permits either certification "
                "or technical knowledge. The student profile "
                "contains practical evidence supporting the "
                "technical alternative. The required depth "
                "of knowledge remains subject to verification."
            )

        for gap in related_gaps:

            target.job_evidence = unique_texts(
                target.job_evidence + gap.job_evidence
            )

            for evidence in gap.student_evidence:
                if evidence not in target.student_evidence:
                    target.student_evidence.append(
                        deepcopy(evidence)
                    )

            removed_ids.add(gap.gap_id)

            adjustments.append({
                "type": "mixed_alternative_gap_consolidated",
                "gap_id": gap.gap_id,
                "retained_gap_id": target.gap_id,
                "alternative_options": [
                    credential,
                    technical_skill,
                ],
                "source_text": [statement],
                "reason": (
                    "The employer explicitly permits "
                    "alternative ways to satisfy "
                    "the requirement."
                ),
            })


    reconciled = [
        gap for gap in working
        if gap.gap_id not in removed_ids
    ]

    # Revalidate every resulting schema item.

    reconciled = [
        SkillGapItem.model_validate(
            gap.model_dump()
        )
        for gap in reconciled
    ]

    return {
        "gaps": sort_gaps(reconciled),
        "adjustments": adjustments,
    }
def reconcile_education_experience_gaps(gaps):
    """Consolidate explicitly shared education-experience alternatives."""

    if not isinstance(gaps, list):
        raise ValueError("Gaps must be a list.")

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
            "Input gap identifiers must be unique."
        )

    working = deepcopy(gaps)

    adjustments = []
    removed_ids = set()

    for target in working:

        if target.component != "qualifications":
            continue

        statement = normalize_text(
            target.requirement
        )

        pattern = (
            r"((?:a\s+)?"
            r"(?:bachelor(?:'s)?|master(?:'s)?|"
            r"associate(?:'s)?|doctoral)\s+degree)"
            r"\s+or\s+"
            r"(equivalent\s+"
            r"(?:(?:professional|work|practical|"
            r"relevant)\s+)?experience)"
            r"\s+is required[.!]?"
        )

        match = re.fullmatch(
            pattern,
            statement,
            re.IGNORECASE,
        )

        if not match:
            continue

        related = [
            gap for gap in working
            if gap.component in {
                "education",
                "experience",
            }
            and normalize_text(
                gap.requirement
            ).casefold() == statement.casefold()
            and "equivalent_experience"
            in gap.unresolved_constraints
            and gap.gap_id not in removed_ids
        ]
        
        if related:
            
            if len(related) != 2:
                continue
            
            if {
                gap.component for gap in related
                
                } != {"education", "experience"}:
                continue

        if any(
            gap.evidence_status == "confirmed_mismatch"
            or gap.priority == "critical"
            or gap.alternative_options
            for gap in [target] + related
        ):
            continue

        options = [
            normalize_text(match.group(1)),
            normalize_text(match.group(2)),
        ]

        target.alternative_options = options
        target.requirement_level = "required"
        target.priority = "medium"
        target.evidence_status = "unverified"

        target.explanation = (
            "The employer accepts either an education "
            "qualification or equivalent experience. "
            "The available evidence does not conclusively "
            "establish whether either pathway satisfies "
            "the requirement. These alternatives should "
            "not be treated as separate mandatory "
            "deficiencies."
        )

        target.role_importance = (
            "Clarifying either accepted qualification "
            "pathway may help establish suitability "
            "for the selected role."
        )
        
        if not related:
            adjustments.append({
        "type": (
            "education_experience_alternative_recognized"
        ),
        "gap_id": target.gap_id,
        "retained_gap_id": target.gap_id,
        "alternative_options": options.copy(),
        "source_text": [statement],
        "reason": (
            "The standalone qualification explicitly "
            "permits education or equivalent experience "
            "as alternative pathways."
        ),
    })
            

        for gap in related:

            merge_gap_evidence(target, gap)

            removed_ids.add(gap.gap_id)

            adjustments.append({
                "type": (
                    "education_experience_alternative_consolidated"
                ),
                "gap_id": gap.gap_id,
                "retained_gap_id": target.gap_id,
                "alternative_options": options.copy(),
                "source_text": [statement],
                "reason": (
                    "Education and equivalent experience "
                    "are alternative qualification pathways."
                ),
            })

        target.unresolved_constraints = unique_texts(
            target.unresolved_constraints
            + ["alternative_qualification_unverified"]
        )

    reconciled = [
        SkillGapItem.model_validate(
            gap.model_dump()
        )
        for gap in working
        if gap.gap_id not in removed_ids
    ]

    return {
        "gaps": sort_gaps(reconciled),
        "adjustments": adjustments,
    }