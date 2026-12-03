import re

from app.application_schema import (
    ApplicationEvidenceReport,
    CandidateContact,
    CoverLetterParagraph,
    TailoredCoverLetter,
)

from app.application_evidence import (
    normalize_text,
    has_uncertain_skill_context,
)

from app.resume_customizer import get_target_role


VALID_TONES = {
    "professional",
    "concise",
    "enthusiastic",
}


def get_company_name(job):
    company = normalize_text(
        job.get("company")
    )

    if not company:
        raise ValueError(
            "Company name is missing."
        )

    return company


def is_action_statement(text):
    text = normalize_text(text)

    return bool(
        re.match(
            r"^(Developed|Built|Created|Designed|"
            r"Implemented|Performed|Trained|Evaluated|"
            r"Deployed|Completed|Worked|Gained|"
            r"Contributed|Collaborated|Conducted|"
            r"Analyzed|Tested|Integrated|Participated)\b",
            text,
            flags=re.IGNORECASE,
        )
    )


def is_complete_action_statement(text):
    text = normalize_text(text)

    return (
        is_action_statement(text)
        and len(text.split()) >= 5
        and text.endswith(".")
        and not has_uncertain_skill_context(text)
    )


def select_cover_letter_evidence(
    evidence_report,
    section,
    limit=2,
):
    candidates = [
        item
        for item in evidence_report.evidence
        if (
            item.section == section
            and item.relevance_score > 0
            and not has_uncertain_skill_context(
                item.text
            )
        )
    ]

    if section in {"projects", "experience"}:
        action_candidates = [
            item
            for item in candidates
            if is_complete_action_statement(
                item.text
            )
        ]

        if action_candidates:
            candidates = action_candidates

    candidates.sort(
        key=lambda item: -item.relevance_score
    )

    return candidates[:limit]


def build_opening_paragraph(role, company, tone):
    openings = {
        "professional": (
            f"I am writing to express my interest "
            f"in the {role} position at {company}. "
            "I would welcome the opportunity to "
            "contribute my existing skills while "
            "continuing to develop professionally."
        ),
        "concise": (
            f"I would like to apply for the "
            f"{role} position at {company}."
        ),
        "enthusiastic": (
            f"I am excited to apply for the "
            f"{role} position at {company}. "
            "I look forward to the possibility "
            "of contributing and learning "
            "through this opportunity."
        ),
    }

    return CoverLetterParagraph(
        text=openings[tone],
        evidence_ids=[],
    )



def build_skill_paragraph(evidence_report):
    supported = [
        keyword
        for keyword in evidence_report.keywords
        if keyword.supported
        and keyword.evidence_ids
    ]

    if not supported:
        return None

    supported = supported[:6]

    skills = [
        keyword.keyword
        for keyword in supported
    ]

    evidence_ids = list(
        dict.fromkeys(
            evidence_id
            for keyword in supported
            for evidence_id in keyword.evidence_ids
        )
    )

    return CoverLetterParagraph(
        text=(
            "My resume highlights "
            + (
                ", ".join(skills[:-1])
                + " and "
                + skills[-1]
                if len(skills) > 1
                else skills[0]
            )
            + ". These areas are relevant to the "
            "requirements and preferences outlined "
            "in the internship description."
        ),
        evidence_ids=evidence_ids,
    )



def build_record_paragraph(items, introduction):
    if not items:
        return None

    statements = []

    for item in items:
        statement = normalize_text(
            item.text
        ).rstrip(".")

        if is_complete_action_statement(
            item.text
        ):
            sentence = (
                "I "
                + statement[0].lower()
                + statement[1:]
                + "."
            )
        else:
            sentence = (
                f'My resume includes "{statement}".'
            )

        statements.append(sentence)

    if all(
        is_complete_action_statement(item.text)
        for item in items
    ):
        text = " ".join(statements)
    else:
        text = (
            introduction.rstrip(":")
            + ". "
            + " ".join(statements)
        )

    return CoverLetterParagraph(
        text=text,
        evidence_ids=[
            item.evidence_id
            for item in items
        ],
    )


def build_closing_paragraph(tone):
    closings = {
        "professional": (
            "Thank you for considering my "
            "application. I would appreciate "
            "the opportunity to discuss how "
            "my background aligns with the "
            "needs of your team."
        ),
        "concise": (
            "Thank you for your consideration. "
            "I welcome the opportunity to "
            "discuss my application."
        ),
        "enthusiastic": (
            "Thank you for reviewing my "
            "application. I would be delighted "
            "to discuss how I could contribute "
            "to your team and grow through "
            "this opportunity."
        ),
    }

    return CoverLetterParagraph(
        text=closings[tone],
        evidence_ids=[],
    )


def render_cover_letter_text(
    subject,
    salutation,
    paragraphs,
    closing,
):
    parts = [
        subject,
        salutation,
    ]

    parts.extend(
        paragraph.text
        for paragraph in paragraphs
    )

    parts.append(closing)

    return "\n\n".join(parts)


def generate_cover_letter(
    contact,
    evidence_report,
    job,
    tone="professional",
):
    if not isinstance(contact, CandidateContact):
        raise ValueError(
            "Invalid candidate contact information."
        )

    if not isinstance(
        evidence_report,
        ApplicationEvidenceReport,
    ):
        raise ValueError(
            "Invalid evidence report."
        )

    if tone not in VALID_TONES:
        raise ValueError(
            "Unsupported cover letter tone."
        )

    role = get_target_role(job)
    company = get_company_name(job)

    subject = f"Application for {role}"
    salutation = "Dear Hiring Manager,"

    paragraphs = [
        build_opening_paragraph(
            role,
            company,
            tone,
        )
    ]

    skill_paragraph = build_skill_paragraph(
        evidence_report
    )

    if skill_paragraph:
        paragraphs.append(skill_paragraph)

    for section, introduction in (
        (
            "projects",
            "Relevant project evidence from "
            "my resume includes:",
        ),
        (
            "experience",
            "My documented experience includes:",
        ),
        (
            "education",
            "My relevant educational background "
            "includes:",
        ),
    ):
        items = select_cover_letter_evidence(
            evidence_report,
            section,
            limit=1 if tone == "concise" else 2,
        )

        paragraph = build_record_paragraph(
            items,
            introduction,
        )

        if paragraph:
            paragraphs.append(paragraph)

    paragraphs.append(
        build_closing_paragraph(tone)
    )

    closing = (
        f"Sincerely,\n{contact.full_name}"
    )

    plain_text = render_cover_letter_text(
        subject,
        salutation,
        paragraphs,
        closing,
    )

    return TailoredCoverLetter(
        subject=subject,
        salutation=salutation,
        paragraphs=paragraphs,
        closing=closing,
        plain_text=plain_text,
    )
