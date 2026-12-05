"""Read-only adapters for the existing career agents, with per-turn caching."""
from .internship_integrity import require_clean, InternshipIntegrityError
import logging
from copy import deepcopy
from .conversation_schema import ConversationToolResult
from .resume_evidence_normalizer import normalize_resume_evidence

logger = logging.getLogger(__name__)

ROUTES = {
    'recommend_internships': 'recommendations',
    'explain_match': 'matching', 'compare_internships': 'matching',
    'career_advice': 'matching', 'analyze_skill_gap': 'skill_gap',
    'improvement_plan': 'skill_gap', 'customize_resume': 'application',
    'generate_cover_letter': 'application', 'prepare_interview': 'interview',
    'job_information': 'retrieval',
}


def default_services():
    from .job_ranking_engine import InternshipRecommendationEngine, rank_job_candidates
    from .job_recommendation_explainer import attach_recommendation_explanations
    from .skill_gap_agent import analyze_skill_gaps
    from .application_agent import generate_application_materials
    from .interview_agent import generate_interview_preparation
    from .routes.skill_gap import load_selected_internship

    def matching(profile, jobs):
        return attach_recommendation_explanations(rank_job_candidates(
            profile, [{'job': job, 'semantic_score': None} for job in jobs],
            top_k=len(jobs)))

    return dict(load_job=load_selected_internship,
                recommendations=lambda profile: InternshipRecommendationEngine().recommend(profile, top_k=5),
                matching=matching, skill_gap=analyze_skill_gaps,
                application=generate_application_materials,
                interview=generate_interview_preparation)


def as_data(value):
    if hasattr(value, 'model_dump'):
        value = value.model_dump(mode='json')
    if not isinstance(value, dict):
        raise ValueError('Agent result must be an object')
    return value


def execute_tools(intents, profile, extracted_data, contact=None, use_ai=False, services=None):
    """Execute validated intents. Caller must validate database ownership first."""
    services = default_services() if services is None else services
    results, seen, jobs = [], set(), {}
    for intent in intents:
        tool = ROUTES.get(intent.name)
        if not tool or intent.clarification:
            continue
        ids = list(dict.fromkeys(intent.job_ids))
        key = (tool, tuple(ids))
        if key in seen:
            continue
        seen.add(key)
        try:
            if tool == 'recommendations':
                if ids:
                    raise ValueError('Unexpected job IDs')
                data = services[tool](deepcopy(profile))
            else:
                minimum = 2 if intent.name == 'compare_internships' else 1
                if len(ids) < minimum or (tool != 'matching' and len(ids) != 1):
                    raise ValueError('Invalid internship selection')
                if intent.name == 'explain_match' and len(ids) != 1:
                    raise ValueError('Expected one internship')
                for job_id in ids:
                    if job_id not in jobs:
                        job = services['load_job'](job_id)
                        if not isinstance(job, dict) or str(job.get('job_id')) != job_id:
                            raise ValueError('Internship unavailable')
                        require_clean(job)
                        jobs[job_id] = job
                selected = [deepcopy(jobs[j]) for j in ids]
                if tool == 'matching':
                    data = services[tool](deepcopy(profile), selected)
                elif tool == 'retrieval':
                    data = {'job': selected[0]}
                elif tool == 'skill_gap':
                    data = services[tool](deepcopy(profile), selected[0])
                else:
                    kwargs = dict(profile=deepcopy(profile), extracted_data=normalize_resume_evidence(extracted_data),
                                  job=selected[0], use_ai=use_ai)
                    if tool == 'application':
                        if contact is None:
                            raise ValueError('Candidate contact required')
                        kwargs['contact'] = deepcopy(contact)
                    data = services[tool](**kwargs)
            results.append(ConversationToolResult(tool=tool, status='success', job_ids=ids, data=as_data(data)))
        except InternshipIntegrityError as exc:
            results.append(ConversationToolResult(tool=tool, status="error", job_ids=ids, error=str(exc)))
        except Exception as exc:
            logger.exception('Conversation tool %s failed: %s', tool, type(exc).__name__)
            results.append(ConversationToolResult(tool=tool, status='error', job_ids=ids,
                           error='This service could not complete the request. Please retry or select another internship.'))
    return results
