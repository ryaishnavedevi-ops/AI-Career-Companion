import unittest
from copy import deepcopy
from app.internship_normalizer import normalize_internship
from app.job_education_requirement_resolver import resolve_education_requirement

class NormalizationTests(unittest.TestCase):
    def test_instacart(self):
        job = {'job_id':'3901991739','work_mode':'Not specified','required_skills':['Statistics','Python','C++','Communication'], 'experience_requirements':'merged', 'job_description': 'About The Job\nQuery understanding - NLP.Search relevance - ranking.\nAbout You\nMinimum Qualifications:\nPh.D. student in computer science, mathematics, statistics, economics, or related areas.Strong programming (Python, C++) and algorithmic skills.Good communication skills.\nPreferred Qualifications\nPh.D. student at a top tier university in the United States and/or CanadaPrior internship/work experience in the machine learning space\nInstacart provides highly market-competitive compensation and benefits.\nThis role is remote and the base pay range varies.'}
        original=deepcopy(job); out=normalize_internship(job)
        self.assertEqual(job,original)
        self.assertEqual(out,normalize_internship(out))
        self.assertEqual(out['work_mode'],'Remote')
        self.assertNotIn('Statistics',out['required_skills'])
        self.assertEqual(len(out['preferred_qualifications']),2)
        self.assertEqual(len(out['responsibilities']),2)
        self.assertTrue(resolve_education_requirement(out)['mandatory'])
        self.assertIsNone(out['experience_requirements'])
        self.assertEqual(len(out['preferred_experience_requirements']),1)
    def test_adobe(self):
        job={'work_mode':'Not specified','required_skills':['Java','Python','C++','JavaScript'],'job_description': "All 2024 Adobe interns will be co-located hybrid.\nWhat You Need To Succeed\nCurrently enrolled full time and pursuing a Bachelor's or Master's in Computer Science or equivalent experience required\nPrevious related experience in software engineering (applicable coursework, projects, internships, etc.)\nProficiency and experience with at least one or more of the following: Java, C++, JavaScript, Python\nAdobe is an equal opportunity employer."}
        out=normalize_internship(job)
        self.assertEqual(out['work_mode'],'Hybrid')
        self.assertIn('equivalent experience',out['education_requirements'])
        self.assertTrue(out['experience_requirements'].startswith('Previous related'))
        self.assertEqual(len(out['qualifications']),3)
        self.assertEqual(out['required_skills'],job['required_skills'])
    def test_qsc_mode(self):
        self.assertEqual(normalize_internship({'job_description':'Work on-site with occasional virtual work.','work_mode':'Not specified','preferred_skills':['Audio Processing']})['work_mode'],'On-site (occasional virtual work)')
    def test_missing_description(self):
        job={'job_id':'1','required_skills':['Python']}
        self.assertEqual(normalize_internship(job),job)
    def test_existing_mode(self):
        self.assertEqual(normalize_internship({'job_description':'This role is remote','work_mode':'Hybrid'})['work_mode'],'Hybrid')
