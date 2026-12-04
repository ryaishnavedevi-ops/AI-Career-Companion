
import unittest

from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from app.student_profile_builder import (
    build_student_profile,
)

from app.interview_agent import (
    generate_interview_preparation,
)

from app.interview_schema import (
    InterviewResponse,
)

from app.interview_validator import (
    validate_interview_preparation,
)


class TestInterviewAgent(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.resume = {
            "skills": [
                "Programming Languages: Python, Java",
                "Version Control: Git",
                "Communication",
            ],
            "projects": [
                "Flask Web Application",
                "Academic Project",
                "Python, Flask",
                "Built a Flask application using Python.",
            ],
            "experience": [
                "Example Software Company",
                "Software Development Internship",
                "Software Development Intern",
                "June 2026 - August 2026",
                "Developed and tested Python applications.",
                "Example Analytics Company",
                "Data Analytics Internship",
                "Data Analytics Intern",
                "January 2026 - March 2026",
                "Analyzed datasets using Python.",
            ],
            "education": [
                "Bachelor of Computer Science",
                "2023 - 2027",
                "Example University",
                "CGPA: 8.5",
            ],
            "certifications": [],
            "awards": [],
            "languages": [],
        }

        cls.job = {
            "job_id": "TEST-JOB",
            "job_title": "Software Engineering Intern",
            "company": "Example Technologies",
            "domain": "Software Development",
            "location": "Remote",
            "employment_type": "Internship",
            "work_mode": "Remote",
            "job_description": (
                "Develop and test software applications "
                "using Python and Docker."
            ),
            "required_skills": [
                "Python",
                "Docker",
            ],
            "preferred_skills": [
                "Git",
                "Communication",
            ],
            "responsibilities": [
                "Develop software applications.",
                "Test and debug existing applications.",
                "Write technical documentation.",
            ],
            "qualifications": [],
            "education_requirements": None,
            "experience_requirements": None,
        }

        cls.profile = build_student_profile(
            cls.resume,
            candidate_id="TEST-CANDIDATE",
            resume_id="TEST-RESUME",
        )

        cls.baseline = cls.generate()

    @classmethod
    def generate(cls, **kwargs):

        options = {
            "profile": deepcopy(cls.profile),
            "extracted_data": deepcopy(cls.resume),
            "job": deepcopy(cls.job),
            "reference_year": 2026,
            "use_ai": False,
        }

        options.update(kwargs)

        return generate_interview_preparation(
            **options
        )

    def validate(self, **kwargs):

        options = {
            "questions": deepcopy(
                self.baseline.questions
            ),
            "revision_topics": deepcopy(
                self.baseline.revision_topics
            ),
            "evidence": deepcopy(
                self.baseline.evidence
            ),
            "summary": deepcopy(
                self.baseline.summary
            ),
            "expected_question_count": 15,
            "expected_difficulty": "intermediate",
        }

        options.update(kwargs)

        return validate_interview_preparation(
            **options
        )

    # =====================================================
    # 1. Core response and question generation
    # =====================================================

    def test_01_response_model(self):

        self.assertIsInstance(
            self.baseline,
            InterviewResponse,
        )

    def test_02_validation_passes(self):

        self.assertTrue(
            self.baseline.validation.passed
        )

        self.assertFalse(
            self.baseline.validation.issues
        )

    def test_03_default_question_count(self):

        self.assertEqual(
            len(self.baseline.questions),
            15,
        )

    def test_04_default_distribution(self):

        categories = Counter(
            item.category
            for item in self.baseline.questions
        )

        self.assertEqual(
            categories,
            {
                "technical": 5,
                "resume_based": 3,
                "project_based": 3,
                "role_specific": 2,
                "hr_general": 2,
            },
        )

    def test_05_minimum_question_count(self):

        result = self.generate(
            question_count=5
        )

        self.assertEqual(
            len(result.questions),
            5,
        )

        self.assertEqual(
            len({
                item.category
                for item in result.questions
            }),
            5,
        )

        self.assertTrue(
            result.validation.passed
        )

    def test_06_maximum_question_count(self):

        result = self.generate(
            question_count=30
        )

        self.assertEqual(
            len(result.questions),
            30,
        )

        self.assertTrue(
            result.validation.passed
        )

    def test_07_all_difficulty_levels(self):

        for difficulty in (
            "beginner",
            "intermediate",
            "advanced",
        ):

            with self.subTest(
                difficulty=difficulty
            ):

                result = self.generate(
                    difficulty=difficulty
                )

                self.assertTrue(
                    result.validation.passed
                )

                self.assertTrue(
                    all(
                        item.difficulty == difficulty
                        for item in result.questions
                    )
                )

    def test_08_invalid_request_parameters(self):

        invalid_options = [
            {"difficulty": "expert"},
            {"question_count": 4},
            {"question_count": 31},
        ]

        for options in invalid_options:

            with self.subTest(options=options):

                with self.assertRaises(ValueError):

                    self.generate(**options)

    def test_09_unique_questions(self):

        ids = [
            item.question_id
            for item in self.baseline.questions
        ]

        texts = [
            " ".join(
                item.question.casefold().split()
            )
            for item in self.baseline.questions
        ]

        self.assertEqual(
            len(ids),
            len(set(ids)),
        )

        self.assertEqual(
            len(texts),
            len(set(texts)),
        )

    # =====================================================
    # 2. Personalization and preparation quality
    # =====================================================

    def test_10_multiple_experiences_covered(self):

        questions = " ".join(
            item.question.casefold()
            for item in self.baseline.questions
            if item.category == "resume_based"
        )

        self.assertIn(
            "example software company",
            questions,
        )

        self.assertIn(
            "example analytics company",
            questions,
        )

    def test_11_project_personalization(self):

        self.assertTrue(
            any(
                "flask web application"
                in item.question.casefold()
                for item in self.baseline.questions
                if item.category == "project_based"
            )
        )

    def test_12_missing_skill_preparation(self):

        docker_topics = [
            item
            for item in self.baseline.revision_topics
            if item.topic.casefold() == "docker"
        ]

        self.assertTrue(docker_topics)

        self.assertEqual(
            docker_topics[0].priority,
            "high",
        )

        self.assertEqual(
            docker_topics[0].category,
            "technical_skill",
        )

    def test_13_alternative_language_requirement(self):

        job = deepcopy(self.job)

        job["required_skills"] = [
            "Java",
            "C++",
            "JavaScript",
            "Python",
        ]

        job["preferred_skills"] = []

        requirement = (
            "Proficiency and experience with at least "
            "one or more of the following: "
            "Java, C++, JavaScript, Python"
        )

        job["job_description"] = requirement
        job["qualifications"] = [requirement]

        result = self.generate(job=job)

        language_options = {
            "java",
            "c++",
            "javascript",
            "python",
        }

        prioritized = {
            item.topic.casefold()
            for item in result.revision_topics
            if item.category == "technical_skill"
            and item.priority == "high"
            and item.topic.casefold()
            in language_options
        }

        self.assertTrue(
            result.validation.passed
        )

        self.assertTrue(prioritized)

        self.assertLess(
            len(prioritized),
            len(language_options),
        )

        self.assertTrue(
            prioritized.issubset({
                "java",
                "python",
            })
        )

    def test_14_soft_skill_classification(self):

        self.assertTrue(
            any(
                item.topic.casefold()
                == "communication"
                and item.category == "soft_skill"
                for item in self.baseline.revision_topics
            )
        )

    def test_15_technical_preparation_focus(self):

        technical_topics = {
            item.topic
            for item in self.baseline.revision_topics
            if item.category == "technical_skill"
        }

        self.assertTrue(
            technical_topics.intersection(
                self.baseline.summary.preparation_focus
            )
        )

    def test_16_role_question_punctuation(self):

        for item in self.baseline.questions:

            if item.category == "role_specific":

                self.assertNotIn(
                    ".'.",
                    item.question,
                )

    # =====================================================
    # 3. Guidance and revision integrity
    # =====================================================

    def test_17_guidance_completeness(self):

        for item in self.baseline.questions:

            guidance = item.guidance

            self.assertTrue(
                guidance.answer_approach.strip()
            )

            for field in (
                "key_points",
                "preparation_steps",
                "common_mistakes",
            ):

                values = getattr(
                    guidance,
                    field,
                )

                self.assertTrue(values)

                self.assertTrue(
                    all(
                        value.strip()
                        for value in values
                    )
                )

    def test_18_revision_completeness(self):

        self.assertTrue(
            self.baseline.revision_topics
        )

        for item in self.baseline.revision_topics:

            self.assertTrue(
                item.reason.strip()
            )

            self.assertTrue(
                item.concepts_to_review
            )

            self.assertTrue(
                item.practice_tasks
            )

            self.assertTrue(
                item.expected_outcome.strip()
            )

    def test_19_unique_revision_topics(self):

        ids = [
            item.topic_id
            for item in self.baseline.revision_topics
        ]

        keys = [
            (
                item.category,
                " ".join(
                    item.topic.casefold().split()
                ),
            )
            for item in self.baseline.revision_topics
        ]

        self.assertEqual(
            len(ids),
            len(set(ids)),
        )

        self.assertEqual(
            len(keys),
            len(set(keys)),
        )

    def test_20_revision_priority_order(self):

        order = {
            "high": 0,
            "medium": 1,
            "low": 2,
        }

        priorities = [
            order[item.priority]
            for item in self.baseline.revision_topics
        ]

        self.assertEqual(
            priorities,
            sorted(priorities),
        )

    def test_21_evidence_references(self):

        evidence_ids = {
            item.evidence_id
            for item in self.baseline.evidence
        }

        self.assertTrue(evidence_ids)

        for item in (
            self.baseline.questions
            + self.baseline.revision_topics
        ):

            self.assertTrue(
                set(item.evidence_ids)
                .issubset(evidence_ids)
            )

    def test_22_related_question_references(self):

        question_ids = {
            item.question_id
            for item in self.baseline.questions
        }

        for item in self.baseline.revision_topics:

            self.assertTrue(
                set(item.related_question_ids)
                .issubset(question_ids)
            )

    def test_23_summary_consistency(self):

        summary = self.baseline.summary

        self.assertEqual(
            summary.total_questions,
            len(self.baseline.questions),
        )

        self.assertEqual(
            summary.total_revision_topics,
            len(self.baseline.revision_topics),
        )

        self.assertEqual(
            summary.high_priority_topics
            + summary.medium_priority_topics
            + summary.low_priority_topics,
            len(self.baseline.revision_topics),
        )

    # =====================================================
    # 4. Sparse and unstructured resumes
    # =====================================================

    def test_24_empty_resume(self):

        resume = {
            section: []
            for section in self.resume
        }

        profile = build_student_profile(
            resume,
            candidate_id="EMPTY-CANDIDATE",
            resume_id="EMPTY-RESUME",
        )

        result = self.generate(
            profile=profile,
            extracted_data=resume,
        )

        self.assertTrue(
            result.validation.passed
        )

        self.assertEqual(
            len(result.questions),
            15,
        )

        self.assertTrue(
            result.revision_topics
        )

    def test_25_unstructured_resume(self):

        resume = deepcopy(self.resume)

        resume["projects"] = [
            "Personal Flask application",
            "Built a web application using Python.",
        ]

        resume["experience"] = [
            "Software Development Intern",
            "Developed Python applications.",
        ]

        profile = build_student_profile(
            resume,
            candidate_id="RAW-CANDIDATE",
            resume_id="RAW-RESUME",
        )

        result = self.generate(
            profile=profile,
            extracted_data=resume,
        )

        self.assertTrue(
            result.validation.passed
        )

        self.assertTrue(
            any(
                item.category == "project_based"
                for item in result.questions
            )
        )

        self.assertTrue(
            any(
                item.category == "resume_based"
                for item in result.questions
            )
        )

    # =====================================================
    # 5. Negative validator tests
    # =====================================================

    def test_26_duplicate_questions_rejected(self):

        questions = deepcopy(
            self.baseline.questions
        )

        questions[1] = questions[0]

        self.assertFalse(
            self.validate(
                questions=questions
            ).passed
        )

    def test_27_unknown_evidence_rejected(self):

        questions = deepcopy(
            self.baseline.questions
        )

        questions[0].evidence_ids.append(
            "UNKNOWN-EVIDENCE"
        )

        self.assertFalse(
            self.validate(
                questions=questions
            ).passed
        )

    def test_28_unknown_question_reference_rejected(self):

        topics = deepcopy(
            self.baseline.revision_topics
        )

        topics[0].related_question_ids.append(
            "UNKNOWN-QUESTION"
        )

        self.assertFalse(
            self.validate(
                revision_topics=topics
            ).passed
        )

    def test_29_incorrect_summary_rejected(self):

        summary = self.baseline.summary.model_copy(
            update={
                "total_questions": 999
            }
        )

        self.assertFalse(
            self.validate(
                summary=summary
            ).passed
        )

    def test_30_duplicate_revision_rejected(self):

        topics = (
            self.baseline.revision_topics
            + self.baseline.revision_topics[:1]
        )

        self.assertFalse(
            self.validate(
                revision_topics=topics
            ).passed
        )

    def test_31_duplicate_evidence_rejected(self):

        evidence = (
            self.baseline.evidence
            + self.baseline.evidence[:1]
        )

        self.assertFalse(
            self.validate(
                evidence=evidence
            ).passed
        )

    def test_32_incorrect_difficulty_rejected(self):

        questions = deepcopy(
            self.baseline.questions
        )

        questions[0].difficulty = "advanced"

        self.assertFalse(
            self.validate(
                questions=questions
            ).passed
        )

    def test_33_incorrect_count_rejected(self):

        self.assertFalse(
            self.validate(
                questions=self.baseline.questions[:-1]
            ).passed
        )

    # =====================================================
    # 6. Gemini enhancement and fallback
    # =====================================================

    def test_34_ai_disabled(self):

        with patch(
            "app.interview_agent.request_interview_plan"
        ) as mock_ai:

            result = self.generate(
                use_ai=False
            )

        mock_ai.assert_not_called()

        self.assertEqual(
            result.generation_mode,
            "deterministic",
        )

    def test_35_valid_ai_plan(self):

        plan = {
            "question_order": [
                item.question_id
                for item in reversed(
                    self.baseline.questions
                )
            ],
            "revision_order": [
                item.topic_id
                for item in reversed(
                    self.baseline.revision_topics
                )
            ],
        }

        with patch(
            "app.interview_agent.request_interview_plan",
            return_value=plan,
        ):

            result = self.generate(
                use_ai=True
            )

        self.assertEqual(
            result.generation_mode,
            "hybrid",
        )

        self.assertTrue(
            result.validation.passed
        )

        self.assertEqual(
            {
                item.question_id: item.model_dump()
                for item in result.questions
            },
            {
                item.question_id: item.model_dump()
                for item in self.baseline.questions
            },
        )

        self.assertEqual(
            {
                item.topic_id: item.model_dump()
                for item in result.revision_topics
            },
            {
                item.topic_id: item.model_dump()
                for item in self.baseline.revision_topics
            },
        )

        self.assertEqual(
            result.evidence,
            self.baseline.evidence,
        )

    def test_36_ai_failure_fallback(self):

        with patch(
            "app.interview_agent.request_interview_plan",
            side_effect=RuntimeError(
                "Simulated API failure"
            ),
        ):

            result = self.generate(
                use_ai=True
            )

        self.assertEqual(
            result.generation_mode,
            "deterministic",
        )

        self.assertEqual(
            result.questions,
            self.baseline.questions,
        )

        self.assertEqual(
            result.revision_topics,
            self.baseline.revision_topics,
        )

        self.assertTrue(
            result.validation.passed
        )

    def test_37_invalid_ai_plan_fallback(self):

        with patch(
            "app.interview_agent.request_interview_plan",
            return_value={
                "question_order": [
                    "UNKNOWN-QUESTION"
                ],
                "revision_order": [
                    "UNKNOWN-TOPIC"
                ],
            },
        ):

            result = self.generate(
                use_ai=True
            )

        self.assertEqual(
            result.generation_mode,
            "deterministic",
        )

        self.assertEqual(
            result.questions,
            self.baseline.questions,
        )

        self.assertTrue(
            result.validation.passed
        )

    # =====================================================
    # 7. Data integrity and limitations
    # =====================================================

    def test_38_deterministic_reproducibility(self):

        self.assertEqual(
            self.generate(),
            self.baseline,
        )

    def test_39_input_data_unchanged(self):

        profile = deepcopy(self.profile)
        resume = deepcopy(self.resume)
        job = deepcopy(self.job)

        original_profile = deepcopy(profile)
        original_resume = deepcopy(resume)
        original_job = deepcopy(job)

        generate_interview_preparation(
            profile=profile,
            extracted_data=resume,
            job=job,
            use_ai=False,
            reference_year=2026,
        )

        self.assertEqual(
            profile,
            original_profile,
        )

        self.assertEqual(
            resume,
            original_resume,
        )

        self.assertEqual(
            job,
            original_job,
        )

    def test_40_json_serialization(self):

        restored = (
            InterviewResponse.model_validate_json(
                self.baseline.model_dump_json()
            )
        )

        self.assertEqual(
            restored,
            self.baseline,
        )

    def test_41_limitations_disclosed(self):

        limitations = " ".join(
            self.baseline.limitations
        ).casefold()

        self.assertIn(
            "practice questions",
            limitations,
        )

        self.assertIn(
            "historical",
            limitations,
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
