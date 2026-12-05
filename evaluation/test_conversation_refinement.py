import unittest
from app.conversation_intent import detect_intents
from app.skill_gap_qualification import is_qualification_boilerplate
from app.conversation_summary import summarize
from app.conversation_schema import ConversationIntent, ConversationToolResult

class TestRefinement(unittest.TestCase):
    def test_apply(self):
        self.assertEqual(detect_intents('Help me apply for the first internship.'), ['generate_cover_letter'])
    def test_information(self):
        self.assertEqual(detect_intents('Tell me more about this internship.'), ['job_information'])
    def test_pay_labels(self):
        for text in ('$42—$42 USD', '$47.50—$47.50 USD', 'CA, NY, CT, NJ', 'All other states', 'Please read more about our benefits offerings here.'):
            self.assertTrue(is_qualification_boilerplate(text), text)
    def test_real_requirements(self):
        for text in ('Statistics', 'Ph.D. student in computer science', 'Must be authorized to work in CA'):
            self.assertFalse(is_qualification_boilerplate(text), text)
    def test_summary(self):
        result = ConversationToolResult(tool='recommendations', status='success', data={'recommendations':[{'job_title':'Dev','company':'Acme','compatibility_score':82.396,'eligibility_review_required':True}]})
        answer = summarize(result, ConversationIntent(name='recommend_internships'), [])
        self.assertIn('82.4', answer)
        self.assertIn('Eligibility is unverified', answer)
        self.assertNotIn('[E1-', answer)
