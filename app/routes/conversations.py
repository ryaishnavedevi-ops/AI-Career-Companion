"""Conversation API; follows existing candidate/resume ownership checks."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from ..conversation_schema import ConversationRequest, ConversationResponse
from ..conversation_context import conversation_store, ConversationNotFound, ConversationOwnershipError, ConversationConflict
from ..conversation_agent import converse

router = APIRouter(prefix='/conversations', tags=['Conversational Career Assistant'])


def get_session():
    from ..database import get_db
    yield from get_db()


def load_inputs(db, candidate_id, resume_id):
    from ..models import Candidate, Resume, ResumeExtraction
    from ..student_profile_builder import load_student_profile
    from ..application_schema import CandidateContact
    candidate = db.get(Candidate, candidate_id)
    resume = db.get(Resume, resume_id)
    if candidate is None or resume is None:
        raise HTTPException(404, 'Student or resume not found')
    if resume.candidate_id != candidate_id:
        raise HTTPException(403, 'Resume does not belong to this student')
    if resume.parsing_status != 'completed':
        raise HTTPException(409, 'Resume must be processed first')
    extraction = db.query(ResumeExtraction).filter(ResumeExtraction.resume_id == resume_id).first()
    if extraction is None:
        raise HTTPException(409, 'No extracted resume data found')
    try:
        profile = load_student_profile(db, candidate_id, resume_id)
        contact = CandidateContact(full_name=candidate.full_name, email=candidate.email, phone=candidate.phone, location=candidate.location)
    except ValueError:
        raise HTTPException(422, 'Unable to construct student profile')
    return profile, extraction.extracted_data, contact


def session_error(exc):
    if isinstance(exc, ConversationNotFound):
        return HTTPException(404, 'Conversation expired or not found')
    if isinstance(exc, ConversationOwnershipError):
        return HTTPException(403, 'Conversation ownership mismatch')
    return HTTPException(409, 'Conversation changed; retry')


@router.post('/chat', response_model=ConversationResponse)
def chat(request: ConversationRequest, db=Depends(get_session)):
    inputs = load_inputs(db, request.candidate_id, request.resume_id)
    try:
        return converse(request, *inputs)
    except (ConversationNotFound, ConversationOwnershipError, ConversationConflict) as exc:
        raise session_error(exc) from exc


@router.delete('/{conversation_id}', status_code=204)
def reset(conversation_id: UUID, candidate_id: str=Query(min_length=1,max_length=100), resume_id: str=Query(min_length=1,max_length=100), db=Depends(get_session)):
    load_inputs(db, candidate_id, resume_id)
    try:
        conversation_store.delete(conversation_id, candidate_id, resume_id)
    except (ConversationNotFound, ConversationOwnershipError, ConversationConflict) as exc:
        raise session_error(exc) from exc
    return Response(status_code=204)
