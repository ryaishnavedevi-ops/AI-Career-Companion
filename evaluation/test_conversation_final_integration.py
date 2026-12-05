import unittest
from copy import deepcopy
from app.resume_evidence_normalizer import normalize_resume_evidence
from app.conversation_tools import execute_tools
from app.conversation_schema import ConversationIntent

class StructuredResumeTests(unittest.TestCase):
    def test_adapter_both_agents(self):
        resume = {'education': [{'degree': 'Bachelor of Science', 'institution': 'Example University', 'year': 2026}], 'projects': [{'title': 'API', 'technologies': ['Python'], 'description': ['Built API']}], 'skills': ['Python'], 'awards': [None]}
        original = deepcopy(resume)
        def service(**kwargs):
            from app.application_evidence import validate_inputs
            from app.interview_context import validate_context_inputs
            for validate in (validate_inputs, validate_context_inputs):
                validate(kwargs['profile'], kwargs['extracted_data'], kwargs['job'])
            self.assertEqual(kwargs['extracted_data']['education'], ['degree: Bachelor of Science; institution: Example University; year: 2026'])
            return {'ok': True}
        results = execute_tools([ConversationIntent(name=n, job_ids=['1']) for n in ('generate_cover_letter','prepare_interview')], {'candidate_id':'c','resume_id':'r'}, resume, contact={}, services={'load_job':lambda j:{'job_id':j,'company':'Example','job_title':'Intern'}, 'application':service,'interview':service})
        self.assertEqual([r.status for r in results], ['success','success'])
        self.assertEqual(resume, original)
    def test_strings_and_missing(self):
        self.assertEqual(normalize_resume_evidence({'skills':['Python','Python',None]})['skills'], ['Python'])
        self.assertEqual(normalize_resume_evidence({})['education'], [])
    def test_invalid_section(self):
        with self.assertRaises(ValueError):
            normalize_resume_evidence({'education':'degree'})
