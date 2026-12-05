"""Render evidence without inventing facts; API/session writes are separate."""
from .internship_integrity import WARNING
from .conversation_schema import ConversationResponse
from .conversation_tools import ROUTES
from .conversation_retrieval import extract_evidence, references
from .conversation_ai import order_evidence
from .conversation_summary import summarize


def build_response(context, intents, results, *, use_ai=False, selector=None):
    sections, evidence, limitations = [], [], []
    hybrid = False
    for i, intent in enumerate(intents):
        if intent.clarification:
            sections.append(intent.clarification)
            continue
        if intent.name == 'general_conversation':
            sections.append('I can help with internship recommendations, match explanations, skill gaps, application drafts and interview practice. What would you like to explore?')
            continue
        result = next((r for r in results if r.tool == ROUTES.get(intent.name) and set(r.job_ids)==set(intent.job_ids)), None)
        if result is None or result.status != 'success':
            if result is not None and result.error == WARNING:
                sections.append(WARNING)
                continue
            sections.append(f'{intent.name.replace("_", " ").capitalize()}: the requested information is unavailable. Please retry.')
            continue
        try:
            items = extract_evidence(result, intent, prefix=f'E{i+1}')
        except (TypeError, ValueError, AttributeError):
            items = []
        if not items:
            sections.append('No usable validated evidence was returned for '+intent.name.replace('_',' ')+'.')
            continue
        if use_ai and intent.name == 'compare_internships':
            items, used = order_evidence(items, selector)
            hybrid |= used
        sections.append(summarize(result, intent, items)[:2500] if result.tool != 'application' else summarize(result, intent, items)[:8000])
        evidence.extend(items[:max(0, 100-len(evidence))])
        limitations.extend(x for x in result.data.get('limitations',[]) if isinstance(x,str))
    refs = references(results)
    return ConversationResponse(conversation_id=context.conversation_id, candidate_id=context.candidate_id, resume_id=context.resume_id, answer='\n\n'.join(sections)[:24000] or 'Please specify a career-related request.', intents=intents, tool_results=results, evidence=evidence, recommended_internships=refs if any(r.tool=='recommendations' and r.status=='success' for r in results) else context.recommended_internships, active_job_id=None if any(r.tool=='recommendations' and r.status=='success' for r in results) else context.active_job_id, generation_mode='hybrid' if hybrid else 'deterministic', limitations=list(dict.fromkeys(limitations)))
