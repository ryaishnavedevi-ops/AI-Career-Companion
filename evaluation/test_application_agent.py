
import unittest

from unittest.mock import patch

from app.application_schema import CandidateContact

from app.application_agent import (
    generate_application_materials,
)

from app.application_ai import (
    apply_customization_plan,
)

from app.application_validator import (
    validate_application_materials,
    is_safe_bullet_rewrite,
)


class ApplicationAgentTests(unittest.TestCase):

    def setUp(self):
        self.profile = {
            "candidate_id": "TEST-CANDIDATE",
            "resume_id": "TEST-RESUME",
            "skills": ["Python", "Git", "Docker"],
        }

        self.data = {
            "skills": ["Python", "Git"],
            "projects": [
                "Flask Web Application",
                "Built a Flask application using Python.",
            ],
            "experience": [
                "Currently learning Docker.",
            ],
            "education": [
                "Bachelor of Computer Science",
            ],
        }

        self.job = {
            "job_id": "TEST-JOB",
            "job_title": "Software Engineering Intern",
            "company": "Test Company",
            "required_skills": ["Python", "Docker"],
            "preferred_skills": ["Git"],
        }

        self.contact = CandidateContact(
            full_name="Test Student",
            email="student@example.com",
        )

        self.result = self.generate()

    def generate(self, use_ai=False, tone="professional"):
        return generate_application_materials(
            self.profile,
            self.data,
            self.job,
            self.contact,
            tone=tone,
            use_ai=use_ai,
        )

    def create_plan(self):
        resume = self.result.tailored_resume
        letter = self.result.cover_letter

        choices = {}

        for section in resume.sections:
            for bullet in section.bullets:
                if bullet.original_text.startswith("Built "):
                    choices[bullet.evidence_ids[0]] = 1

        return {
            "section_order": [
                section.section
                for section in resume.sections
            ],
            "bullet_order": {
                section.section: [
                    bullet.evidence_ids[0]
                    for bullet in section.bullets
                ]
                for section in resume.sections
            },
            "bullet_choices": choices,
            "cover_letter_order": list(
                range(1, len(letter.paragraphs) - 1)
            ),
        }

    def validate(self, resume, letter):
        return validate_application_materials(
            resume,
            letter,
            self.result.evidence_report,
            self.job,
            expected_contact=self.contact,
        )

    def test_deterministic_generation(self):
        self.assertEqual(
            self.result.generation_mode,
            "deterministic",
        )

        self.assertTrue(self.result.validation.passed)

    def test_supported_keywords(self):
        self.assertEqual(
            set(self.result.evidence_report.supported_keywords),
            {"Python", "Git"},
        )

    def test_unsupported_keywords(self):
        self.assertEqual(
            self.result.evidence_report.unsupported_keywords,
            ["Docker"],
        )

    def test_learning_context_preserved(self):
        self.assertIn(
            "Currently learning Docker.",
            self.result.tailored_resume.plain_text,
        )

    def test_unsupported_skill_excluded_from_letter(self):
        self.assertNotIn(
            "Docker",
            self.result.cover_letter.plain_text,
        )

    def test_contact_preserved(self):
        self.assertEqual(
            self.result.tailored_resume.contact,
            self.contact,
        )

    def test_review_required(self):
        self.assertTrue(self.result.review_required)

    def test_all_tones(self):
        for tone in (
            "professional",
            "concise",
            "enthusiastic",
        ):
            with self.subTest(tone=tone):
                result = self.generate(tone=tone)

                self.assertTrue(result.validation.passed)

    def test_invalid_tone(self):
        with self.assertRaises(ValueError):
            self.generate(tone="invalid")

    def test_project_order_preserved(self):
        section = next(
            section
            for section in self.result.tailored_resume.sections
            if section.section == "projects"
        )

        self.assertEqual(
            [bullet.original_text for bullet in section.bullets],
            self.data["projects"],
        )

    def test_safe_rewrite(self):
        self.assertTrue(
            is_safe_bullet_rewrite(
                "Built a Flask application.",
                "Developed a Flask application.",
            )
        )

    def test_invented_achievement(self):
        self.assertFalse(
            is_safe_bullet_rewrite(
                "Built a Flask application.",
                "Built a Flask application serving 10000 users.",
            )
        )

    def test_invented_proficiency(self):
        self.assertFalse(
            is_safe_bullet_rewrite(
                "Currently learning Docker.",
                "Proficient in Docker.",
            )
        )

    def test_invented_certification(self):
        self.assertFalse(
            is_safe_bullet_rewrite(
                "Completed a Python course.",
                "Certified Python Developer.",
            )
        )

    def test_simulated_hybrid_generation(self):
        with patch(
            "app.application_ai.request_customization_plan",
            return_value=self.create_plan(),
        ):
            result = self.generate(use_ai=True)

        self.assertEqual(result.generation_mode, "hybrid")
        self.assertTrue(result.validation.passed)

        self.assertIn(
            "Developed a Flask application using Python.",
            result.tailored_resume.plain_text,
        )

    def test_api_failure_fallback(self):
        with patch(
            "app.application_ai.request_customization_plan",
            side_effect=RuntimeError("Simulated API failure"),
        ):
            result = self.generate(use_ai=True)

        self.assertEqual(
            result.generation_mode,
            "deterministic",
        )

        self.assertTrue(result.validation.passed)

    def test_invalid_plan_fallback(self):
        with patch(
            "app.application_ai.request_customization_plan",
            return_value={"invalid": True},
        ):
            result = self.generate(use_ai=True)

        self.assertEqual(
            result.generation_mode,
            "deterministic",
        )

        self.assertTrue(result.validation.passed)

    def test_unknown_evidence_choice(self):
        plan = self.create_plan()
        plan["bullet_choices"]["FAKE-ID"] = 1

        with self.assertRaises(ValueError):
            apply_customization_plan(
                self.result.tailored_resume,
                self.result.cover_letter,
                plan,
            )

    def test_invalid_variant_index(self):
        plan = self.create_plan()

        evidence_id = next(
            iter(plan["bullet_choices"])
        )

        plan["bullet_choices"][evidence_id] = 999

        with self.assertRaises(ValueError):
            apply_customization_plan(
                self.result.tailored_resume,
                self.result.cover_letter,
                plan,
            )

    def test_duplicate_section(self):
        plan = self.create_plan()

        plan["section_order"].append(
            plan["section_order"][0]
        )

        with self.assertRaises(ValueError):
            apply_customization_plan(
                self.result.tailored_resume,
                self.result.cover_letter,
                plan,
            )

    def test_missing_section(self):
        plan = self.create_plan()
        plan["section_order"].pop()

        with self.assertRaises(ValueError):
            apply_customization_plan(
                self.result.tailored_resume,
                self.result.cover_letter,
                plan,
            )

    def test_ai_cannot_reorder_project_statements(self):
        plan = self.create_plan()
        plan["bullet_order"]["projects"].reverse()

        resume, letter = apply_customization_plan(
            self.result.tailored_resume,
            self.result.cover_letter,
            plan,
        )

        section = next(
            section
            for section in resume.sections
            if section.section == "projects"
        )

        self.assertEqual(
            [bullet.original_text for bullet in section.bullets],
            self.data["projects"],
        )

        self.assertTrue(
            self.validate(resume, letter).passed
        )

    def test_tampered_resume_text(self):
        resume = self.result.tailored_resume.model_copy(
            deep=True
        )

        resume.plain_text += "\nExpert in Kubernetes."

        validation = self.validate(
            resume,
            self.result.cover_letter,
        )

        self.assertFalse(validation.passed)

    def test_tampered_cover_letter(self):
        letter = self.result.cover_letter.model_copy(
            deep=True
        )

        letter.paragraphs[1].text = (
            "I have five years of professional experience."
        )

        validation = self.validate(
            self.result.tailored_resume,
            letter,
        )

        self.assertFalse(validation.passed)

    def test_missing_resume_evidence(self):
        resume = self.result.tailored_resume.model_copy(
            deep=True
        )

        resume.sections[0].bullets.pop()

        validation = self.validate(
            resume,
            self.result.cover_letter,
        )

        self.assertFalse(validation.passed)

    def test_modified_candidate_identity(self):
        resume = self.result.tailored_resume.model_copy(
            deep=True
        )

        resume.contact.full_name = "Different Student"

        validation = self.validate(
            resume,
            self.result.cover_letter,
        )

        self.assertFalse(validation.passed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
