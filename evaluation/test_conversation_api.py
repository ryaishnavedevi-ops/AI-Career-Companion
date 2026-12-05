import unittest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.routes import conversations as routes
from app.conversation_agent import converse

class TestAPI(unittest.TestCase):
    def setUp(self):
        app=FastAPI(); app.include_router(routes.router)
        app.dependency_overrides[routes.get_session]=lambda:None
        self.client=TestClient(app)
        self.payload=dict(candidate_id='c',resume_id='r',message='hello')
        p=patch.object(routes,'load_inputs',return_value=({}, {}, None)); p.start(); self.addCleanup(p.stop)
        p=patch.object(routes,'converse',side_effect=lambda req,*args:converse(req,*args,services={})); p.start(); self.addCleanup(p.stop)
    def test_chat_reset(self):
        r=self.client.post('/conversations/chat',json=self.payload); self.assertEqual(r.status_code,200,r.text)
        cid=r.json()['conversation_id']; self.payload['conversation_id']=cid
        self.assertEqual(self.client.post('/conversations/chat',json=self.payload).status_code,200)
        self.assertEqual(self.client.delete('/conversations/'+cid,params=dict(candidate_id='c',resume_id='r')).status_code,204)
        self.assertEqual(self.client.post('/conversations/chat',json=self.payload).status_code,404)
    def test_invalid(self):
        self.payload['message']=' '
        self.assertEqual(self.client.post('/conversations/chat',json=self.payload).status_code,422)
    def test_ownership(self):
        r=self.client.post('/conversations/chat',json=self.payload)
        self.payload.update(conversation_id=r.json()['conversation_id'],candidate_id='other')
        self.assertEqual(self.client.post('/conversations/chat',json=self.payload).status_code,403)

if __name__=='__main__': unittest.main(verbosity=2)
