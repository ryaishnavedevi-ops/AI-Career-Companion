import unittest
from app.conversation_context import ConversationStore, remember_recommendations, remember_discussion
from app.conversation_schema import InternshipReference
from app.conversation_intent import detect_intents, interpret_message, resolve_references

class TestIntent(unittest.TestCase):
    def setUp(self):
        self.a = InternshipReference(job_id='101', company='Adobe', job_title='Software Engineer Intern')
        self.b = InternshipReference(job_id='102', company='Granite', job_title='Cloud Intern')
        self.c = remember_recommendations(ConversationStore().create('c','r'), [self.a,self.b])

    def test_intents(self):
        examples = {'recommend_internships':'Find internships suitable for me','explain_match':'Why am I suitable for this role?', 'analyze_skill_gap':'What skills am I missing?', 'improvement_plan':'What projects should I build?', 'customize_resume':'Tailor my resume', 'generate_cover_letter':'Write a cover letter for it', 'prepare_interview':'Prepare me for the interview', 'job_information':'What are its requirements?', 'compare_internships':'Compare the first two', 'career_advice':'Which one should I prioritize?', 'general_conversation':'Hello'}
        for intent, message in examples.items():
            with self.subTest(intent=intent):
                self.assertEqual(detect_intents(message), [intent])

    def test_combined(self):
        result = interpret_message('Tailor my resume and prepare interview questions for the second internship',self.c)
        self.assertEqual([r.name for r in result], ['customize_resume','prepare_interview'])
        self.assertTrue(all(r.job_ids == ['102'] for r in result))

    def test_first_two(self):
        self.assertEqual(interpret_message('Compare the first two',self.c)[0].job_ids,['101','102'])

    def test_named(self):
        self.assertEqual(resolve_references('Adobe',self.c),(['101'],None))

    def test_id(self):
        self.assertEqual(resolve_references('job ID 102',self.c),(['102'],None))

    def test_active(self):
        c=remember_discussion(self.c,self.a)
        self.assertEqual(resolve_references('that role',c),(['101'],None))

    def test_invalid_id(self):
        c=remember_discussion(self.c,self.a)
        self.assertTrue(resolve_references('job ID 999',c)[1])

    def test_invalid_position(self):
        self.assertTrue(resolve_references('third internship',self.c)[1])

    def test_ambiguous(self):
        self.assertTrue(resolve_references('that role',self.c)[1])

    def test_duplicate_company(self):
        other=InternshipReference(job_id='103',company='Adobe',job_title='Design Intern')
        self.assertTrue(resolve_references('Adobe',self.c,[other])[1])

    def test_title(self):
        self.assertEqual(resolve_references('Cloud Intern',self.c),(['102'],None))

    def test_compare_named(self):
        self.assertEqual(resolve_references('Adobe versus Granite',self.c,multiple=True),(['101','102'],None))

    def test_compare_needs_two(self):
        self.assertTrue(resolve_references('compare Adobe',self.c,multiple=True)[1])

    def test_single_needs_one(self):
        self.assertTrue(resolve_references('Adobe and Granite',self.c)[1])

    def test_no_mutation(self):
        before=self.c.model_dump()
        interpret_message('Compare the first two',self.c)
        self.assertEqual(before,self.c.model_dump())

if __name__ == '__main__':
    unittest.main(verbosity=2)
