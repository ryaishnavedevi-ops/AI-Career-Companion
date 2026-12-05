"""Extract bounded, turn-local evidence from existing agent outputs."""
from .conversation_schema import ConversationEvidence, InternshipReference


def references(results):
    refs = {}
    for result in results:
        if result.status != 'success' or result.tool != 'recommendations':
            continue
        for row in result.data.get('recommendations', []):
            try:
                ref = InternshipReference.model_validate({k: row.get(k) for k in ('job_id','job_title','company')})
            except (ValueError, AttributeError):
                continue
            refs.setdefault(ref.job_id, ref)
    return list(refs.values())[:20]


def extract_evidence(result, intent, prefix='E'):
    if result.status != 'success':
        return []
    d = result.data
    out = []
    def add(label, value, job_id=None, source='agent_result'):
        if isinstance(value, list):
            value = '; '.join(x for x in value if isinstance(x, str))
        if not isinstance(value, (str, int, float, bool)) or not str(value).strip():
            return
        text = f'{label}: {value}'
        if len(text) > 8000:
            text = text[:7975] + ' [excerpt truncated]'
        out.append(ConversationEvidence(evidence_id=f'{prefix}-{len(out)+1}', source=source, text=text, job_id=job_id))
    job_id = result.job_ids[0] if len(result.job_ids)==1 else None
    if result.tool in ('recommendations','matching'):
        for row in d.get('recommendations', []):
            jid = row.get('job_id')
            if not isinstance(jid,str) or not jid.strip() or len(jid)>100:
                continue
            add('Internship', f"{row.get('job_title') or 'Title unavailable'} — {row.get('company') or 'Company unavailable'}", jid)
            add('Compatibility score (not hiring probability)', row.get('compatibility_score'), jid)
            add('Matched required skills', row.get('matched_required_skills'), jid)
            add('Missing required skills', row.get('missing_required_skills'), jid)
            add('Mandatory eligibility mismatch', row.get('mandatory_eligibility_mismatch'), jid)
            add('Eligibility review required', row.get('eligibility_review_required'), jid)
            add('Match explanation', row.get('explanation', {}).get('summary'), jid)
    elif result.tool == 'retrieval':
        job = d.get('job', {})
        for key in ('job_title','company','location','work_mode','job_description','responsibilities','required_skills','preferred_skills','qualifications','source_type','source_url'):
            add(key.replace('_',' ').capitalize(), job.get(key), job_id, 'internship')
    elif result.tool == 'skill_gap':
        add('Total gaps', d.get('summary', {}).get('total_gaps'), job_id)
        add('Strengths', d.get('strengths'), job_id)
        for gap in d.get('gaps', []):
            add('Requirement', gap.get('requirement'), job_id)
            add('Evidence status', gap.get('evidence_status'), job_id)
            add('Priority', gap.get('priority'), job_id)
            add('Explanation', gap.get('explanation'), job_id)
            if intent.name == 'improvement_plan':
                for rec in gap.get('recommendations', []):
                    add('Action', rec.get('title'), job_id)
                    add('Steps', rec.get('action_steps'), job_id)
    elif result.tool in ('application','interview'):
        if d.get('validation', {}).get('passed') is not True:
            return []
        if result.tool == 'application':
            key = 'cover_letter' if intent.name == 'generate_cover_letter' else 'tailored_resume'
            add('Draft for your review', d.get(key, {}).get('plain_text'), job_id)
        else:
            for q in d.get('questions', []):
                add('Practice question', q.get('question'), job_id)
                add('Answer approach', q.get('guidance', {}).get('answer_approach'), job_id)
            for topic in d.get('revision_topics', []):
                add('Revision topic', topic.get('topic'), job_id)
    return out[:100]
