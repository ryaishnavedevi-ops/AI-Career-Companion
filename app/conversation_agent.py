"""Coordinate one validated conversation turn; persist only completed responses."""
from .conversation_context import (conversation_store, append_turn, remember_recommendations, remember_discussion)
from .conversation_intent import interpret_message
from .conversation_tools import execute_tools
from .conversation_response import build_response
from .conversation_retrieval import references
from .conversation_schema import InternshipReference
from .conversation_catalog import load_catalog


def converse(request, profile, extracted_data, contact=None, *, store=conversation_store, services=None, selector=None):
    new = request.conversation_id is None
    context = (store.create(request.candidate_id, request.resume_id) if new else
               store.get(request.conversation_id, request.candidate_id, request.resume_id))
    try:
        catalog = load_catalog() if services is None else services.get("catalog", lambda: [])()
        intents = interpret_message(request.message, context, catalog)
        results = execute_tools(intents, profile, extracted_data, contact=contact, use_ai=request.use_ai, services=services)
        if any(r.tool == 'recommendations' and r.status == 'success' for r in results):
            context = remember_recommendations(context, references(results))
        known = {r.job_id: r for r in context.discussed_internships + context.recommended_internships}
        for row in catalog:
            ref = InternshipReference.model_validate(row)
            known.setdefault(ref.job_id, ref)
        successful = list(dict.fromkeys(j for r in results if r.status == 'success' for j in r.job_ids if j in known))
        for job_id in successful:
            context = remember_discussion(context, known[job_id], activate=len(successful)==1)
        if len(successful)>1:
            context.active_job_id = None
        response = build_response(context, intents, results, use_ai=request.use_ai, selector=selector)
        response.active_job_id = context.active_job_id
        store.save(append_turn(context, request.message, response.answer, results))
        return response
    except Exception:
        if new:
            try:
                store.delete(context.conversation_id, request.candidate_id, request.resume_id)
            except LookupError:
                pass
        raise
