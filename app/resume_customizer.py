
from app.application_schema import (
    ApplicationEvidenceReport,
    CandidateContact,
    TailoredBullet,
    TailoredResume,
    TailoredResumeSection,
)

from app.application_evidence import (
    normalize_text,
    has_uncertain_skill_context,
)


SECTION_HEADINGS = {
    "professional_summary": "Professional Summary",
    "skills": "Technical and Professional Skills",
    "experience": "Experience",
    "projects": "Projects",
    "education": "Education",
    "certifications": "Certifications",
    "awards": "Awards and Achievements",
    "languages": "Languages",
}


DEFAULT_SECTION_ORDER = (
    "professional_summary",
    "skills",
    "experience",
    "projects",
    "education",
    "certifications",
    "awards",
    "languages",
)


def get_target_role(job):
    if not isinstance(job, dict):
        raise ValueError("Job must be a dictionary.")

    title = normalize_text(
        job.get("job_title") or job.get("title")
    )

    if not title:
        raise ValueError("Job title is missing.")

    return title


def group_resume_evidence(evidence_report):
    if not isinstance(
        evidence_report,
        ApplicationEvidenceReport,
    ):
        raise ValueError("Invalid evidence report.")

    grouped = {
        section: []
        for section in DEFAULT_SECTION_ORDER
    }

    for item in evidence_report.evidence:
        grouped[item.section].append(item)

    for section in grouped:
        if section == "skills":
            grouped["skills"].sort(
                key=lambda item: -item.relevance_score
            )

    return grouped


def prioritize_resume_sections(grouped):
    positions = {
        section: index
        for index, section
        in enumerate(DEFAULT_SECTION_ORDER)
    }

    def section_priority(section):
        items = grouped[section]

        highest_score = max(
            (
                item.relevance_score
                for item in items
            ),
            default=0,
        )

        return (
            -highest_score,
            positions[section],
        )

    available = [
        section
        for section in DEFAULT_SECTION_ORDER
        if grouped[section]
    ]

    ordered = []

    if "professional_summary" in available:
        ordered.append("professional_summary")
        available.remove("professional_summary")

    ordered.extend(
        sorted(
            available,
            key=section_priority,
        )
    )

    return ordered


def improve_bullet_text(text):
    """
    Apply conservative formatting improvements.

    Do not introduce action verbs, achievements,
    metrics or responsibilities absent from evidence.
    """

    cleaned = normalize_text(text)

    for marker in ("• ", "- ", "* "):
        if cleaned.startswith(marker):
            cleaned = cleaned[len(marker):].strip()
            break

    return cleaned or normalize_text(text)


def build_improvement_reason(item):
    if has_uncertain_skill_context(item.text):
        return (
            "Preserved the original learning or "
            "uncertainty context. Do not present "
            "this statement as established proficiency."
        )

    matches = (
        item.matched_required_skills
        + item.matched_preferred_skills
    )

    if matches:
        return (
            "Prioritized documented evidence relevant "
            "to the selected internship: "
            + ", ".join(matches)
            + ". Original factual meaning preserved."
        )

    return (
        "Retained existing resume information "
        "without introducing unsupported claims."
    )


def create_tailored_bullet(item):
    return TailoredBullet(
        original_text=item.text,
        suggested_text=improve_bullet_text(
            item.text
        ),
        evidence_ids=[item.evidence_id],
        improvement_reason=build_improvement_reason(
            item
        ),
    )


def build_tailored_sections(evidence_report):
    grouped = group_resume_evidence(
        evidence_report
    )

    section_order = prioritize_resume_sections(
        grouped
    )

    sections = []

    for section in section_order:
        bullets = [
            create_tailored_bullet(item)
            for item in grouped[section]
        ]

        sections.append(
            TailoredResumeSection(
                section=section,
                heading=SECTION_HEADINGS[section],
                bullets=bullets,
            )
        )

    return sections


def render_resume_text(contact, sections):
    lines = [contact.full_name]

    contact_details = [
        value
        for value in (
            contact.email,
            contact.phone,
            contact.location,
        )
        if value
    ]

    if contact_details:
        lines.append(
            " | ".join(contact_details)
        )

    for section in sections:
        lines.append("")
        lines.append(section.heading.upper())

        for bullet in section.bullets:
            if section.section == "professional_summary":
                lines.append(bullet.suggested_text)
            else:
                lines.append(
                    f"- {bullet.suggested_text}"
                )

    return "\n".join(lines).strip()


def generate_tailored_resume(
    contact,
    evidence_report,
    job,
):
    if not isinstance(contact, CandidateContact):
        raise ValueError(
            "Invalid candidate contact information."
        )

    target_role = get_target_role(job)

    sections = build_tailored_sections(
        evidence_report
    )

    if not sections:
        raise ValueError(
            "No resume evidence available "
            "for customization."
        )

    plain_text = render_resume_text(
        contact,
        sections,
    )

    return TailoredResume(
        contact=contact,
        target_role=target_role,
        sections=sections,
        plain_text=plain_text,
    )
