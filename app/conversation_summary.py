"""Readable summaries of validated agent evidence, without new factual claims."""

from html import unescape
from .internship_integrity import historical_warning


def summarize(result, intent, items):
    d = result.data
    if result.tool in ('recommendations', 'matching'):
        lines = ['Here are the internships returned by the matching engine.' if result.tool == 'recommendations' else 'Here is the match comparison for your selected internship(s).']
        for row in d.get('recommendations', []):
            lines.append(f"\n{row.get('job_title', 'Unknown role')} — {row.get('company', 'Unknown company')}")
            lines.append(historical_warning(row))
            score = row.get('compatibility_score')
            if isinstance(score, (int, float)) and not isinstance(score, bool):
                lines.append(f'Compatibility score (not hiring probability): {score:.2f}'.rstrip('0').rstrip('.'))
            for key, label in [('matched_required_skills','Matched skills'), ('missing_required_skills','Skills without matching evidence')]:
                values = row.get(key) or []
                if isinstance(values, list) and values:
                    lines.append(label + ': ' + ', '.join(str(v) for v in values))
            if row.get('mandatory_eligibility_mismatch'):
                lines.append('Mandatory eligibility mismatch detected.')
            elif row.get('eligibility_review_required'):
                lines.append('Eligibility is unverified; check mandatory qualifications before applying.')
        lines.append('Ranking uses eligibility, ranking score and evidence coverage, not compatibility alone. Comparison recalculates scores without retrieval similarity; scores may differ. Listings may be historical; verify availability.')
        return '\n'.join(lines)
    if result.tool == 'skill_gap':
        lines = ['Here are the priority gaps in the available evidence. Missing evidence does not prove missing ability.']
        summary = d.get('summary', {})
        if summary.get('mandatory_eligibility_mismatch'):
            lines.append('Mandatory eligibility mismatch detected in the recorded resume.')
        elif summary.get('eligibility_review_required'):
            lines.append('Eligibility is unverified; review the unresolved requirements before applying.')
        else:
            lines.append('No mandatory mismatch identified; this is not confirmation of eligibility.')
        for gap in d.get('gaps', [])[:8]:
            lines.append(f"• {gap.get('requirement', 'Requirement')} — {gap.get('evidence_status', 'unverified').replace('_', ' ')} ({gap.get('priority', 'unknown')} priority)")
            if intent.name == 'improvement_plan':
                for rec in gap.get('recommendations', [])[:2]:
                    lines.extend(str(x) for x in rec.get('action_steps', [])[:3])
        if len(d.get('gaps', [])) > 8:
            lines.append('Additional gaps are available in the agent results.')
        return '\n'.join(lines)
    if result.tool == 'retrieval':
        job = d.get('job', {})
        lines = []
        for key, label in [('job_title', 'Role'), ('company', 'Company'), ('location', 'Location'), ('work_mode', 'Work mode'), ('required_skills', 'Required skills'), ('preferred_skills', 'Preferred skills'), ('responsibilities', 'Responsibilities'), ('source_type', 'Source'), ('source_url', 'Listing')]:
            value = job.get(key)
            if isinstance(value, list):
                value = '; '.join(x for x in value if isinstance(x, str))
            if isinstance(value, str) and value.strip():
                value = ' '.join(unescape(value).split())
                if len(value) > 350:
                    value = value[:350].rsplit(' ', 1)[0] + ' … [excerpt]'
                lines.append(f'{label}: {value}')
        from app.job_education_requirement_resolver import resolve_education_requirement
        requirement = resolve_education_requirement(job)
        if requirement['requirement']:
            lines.append(('Mandatory education: ' if requirement['mandatory'] else 'Education requirement: ') + requirement['requirement'])
        lines.append(historical_warning(job))
        lines.append('Verify mandatory qualifications and listing availability in the supporting evidence and original listing.')
        return '\n'.join(lines)
    if result.tool == 'application':
        return 'Draft for your review. Verify eligibility and listing availability before applying.\n' + '\n'.join(item.text for item in items)
    if result.tool == 'interview':
        return 'Practice questions (not verified company questions):\n' + '\n'.join('• '+str(q.get('question', '')) for q in d.get('questions', [])[:8]) + '\nSee agent results for the full preparation plan.'
    return '\n'.join(item.text for item in items)
