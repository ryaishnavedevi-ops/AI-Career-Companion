import json
import unittest
from pathlib import Path
from app.internship_integrity import is_quarantined, require_clean, InternshipIntegrityError, WARNING, historical_warning
from app.internship_normalizer import normalize_internship
from app.conversation_agent import converse
from app.conversation_context import ConversationStore
from app.conversation_schema import ConversationRequest
from app.job_education_requirement_resolver import resolve_education_requirement

class IntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jobs = {str(j['job_id']):j for j in json.loads((Path(__file__).resolve().parents[1]/'data/internships.json').read_text(encoding='utf-8'))}
    def test_dataset(self):
        self.assertEqual([k for k,j in self.jobs.items() if is_quarantined(j)], ['3902332069'])
    def test_generalized(self):
        j={'job_description':'Date Posted: 2024-01-01 Location: A Position Role Type: Hybrid Date Posted: 2024-02-01 Location: B Position Role Type: Remote'}
        self.assertTrue(is_quarantined(j))
        with self.assertRaises(InternshipIntegrityError): require_clean(j)
    def test_single(self):
        self.assertFalse(is_quarantined({'job_description':'Date Posted: 2024-01-01 Position Role Type: Hybrid'}))
    def test_modes_and_boilerplate(self):
        for key,mode in [('3903877729','Hybrid'),('3901991739','Remote'),('3887595493','On-site (occasional virtual work)')]:
            j=self.jobs[key]; before=json.dumps(j); n=normalize_internship(j)
            self.assertEqual(n['work_mode'],mode)
            self.assertEqual(json.dumps(j),before)
            self.assertEqual(normalize_internship(n),n)
        a=normalize_internship(self.jobs['3903877729'])
        self.assertFalse(any('looking to make an impact' in x.lower() or 'discover what our employees' in x.lower() for x in a['qualifications']))
    def test_doctorate(self):
        self.assertTrue(resolve_education_requirement(normalize_internship(self.jobs['3901991739']))['mandatory'])
    def test_history(self):
        self.assertIn('Historical',historical_warning({'job_title':'Summer 2024 intern'},2026))
        self.assertNotIn('Historical',historical_warning({'job_title':'Software intern'},2026))
    def test_conversation_block(self):
        def forbidden(*a,**kw): self.fail('Contaminated job reached downstream agent')
        services=dict(catalog=lambda:[{k:j[k] for k in ('job_id','company','job_title')} for j in self.jobs.values()],load_job=self.jobs.get,matching=forbidden,skill_gap=forbidden,application=forbidden,interview=forbidden)
        for message in ['Tell me more about internship with job ID 3902332069.','What skills am I missing for internship with job ID 3902332069?','Prepare me for an interview for internship with job ID 3902332069.','Generate a cover letter for internship with job ID 3902332069.']:
            r=converse(ConversationRequest(candidate_id='c',resume_id='r',message=message),{}, {},store=ConversationStore(),services=services)
            self.assertIn(WARNING,r.answer,message)
            self.assertEqual(r.tool_results[0].status,'error')
            self.assertFalse(r.tool_results[0].data)
    def test_index_filter(self):
        path=Path(__file__).resolve().parents[1]/'data/job_chunks.json'
        chunks=json.loads(path.read_text(encoding='utf-8'))
        remaining=[c for c in chunks if not is_quarantined(self.jobs[str(c['job_id'])])]
        self.assertEqual(len(chunks)-len(remaining),14)
        self.assertEqual(len({c['job_id'] for c in remaining}),149)

if __name__=='__main__': unittest.main()
