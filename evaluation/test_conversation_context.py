import unittest
from uuid import uuid4
from pydantic import ValidationError
from app.conversation_schema import ConversationRequest, ConversationToolResult, InternshipReference, ConversationResponse, ConversationIntent
from app.conversation_context import (ConversationStore, ConversationNotFound, ConversationOwnershipError, ConversationConflict, remember_recommendations, remember_discussion, append_turn)


class TestConversationContext(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.store = ConversationStore(max_sessions=2, ttl_seconds=60, clock=lambda: self.now)
        self.ctx = self.store.create('student', 'resume')
        self.ref = InternshipReference(job_id='1', job_title='Software Intern', company='Example')

    def get(self):
        return self.store.get(self.ctx.conversation_id, 'student', 'resume')

    def test_request(self):
        self.assertFalse(ConversationRequest(candidate_id='student', resume_id='resume', message=' hello ').use_ai)

    def test_blank_message(self):
        with self.assertRaises(ValidationError):
            ConversationRequest(candidate_id='student', resume_id='resume', message=' ')

    def test_long_message(self):
        with self.assertRaises(ValidationError):
            ConversationRequest(candidate_id='student', resume_id='resume', message='x'*4001)

    def test_extra_field(self):
        with self.assertRaises(ValidationError):
            ConversationRequest(candidate_id='student', resume_id='resume', message='hi', extra=True)

    def test_invalid_intent(self):
        with self.assertRaises(ValidationError):
            ConversationIntent(name='unknown')

    def test_error_result(self):
        with self.assertRaises(ValidationError):
            ConversationToolResult(tool='matching', status='error')

    def test_unique_ids(self):
        self.assertNotEqual(self.ctx.conversation_id, self.store.create('student','resume').conversation_id)

    def test_unknown(self):
        with self.assertRaises(ConversationNotFound):
            self.store.get(uuid4(), 'student', 'resume')

    def test_candidate_isolation(self):
        with self.assertRaises(ConversationOwnershipError):
            self.store.get(self.ctx.conversation_id, 'other', 'resume')

    def test_resume_isolation(self):
        with self.assertRaises(ConversationOwnershipError):
            self.store.get(self.ctx.conversation_id, 'student', 'other')

    def test_copy_isolation(self):
        self.ctx.preferences['domain'] = 'AI'
        self.assertEqual(self.get().preferences, {})

    def test_recommendation_order(self):
        other = self.ref.model_copy(update={'job_id':'2'})
        ctx = remember_recommendations(self.ctx, [other,self.ref])
        self.assertEqual([r.job_id for r in ctx.recommended_internships], ['2','1'])

    def test_duplicate_references(self):
        with self.assertRaises(ValidationError):
            remember_recommendations(self.ctx, [self.ref,self.ref])

    def test_active_reference(self):
        ctx = remember_discussion(self.ctx, self.ref)
        self.assertEqual(ctx.active_job_id, '1')
        self.assertEqual(len(remember_discussion(ctx,self.ref).discussed_internships),1)

    def test_new_recommendations_clear_active(self):
        ctx = remember_discussion(self.ctx,self.ref)
        self.assertIsNone(remember_recommendations(ctx,[self.ref]).active_job_id)

    def test_history_bound(self):
        ctx = self.ctx
        for i in range(25):
            ctx = append_turn(ctx,str(i),'answer')
        self.assertEqual(len(ctx.messages),40)
        self.assertEqual(ctx.messages[0].content,'5')

    def test_result_bound(self):
        result = ConversationToolResult(tool='matching',status='success')
        ctx = append_turn(self.ctx,'hi','answer',[result]*7)
        self.assertEqual(len(ctx.recent_results),5)

    def test_save(self):
        ctx = self.store.save(remember_discussion(self.ctx,self.ref))
        self.assertEqual(ctx.revision,1)
        self.assertEqual(self.get().active_job_id,'1')

    def test_conflict(self):
        self.store.save(self.ctx)
        with self.assertRaises(ConversationConflict):
            self.store.save(self.ctx)

    def test_expiry(self):
        self.now = 60
        with self.assertRaises(ConversationNotFound):
            self.get()

    def test_activity_refresh(self):
        self.now = 50
        self.get()
        self.now = 100
        self.get()

    def test_lru(self):
        second = self.store.create('student','resume')
        self.get()
        self.store.create('student','resume')
        with self.assertRaises(ConversationNotFound):
            self.store.get(second.conversation_id,'student','resume')
        self.get()

    def test_delete(self):
        self.store.delete(self.ctx.conversation_id,'student','resume')
        with self.assertRaises(ConversationNotFound):
            self.get()

    def test_size_bound(self):
        store = ConversationStore(max_session_bytes=2000)
        ctx = store.create('student','resume')
        result = ConversationToolResult(tool='matching',status='success',data={'text':'x'*3000})
        ctx = store.save(append_turn(ctx,'hi','answer',[result]))
        self.assertEqual(ctx.recent_results,[])

    def test_response_roundtrip(self):
        response = ConversationResponse(conversation_id=self.ctx.conversation_id,candidate_id='student',resume_id='resume',answer='Hello',intents=[ConversationIntent(name='general_conversation')])
        self.assertEqual(ConversationResponse.model_validate_json(response.model_dump_json()),response)


if __name__ == '__main__':
    unittest.main(verbosity=2)
