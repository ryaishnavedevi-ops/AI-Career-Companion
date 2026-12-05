"""Conservative runtime repairs; retain the original posting as evidence."""
import re
from copy import deepcopy
from app.job_extractor import extract_job_sections, split_job_statements, is_preferred_qualification
from app.job_education_requirement_resolver import resolve_education_requirement
from app.skill_vocabulary import extract_skills

_STOP = re.compile(r"^(?:if you're looking to make an impact|discover what our employees|adobe is an equal opportunity|instacart provides highly market-competitive|our compensation reflects|offers may vary|this role is remote and the base pay)", re.I)
_ED = re.compile(r"\b(?:ph\.?d\.?\s+student|bachelor|master|currently enrolled|currently pursuing|doctorate)\b", re.I)
_EXP = re.compile(r"\b(?:prior|previous|related|relevant|professional|internship|work)\s+(?:internship/)?(?:work\s+)?experience\b|\bprior internship\b", re.I)

def _unique(items):
    return list(dict.fromkeys(x.strip() for x in items if isinstance(x, str) and x.strip()))

def normalize_internship(job):
    result = deepcopy(job)
    description = result.get('job_description') or ''
    if not isinstance(description, str) or not description.strip():
        return result
    description_for_parsing = description.replace("’", "'")
    text = re.sub(r'(?<=[a-z])(?=Prior internship\b)', '\n', description_for_parsing)
    text = re.sub(r'(?<=[a-zA-Z])\.(?=[A-Z][a-z])', '.\n', text)
    text = re.sub(r'(?im)^About The Job\s*$', 'Responsibilities', text)
    # Stop candidate-section extraction at explicit promotional/pay transitions.
    lines = []
    for line in text.splitlines():
        if _STOP.match(line.strip()):
            lines.append('Compensation')
        lines.append(line)
    sections = extract_job_sections('\n'.join(lines))
    required = split_job_statements(sections['required_qualifications'])
    preferred = split_job_statements(sections['preferred_qualifications'])
    required = [x for x in required if not _STOP.match(x.strip())]
    preferred = [x for x in preferred if not _STOP.match(x.strip())]
    preferred += [x for x in required if is_preferred_qualification(x)]
    required = [x for x in required if not is_preferred_qualification(x)]
    if required:
        result['qualifications'] = _unique(required + preferred)
        result['required_qualifications'] = _unique(required)
        result['preferred_qualifications'] = _unique(preferred)
        education = [x for x in required if _ED.search(x)]
        experience = [x for x in required if _EXP.search(x) and not _ED.search(x)]
        if education:
            result['education_requirements'] = ' | '.join(education)
        result['preferred_experience_requirements'] = _unique([x for x in preferred if _EXP.search(x) and not _ED.search(x)])
        if experience or education and result.get('experience_requirements'):
            result['experience_requirements'] = ' | '.join(experience) or None
        # Remove only skills evidenced solely by academic-field clauses.
        academic = set(extract_skills(' '.join(education)))
        practical = set(extract_skills(' '.join(x for x in required if x not in education)))
        result['required_skills'] = [s for s in (result.get('required_skills') or []) if s not in academic - practical]
    if not result.get('responsibilities'):
        responsibilities = [x for x in split_job_statements(sections['responsibilities']) if not x.startswith('Based on your passion')]
        if responsibilities:
            result['responsibilities'] = _unique(responsibilities)
    if str(result.get('work_mode') or '').lower() in ('', 'not specified', 'unknown'):
        header = re.search(r'\bPosition Role Type:\s*(Hybrid|On[- ]?site|Remote)\b', description, re.I)
        if header:
            result['work_mode'] = {'hybrid':'Hybrid','remote':'Remote'}.get(header.group(1).lower(), 'On-site')
        elif re.search(r'\bco-located hybrid\b', description, re.I):
            result['work_mode'] = 'Hybrid'
        elif re.search(r'\b(?:this role is remote|this position is remote)\b', description, re.I):
            result['work_mode'] = 'Remote'
        elif re.search(r'\bon[- ]site\b', description, re.I) and re.search(r'\boccasionally\s+(?:work\s+)?virtually\b|\boccasional\s+virtual\b', description, re.I):
            result['work_mode'] = 'On-site (occasional virtual work)'
    return result
