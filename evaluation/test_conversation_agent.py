import unittest
from app.conversation_agent import converse
from app.conversation_context import ConversationStore, ConversationOwnershipError
from app.conversation_schema import ConversationRequest

class TestAgent(unittest.TestCase):
    def setUp(self):
        self.store = ConversationStore()
        self.job = dict(job_id='j1', job_title='Developer', company='Acme')
        self.services = dict(recommendations=lambda p: {'recommendations':[self.job]}, load_job=lambda j:self.job)
    def turn(self, message, cid=None, candidate='c'):
        return converse(ConversationRequest(candidate_id=candidate,resume_id='r',conversation_id=cid,message=message), {}, {}, store=self.store, services=self.services)
    def test_followup(self):
        a=self.turn('recommend internships')
        b=self.turn('requirements for first',a.conversation_id)
        self.assertEqual(b.active_job_id,'j1')
        c=self.turn('location',a.conversation_id)
        self.assertEqual(c.intents[0].job_ids,['j1'])
        self.assertEqual(len(self.store.get(a.conversation_id,'c','r').messages),6)
    def test_clarification(self):
        a=self.turn('requirements')
        self.assertTrue(a.intents[0].clarification)
        self.assertFalse(a.tool_results)
    def test_ownership(self):
        a=self.turn('hello')
        with self.assertRaises(ConversationOwnershipError): self.turn('hello',a.conversation_id,'other')
    def test_isolation(self):
        a=self.turn('recommend internships')
        b=self.turn('hello')
        self.assertNotEqual(a.conversation_id,b.conversation_id)
        self.assertFalse(b.recommended_internships)

if __name__=='__main__': unittest.main(verbosity=2)
