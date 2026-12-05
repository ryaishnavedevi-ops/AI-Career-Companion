"""Bounded, process-local conversation state with optimistic concurrency."""
from collections import OrderedDict
from threading import RLock
from time import monotonic
from uuid import UUID, uuid4

from .conversation_schema import (
    ConversationContext, ConversationMessage, ConversationToolResult,
    InternshipReference, utc_now,
)


class ConversationNotFound(LookupError):
    pass


class ConversationOwnershipError(PermissionError):
    pass


class ConversationConflict(RuntimeError):
    pass


def _replace(context, **changes):
    return ConversationContext.model_validate({**context.model_dump(), **changes})


def remember_recommendations(context, references):
    refs = [InternshipReference.model_validate(ref) for ref in references]
    return _replace(context, recommended_internships=refs, active_job_id=None)


def remember_discussion(context, reference, *, activate=True):
    ref = InternshipReference.model_validate(reference)
    refs = [item for item in context.discussed_internships if item.job_id != ref.job_id]
    refs.append(ref)
    active = ref.job_id if activate else context.active_job_id
    if active and active not in {item.job_id for item in refs[-100:] + context.recommended_internships}:
        active = None
    return _replace(context, discussed_internships=refs[-100:], active_job_id=active)


def append_turn(context, user_message, assistant_message, results=()):
    messages = context.messages + [
        ConversationMessage(role='user', content=user_message),
        ConversationMessage(role='assistant', content=assistant_message),
    ]
    recent = context.recent_results + [ConversationToolResult.model_validate(r) for r in results]
    return _replace(context, messages=messages[-40:], recent_results=recent[-5:])


class ConversationStore:
    def __init__(self, max_sessions=100, ttl_seconds=3600, clock=monotonic, max_session_bytes=1_000_000):
        if min(max_sessions, ttl_seconds, max_session_bytes) <= 0:
            raise ValueError('Session limits must be positive')
        self.max_sessions = max_sessions
        self.ttl_seconds = ttl_seconds
        self.max_session_bytes = max_session_bytes
        self._clock = clock
        self._sessions = OrderedDict()
        self._lock = RLock()

    def _purge(self, now):
        for key, (_, touched) in list(self._sessions.items()):
            if now - touched >= self.ttl_seconds:
                del self._sessions[key]

    def _lookup(self, conversation_id, candidate_id, resume_id):
        self._purge(self._clock())
        key = UUID(str(conversation_id))
        if key not in self._sessions:
            raise ConversationNotFound('Conversation expired or not found')
        context, _ = self._sessions[key]
        if (context.candidate_id, context.resume_id) != (candidate_id, resume_id):
            raise ConversationOwnershipError('Conversation does not belong to this candidate and resume')
        return key, context

    def create(self, candidate_id, resume_id):
        context = ConversationContext(conversation_id=uuid4(), candidate_id=candidate_id, resume_id=resume_id)
        with self._lock:
            now = self._clock()
            self._purge(now)
            while len(self._sessions) >= self.max_sessions:
                self._sessions.popitem(last=False)
            self._sessions[context.conversation_id] = (context, now)
        return context.model_copy(deep=True)

    def get(self, conversation_id, candidate_id, resume_id):
        with self._lock:
            key, context = self._lookup(conversation_id, candidate_id, resume_id)
            self._sessions[key] = (context, self._clock())
            self._sessions.move_to_end(key)
            return context.model_copy(deep=True)

    def save(self, context):
        context = ConversationContext.model_validate(context.model_dump())
        with self._lock:
            key, current = self._lookup(context.conversation_id, context.candidate_id, context.resume_id)
            if context.revision != current.revision:
                raise ConversationConflict('Conversation changed; retry with latest state')
            updated = _replace(context, revision=current.revision + 1, created_at=current.created_at, updated_at=utc_now())
            while len(updated.model_dump_json().encode('utf-8')) > self.max_session_bytes and updated.recent_results:
                updated = _replace(updated, recent_results=updated.recent_results[1:])
            if len(updated.model_dump_json().encode('utf-8')) > self.max_session_bytes:
                raise ValueError('Conversation exceeds session storage limit')
            self._sessions[key] = (updated, self._clock())
            self._sessions.move_to_end(key)
            return updated.model_copy(deep=True)

    def delete(self, conversation_id, candidate_id, resume_id):
        with self._lock:
            key, _ = self._lookup(conversation_id, candidate_id, resume_id)
            del self._sessions[key]


conversation_store = ConversationStore()
