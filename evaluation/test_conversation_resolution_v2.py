import unittest
from app.conversation_context import ConversationStore, remember_recommendations
from app.conversation_intent import resolve_references
from app.conversation_schema import InternshipReference

class ResolutionV2(unittest.TestCase):
    def setUp(self):
        self.a = InternshipReference(job_id='101', company='Adobe', job_title='Software Intern')
        self.b = InternshipReference(job_id='102', company='QSC', job_title='Audio Intern')
        self.c = remember_recommendations(ConversationStore().create('c','r'), [self.a,self.b])
        self.target = InternshipReference(job_id='3901991739', company='Instacart', job_title='Machine Learning Engineer, PhD Intern')
        self.short = InternshipReference(job_id='103', company='Other', job_title='PhD Intern')
        self.duplicate = InternshipReference(job_id='104', company='Other', job_title=self.target.job_title)
    def resolve(self, message, extra=(), **kwargs):
        return resolve_references(message,self.c,[self.target,self.short,*extra],**kwargs)
    def test_bare_id(self):
        self.assertEqual(self.resolve('Tell me more about internship 3901991739.'),(['3901991739'],None))
    def test_unknown_id(self):
        self.assertTrue(self.resolve('Tell me more about internship 9999999999.')[1])
    def test_explicit_id(self):
        self.assertEqual(self.resolve('job ID 3901991739'),(['3901991739'],None))
    def test_position(self):
        self.assertEqual(self.resolve('internship 1'),(['101'],None))
    def test_longest_title(self):
        self.assertEqual(self.resolve('Tell me more about the Machine Learning Engineer, PhD Intern.'),(['3901991739'],None))
    def test_title_company(self):
        self.assertEqual(self.resolve('Tell me more about the Machine Learning Engineer, PhD Intern at Instacart.',[self.duplicate]),(['3901991739'],None))
    def test_ambiguous_title(self):
        self.assertTrue(self.resolve(self.target.job_title,[self.duplicate])[1])
    def test_compare(self):
        self.assertEqual(self.resolve('Compare the first two internships',multiple=True),(['101','102'],None))
