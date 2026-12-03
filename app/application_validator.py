
from collections import Counter

from app.application_schema import (
    ApplicationValidation,
)

from app.application_evidence import (
    normalize_text,
    has_uncertain_skill_context,
)

from app.resume_customizer import (
    improve_bullet_text,
    render_resume_text,
    SECTION_HEADINGS,
    get_target_role,
)

from app.cover_letter_generator import (
    generate_cover_letter,
    render_cover_letter_text,
)


SAFE_VERB_REPLACEMENTS = {
    "Made": "Created",
    "Built": "Developed",
    "Created": "Developed",
    "Helped": "Assisted",
}


def get_safe_bullet_variants(text):
    original = improve_bullet_text(text)

    variants = [original]

    if has_uncertain_skill_context(original):
        return variants

    for source, replacement in (
        SAFE_VERB_REPLACEMENTS.items()
    ):
        prefix = source + " "

        if original.startswith(prefix):
            rewritten = (
                replacement
                + original[len(source):]
            )

            variants.append(rewritten)

    return list(dict.fromkeys(variants))


def is_safe_bullet_rewrite(
    original_text,
    suggested_text,
):
    return normalize_text(
        suggested_text
    ) in get_safe_bullet_variants(
        original_text
    )


def validate_application_materials(
    resume,
    cover_letter,
    evidence_report,
    job,
    tone="professional",
    expected_contact=None,
):
    issues = []
    warnings = []
    checked_claims = 0

    evidence_lookup = {
        item.evidence_id: item
        for item in evidence_report.evidence
    }

    if len(evidence_lookup) != len(
        evidence_report.evidence
    ):
        issues.append(
            "Duplicate evidence identifiers."
        )

    if expected_contact is not None:
        if resume.contact != expected_contact:
            issues.append(
                "Candidate contact information changed."
            )

    if resume.target_role != get_target_role(job):
        issues.append(
            "Resume target role does not match "
            "the selected internship."
        )

    used_evidence_ids = []
    used_sections = []

    for section in resume.sections:
        used_sections.append(section.section)

        if section.heading != SECTION_HEADINGS.get(
            section.section
        ):
            issues.append(
                f"Unexpected section heading: "
                f"{section.heading}"
            )

        for bullet in section.bullets:
            checked_claims += 1

            if len(bullet.evidence_ids) != 1:
                issues.append(
                    "Resume bullet must reference "
                    "exactly one original evidence item."
                )
                continue

            evidence_id = bullet.evidence_ids[0]

            item = evidence_lookup.get(evidence_id)

            if item is None:
                issues.append(
                    f"Unknown evidence: {evidence_id}"
                )
                continue

            used_evidence_ids.append(evidence_id)

            if item.section != section.section:
                issues.append(
                    f"Evidence placed in an incorrect "
                    f"section: {evidence_id}"
                )

            if bullet.original_text != item.text:
                issues.append(
                    f"Original evidence was modified: "
                    f"{evidence_id}"
                )

            if not is_safe_bullet_rewrite(
                item.text,
                bullet.suggested_text,
            ):
                issues.append(
                    f"Unsupported bullet transformation: "
                    f"{evidence_id}"
                )

    if len(used_sections) != len(
        set(used_sections)
    ):
        issues.append(
            "Duplicate resume sections detected."
        )

    if Counter(used_evidence_ids) != Counter(
        evidence_lookup.keys()
    ):
        issues.append(
            "Original resume evidence was omitted "
            "or duplicated."
        )

    expected_resume_text = render_resume_text(
        resume.contact,
        resume.sections,
    )

    if resume.plain_text != expected_resume_text:
        issues.append(
            "Resume plain text does not match "
            "its validated structured content."
        )

    # Cover letter paragraphs must originate
    # from the trusted deterministic generator.

    trusted_letter = generate_cover_letter(
        resume.contact,
        evidence_report,
        job,
        tone=tone,
    )

    trusted_paragraphs = Counter(
        (
            paragraph.text,
            tuple(paragraph.evidence_ids),
        )
        for paragraph in trusted_letter.paragraphs
    )

    actual_paragraphs = Counter(
        (
            paragraph.text,
            tuple(paragraph.evidence_ids),
        )
        for paragraph in cover_letter.paragraphs
    )

    if trusted_paragraphs != actual_paragraphs:
        issues.append(
            "Cover letter contains unauthorized "
            "content or missing paragraphs."
        )

    for paragraph in cover_letter.paragraphs:
        checked_claims += 1

        for evidence_id in paragraph.evidence_ids:
            item = evidence_lookup.get(evidence_id)

            if item is None:
                issues.append(
                    f"Unknown cover letter evidence: "
                    f"{evidence_id}"
                )

            elif has_uncertain_skill_context(
                item.text
            ):
                issues.append(
                    "Uncertain evidence used as "
                    "a cover letter qualification."
                )

    if (
        cover_letter.subject != trusted_letter.subject
        or cover_letter.salutation
        != trusted_letter.salutation
        or cover_letter.closing
        != trusted_letter.closing
    ):
        issues.append(
            "Cover letter identity or target "
            "information was modified."
        )

    if cover_letter.paragraphs:
        if (
            cover_letter.paragraphs[0]
            != trusted_letter.paragraphs[0]
            or cover_letter.paragraphs[-1]
            != trusted_letter.paragraphs[-1]
        ):
            issues.append(
                "Cover letter opening or closing "
                "paragraph was misplaced."
            )

    expected_letter_text = render_cover_letter_text(
        cover_letter.subject,
        cover_letter.salutation,
        cover_letter.paragraphs,
        cover_letter.closing,
    )

    if cover_letter.plain_text != expected_letter_text:
        issues.append(
            "Cover letter plain text does not match "
            "its validated structured content."
        )

    if evidence_report.unsupported_keywords:
        warnings.append(
            "Unsupported internship keywords were "
            "not promoted to established qualifications: "
            + ", ".join(
                evidence_report.unsupported_keywords
            )
        )

    if any(
        has_uncertain_skill_context(item.text)
        for item in evidence_report.evidence
    ):
        warnings.append(
            "The original resume contains learning "
            "or uncertain skill statements. "
            "Review these before submission."
        )

    warnings.append(
        "Validation checks consistency with available "
        "extracted evidence, not independent "
        "verification of student qualifications."
    )

    return ApplicationValidation(
        passed=not issues,
        checked_claims=checked_claims,
        issues=list(dict.fromkeys(issues)),
        warnings=warnings,
    )
