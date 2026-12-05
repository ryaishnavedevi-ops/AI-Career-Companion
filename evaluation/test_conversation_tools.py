import unittest
from unittest.mock import Mock
from app.conversation_schema import ConversationIntent
from app.conversation_tools import execute_tools

class TestTools(unittest.TestCase):
    def setUp(self):
        self.profile = {'candidate_id':'c','resume_id':'r'}
        self.services = {name: Mock(return_value={'ok':True}) for name in ('recommendations','matching','skill_gap','application','interview')}
        self.services['load_job'] = Mock(side_effect=lambda j: {'job_id':j,'company':'Example'})
    def run_intents(self, *names, ids=('1',), **kwargs):
        return execute_tools([ConversationIntent(name=n,job_ids=list(ids)) for n in names], self.profile, {}, contact={'full_name':'Example'}, services=self.services, **kwargs)
    def test_recommend(self):
        self.assertEqual(self.run_intents('recommend_internships',ids=())[0].status,'success')
    def test_matching(self):
        self.assertEqual(self.run_intents('explain_match')[0].tool,'matching')
    def test_compare(self):
        self.assertEqual(self.run_intents('compare_internships',ids=('1','2'))[0].status,'success')
        self.assertEqual(len(self.services['matching'].call_args.args[1]),2)
    def test_compare_invalid(self):
        self.assertEqual(self.run_intents('compare_internships')[0].status,'error')
    def test_gap_reuse(self):
        self.assertEqual(len(self.run_intents('analyze_skill_gap','improvement_plan')),1)
        self.services['skill_gap'].assert_called_once()
    def test_application_reuse(self):
        self.assertEqual(len(self.run_intents('customize_resume','generate_cover_letter')),1)
        self.services['application'].assert_called_once()
    def test_interview(self):
        self.assertEqual(self.run_intents('prepare_interview')[0].status,'success')
        self.assertFalse(self.services['interview'].call_args.kwargs['use_ai'])
    def test_ai(self):
        self.run_intents('prepare_interview',use_ai=True)
        self.assertTrue(self.services['interview'].call_args.kwargs['use_ai'])
    def test_information(self):
        self.assertEqual(self.run_intents('job_information')[0].data['job']['job_id'],'1')
    def test_cache(self):
        self.run_intents('prepare_interview','job_information')
        self.services['load_job'].assert_called_once()
    def test_failure_isolated(self):
        self.services['application'].side_effect=RuntimeError('secret')
        results=self.run_intents('customize_resume','prepare_interview')
        self.assertEqual([r.status for r in results],['error','success'])
        self.assertNotIn('secret',results[0].error)
    def test_unknown_job(self):
        self.services['load_job'].side_effect=None
        self.services['load_job'].return_value=None
        self.assertEqual(self.run_intents('prepare_interview')[0].status,'error')
        self.services['interview'].assert_not_called()
    def test_clarification(self):
        result=execute_tools([ConversationIntent(name='prepare_interview',clarification='Which role?')],self.profile,{},services=self.services)
        self.assertEqual(result,[])
    def test_no_mutation(self):
        self.services['skill_gap'].side_effect=lambda p,j: p.update(candidate_id='changed') or {'ok':True}
        self.run_intents('analyze_skill_gap')
        self.assertEqual(self.profile['candidate_id'],'c')
    def test_general(self):
        self.assertEqual(self.run_intents('general_conversation',ids=()),[])

if __name__ == '__main__': unittest.main(verbosity=2)
