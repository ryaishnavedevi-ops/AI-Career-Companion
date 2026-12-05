import unittest
from uuid import uuid4
from app.conversation_schema import ConversationContext, ConversationIntent, ConversationToolResult
from app.conversation_response import build_response
from app.conversation_tools import execute_tools

class TestResponse(unittest.TestCase):
    def setUp(self):
        self.context = ConversationContext(conversation_id=uuid4(), candidate_id='c', resume_id='r')
    def run_case(self, name, tool, data, ids=('1',), **kwargs):
        return build_response(self.context,[ConversationIntent(name=name,job_ids=list(ids))],[ConversationToolResult(tool=tool,status='success',job_ids=list(ids),data=data)],**kwargs)
    def test_recommend(self):
        r=self.run_case('recommend_internships','recommendations',{'recommendations':[{'job_id':'1','job_title':'Dev','company':'Acme','compatibility_score':0}]},ids=())
        self.assertEqual(r.recommended_internships[0].job_id,'1'); self.assertIn('score (not hiring probability): 0',r.answer)
    def test_gap(self):
        r=self.run_case('improvement_plan','skill_gap',{'gaps':[{'requirement':'Python','recommendations':[{'title':'Practice','action_steps':['Build API']}]}]})
        self.assertIn('Build API',r.answer)
    def test_application(self):
        r=self.run_case('generate_cover_letter','application',{'validation':{'passed':True},'cover_letter':{'plain_text':'Dear team'},'tailored_resume':{'plain_text':'Not requested'}})
        self.assertIn('Dear team',r.answer); self.assertNotIn('Not requested',r.answer)
    def test_invalid_application(self):
        r=self.run_case('customize_resume','application',{'validation':{'passed':False},'tailored_resume':{'plain_text':'Invalid draft'}})
        self.assertNotIn('Invalid draft',r.answer)
    def test_interview(self):
        r=self.run_case('prepare_interview','interview',{'validation':{'passed':True},'questions':[{'question':'Explain REST','guidance':{'answer_approach':'Give an example'}}]})
        self.assertIn('Explain REST',r.answer)
    def test_information(self):
        r=self.run_case('job_information','retrieval',{'job':{'job_title':'Dev','source_type':'Synthetic'}})
        self.assertIn('Synthetic',r.answer); self.assertEqual(r.evidence[0].source,'internship')
    def test_clarification(self):
        r=build_response(self.context,[ConversationIntent(name='clarification',clarification='Which role?')],[])
        self.assertEqual(r.answer,'Which role?')
    def test_missing(self):
        r=build_response(self.context,[ConversationIntent(name='prepare_interview',job_ids=['1'])],[])
        self.assertIn('unavailable',r.answer)
    def test_ai_fallback(self):
        r=self.run_case('compare_internships','matching',{'recommendations':[{'job_id':'1','job_title':'Dev','company':'A'},{'job_id':'2','job_title':'QA','company':'B'}]},ids=('1','2'),use_ai=True,selector=lambda _: ['fake'])
        self.assertEqual(r.generation_mode,'deterministic')
    def test_ai_valid(self):
        r=self.run_case('compare_internships','matching',{'recommendations':[{'job_id':'1','job_title':'Dev','company':'A'},{'job_id':'2','job_title':'QA','company':'B'}]},ids=('1','2'),use_ai=True,selector=lambda items:[x['id'] for x in reversed(items)])
        self.assertEqual(r.generation_mode,'hybrid'); self.assertEqual(r.evidence[0].job_id,'2')
    def test_bounds(self):
        r=self.run_case('job_information','retrieval',{'job':{'job_description':'x'*30000}})
        self.assertLessEqual(len(r.evidence[0].text),8000)
    def test_integration(self):
        intents=[ConversationIntent(name='job_information',job_ids=['1'])]
        results=execute_tools(intents,{}, {},services={'load_job':lambda j:{'job_id':j,'job_title':'Dev'}})
        r=build_response(self.context,intents,results)
        self.assertIn('Dev',r.answer); self.assertEqual(self.context.messages,[])

if __name__=='__main__': unittest.main(verbosity=2)
