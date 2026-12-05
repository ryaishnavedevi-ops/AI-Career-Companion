import unittest
from copy import deepcopy
from app.student_profile_builder import build_student_profile
from app.resume_evidence_normalizer import normalize_resume_evidence
from app.job_education_matcher import match_job_education

class EvidenceConsistencyTests(unittest.TestCase):
    def test_structured_profile(self):
        data = {'education':[{'degree':'Integrated M.Sc. in Computer Science','duration':'2023 - 2028'},{'qualification':'Higher Secondary Education'}], 'projects':[{'title':'Prediction','technologies':['Python'],'details':['Built a model']}], 'experience':[{'role':'Intern','company':'Example','details':['Used Python']}]}
        original = deepcopy(data)
        profile = build_student_profile(data)
        self.assertEqual(len(profile['education']),2)
        self.assertEqual(profile['projects'][0]['title'],'Prediction')
        self.assertEqual(profile['experience'][0]['responsibilities'],['Used Python'])
        self.assertTrue(any(s['source']=='project_technology' for e in profile['skill_evidence'] if e['skill']=='Python' for s in e['sources']))
        job={'job_description':'Minimum Qualifications:\nPh.D. student in computer science, or related areas.\nPreferred Qualifications\nExperience'}
        self.assertEqual(match_job_education(profile,job,2026)['status'],'mismatch')
        self.assertEqual(data,original)
    def test_record_boundaries(self):
        result=normalize_resume_evidence({'experience':[{'role':'Intern','company':'Example','details':['Used Python']},{'role':'Tutor'}]})
        self.assertEqual(len(result['experience']),2)
        self.assertIn('Used Python',result['experience'][0])
        self.assertIn('Example',result['experience'][0])
