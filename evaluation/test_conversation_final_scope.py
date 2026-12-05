import unittest
from app.conversation_intent import detect_intents
from app.conversation_summary import summarize
from app.conversation_schema import ConversationIntent, ConversationToolResult
from app.skill_gap_agent import build_skill_gap_summary
from app.job_matching_refinement import enrich_student_profile
from app.skill_gap_classifier import assess_skill_evidence

class FinalScope(unittest.TestCase):
    def test_combined_gap(self):
        self.assertEqual(detect_intents('What skills and qualifications am I missing for this internship?'), ['analyze_skill_gap'])
    def test_eligibility(self):
        self.assertEqual(detect_intents('Am I eligible for this internship based on my resume?'), ['analyze_skill_gap'])
    def test_review(self):
        c={'components':{'education':{'status':'partial_match','match_ratio':None},'experience':{'status':'not_specified'},'required_skills':{},'preferred_skills':{}}}
        self.assertTrue(build_skill_gap_summary([],c).eligibility_review_required)
    def test_programming(self):
        p={'skills':['Python'],'skill_evidence':[{'skill':'Python','sources':[{'source':'project_technology','detail':'Python project'}]}]}
        e=enrich_student_profile(p)
        self.assertEqual(assess_skill_evidence(e,'Programming')['evidence_level'],'practical_support')
        self.assertEqual(e,enrich_student_profile(e))
        self.assertEqual(p['skills'],['Python'])
    def test_education_summary(self):
        r=ConversationToolResult(tool='retrieval',status='success',data={'job':{'education_requirements':'Bachelor or equivalent experience'}})
        self.assertIn('Education requirement: Bachelor or equivalent experience',summarize(r,ConversationIntent(name='job_information'),[]))
    def test_eligibility_summary(self):
        r=ConversationToolResult(tool='skill_gap',status='success',data={'summary':{'mandatory_eligibility_mismatch':True}})
        self.assertIn('Mandatory eligibility mismatch',summarize(r,ConversationIntent(name='analyze_skill_gap'),[]))
