import unittest
from app.conversation_agent import converse
from app.conversation_context import ConversationStore
from app.conversation_schema import ConversationRequest

class NamedResolution(unittest.TestCase):
    def test_switch_and_unknown(self):
        adobe = dict(job_id='3903877729', company='Adobe', job_title='Software Engineer Intern')
        instacart = dict(job_id='3901991739', company='Instacart', job_title='Machine Learning Engineer, PhD Intern')
        jobs = {j['job_id']:j for j in (adobe,instacart)}
        services = dict(catalog=lambda:list(jobs.values()), recommendations=lambda p:{'recommendations':[adobe]}, load_job=jobs.get, skill_gap=lambda p,j:{'summary':{'total_gaps':0},'company':j['company']})
        store=ConversationStore()
        def turn(message,cid=None):
            return converse(ConversationRequest(candidate_id='c',resume_id='r',message=message,conversation_id=cid),{}, {},store=store,services=services)
        a=turn('Recommend internships for me')
        b=turn('Tell me more about the first internship.',a.conversation_id)
        self.assertEqual(b.active_job_id,adobe['job_id'])
        c=turn('Tell me more about the Machine Learning Engineer, PhD Intern at Instacart.',a.conversation_id)
        self.assertEqual(c.active_job_id,instacart['job_id'])
        self.assertEqual(c.tool_results[0].data['job']['company'],'Instacart')
        d=turn('What skills am I missing for the Instacart internship?',a.conversation_id)
        self.assertEqual(d.tool_results[0].job_ids,[instacart['job_id']])
        e=turn('Tell me more about the UnknownCorp internship.',a.conversation_id)
        self.assertTrue(e.intents[0].clarification)
        self.assertFalse(e.tool_results)
        self.assertEqual(e.active_job_id,instacart['job_id'])
        f=turn('Tell me more about this internship.',a.conversation_id)
        self.assertEqual(f.tool_results[0].job_ids,[instacart['job_id']])
