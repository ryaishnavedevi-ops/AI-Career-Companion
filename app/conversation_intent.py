"""Deterministic intent routing and conservative internship reference resolution."""
import re
from .conversation_schema import ConversationIntent, InternshipReference

RULES = {
    'recommend_internships': r'\b(?:find|recommend|suggest|show|list|search for)\b.{0,80}\b(?:internships?|jobs?|opportunities|roles)\b|\b(?:suitable|best matching) internships\b',
    'explain_match': r'\bwhy\b.{0,100}\b(?:match|fit|suitable|rank|recommended|qualified)\b|\b(?:explain|how good is)\b.{0,60}\bmatch\b',
    'analyze_skill_gap': r'\b(?:skill gaps?|missing skills?|skills? (?:am i missing|do i lack)|what am i missing|skills? (?:i am|i.m) missing)\b',
    'improvement_plan': r'\b(?:what|which)\b.{0,60}\b(?:projects?|skills?)\b.{0,60}\b(?:build|learn|improve|develop)\b|\b(?:improvement plan|learning plan|improve my skills|improve my employability)\b',
    'customize_resume': r'\b(?:tailor(?:ed)?|customiz(?:e|ed)|customis(?:e|ed)|adapt|rewrite|optimize|update)\b.{0,60}\b(?:resume|cv)\b',
    'generate_cover_letter': r'\bcover letter\b|\b(?:help me apply|how (?:do|can) i apply|apply for)\b',
    'prepare_interview': r'\b(?:interviews?|interviewing)\b',
    'job_information': r'\b(?:requirements?|qualifications?|responsibilities|job description|work mode|location|eligibility|tell me more|more (?:about|details)|details about)\b',
    'compare_internships': r'\b(?:compare|comparison|versus|vs)\b',
    'career_advice': r'\b(?:prioriti[sz]e|which (?:one|role|internship) should i|career advice|which is better)\b',
}
ORDINALS = {'first':1,'second':2,'third':3,'fourth':4,'fifth':5,'sixth':6,'seventh':7,'eighth':8,'ninth':9,'tenth':10}

def detect_intents(message):
    text = message.casefold()
    found = [name for name, pattern in RULES.items() if re.search(pattern, text)]
    if re.search(r"\b(?:am i eligible|do i qualify|am i qualified|can i apply based on|eligibility based on)\b", text) or re.search(r"\b(?:skills?|qualifications?|requirements?)\b.{0,65}\b(?:am i missing|do i lack)\b", text):
        if 'analyze_skill_gap' not in found:
            found.append('analyze_skill_gap')
    if 'analyze_skill_gap' in found and 'job_information' in found:
        found.remove('job_information')
    if 'compare_internships' in found and 'recommend_internships' in found:
        found.remove('recommend_internships')
    if 'explain_match' in found and 'job_information' in found:
        found.remove('job_information')
    return found or ['general_conversation']


def resolve_references(message, context, catalog=(), *, multiple=False):
    """Return (job IDs, clarification). Catalog entries are trusted server data."""
    text = message.casefold()
    ranked = context.recommended_internships
    refs = {r.job_id:r for r in [*context.discussed_internships, *ranked]}
    for item in catalog:
        ref = InternshipReference.model_validate(item)
        refs.setdefault(ref.job_id, ref)
    ids = []
    def add(job_id):
        if job_id not in ids:
            ids.append(job_id)
    explicit = re.findall(r'\bjob\s*id\s*[:#=]?\s*([\w-]+)', text)
    for value in explicit:
        matches = [key for key in refs if key.casefold() == value]
        if len(matches) != 1:
            return [], 'That job ID is not recognized. Please select a known internship.'
        add(matches[0])
    # Known numeric IDs take precedence over ordinal syntax. Small unknown
    # numbers remain recommendation positions; long unknown IDs fail safely.
    positions = []
    for match in re.finditer(r'\b(?:internship|option|number|rank)\s*#?\s*(\d+)\b', text):
        value = match.group(1)
        if match.group().startswith('internship') and (value in refs or len(value) > 2):
            if value not in refs:
                return [], 'That job ID is not recognized. Please select a known internship.'
            add(value)
        else:
            positions.append(int(value))
    def mentioned(value):
        return bool(re.search(r'(?<!\w)' + re.escape(value.casefold()) + r'(?!\w)', text))
    titles = [r for r in refs.values() if mentioned(r.job_title)]
    # Ignore shorter titles contained in a longer explicitly mentioned title.
    titles = [r for r in titles if not any(
        r.job_title.casefold() != other.job_title.casefold()
        and r.job_title.casefold() in other.job_title.casefold() for other in titles)]
    companies = {r.company.casefold() for r in refs.values() if mentioned(r.company)}
    if not multiple and titles and companies:
        narrowed = [r for r in titles if r.company.casefold() in companies]
        if not narrowed:
            return [], 'The requested title and company do not match. Please provide the job ID.'
        titles = narrowed
    # Explicit IDs are authoritative, not additional ordinal/name matches.
    if not ids:
        for match in re.finditer(r'\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th))\b', text):
            word = match.group()
            if not titles:
                positions.append(ORDINALS[word] if word in ORDINALS else int(word[:-2]))
        if re.search(r'\bfirst two\b', text):
            positions.append(2)
        for pos in positions:
            if not 1 <= pos <= len(ranked):
                return [], 'That recommendation position is unavailable. Please choose a displayed internship.'
            add(ranked[pos-1].job_id)
        for ref in titles:
            add(ref.job_id)
        for company in sorted(companies):
            matches = [r.job_id for r in refs.values() if r.company.casefold() == company]
            if any(key in ids for key in matches):
                continue
            if len(matches) != 1:
                choices = list(dict.fromkeys(refs[key].job_title for key in matches))
                options = '; '.join(choices[:5])
                return [], f'Multiple internships match {company}. Please specify the job title or recommendation number. Options: {options}.'
            add(matches[0])
    if not ids and re.search(r'\b(?:those two|both internships|both roles)\b', text):
        if len(context.discussed_internships) == 2:
            ids = [r.job_id for r in context.discussed_internships]
        else:
            return [], 'Which two internships do you mean? Please specify their names or numbers.'
    # Only implicit references may reuse the active selection. Unknown named
    # targets must not be interpreted as the previous job.
    implicit = re.search(r'\b(?:this|that|the current|the selected|the active)\s+(?:internship|role|job|position)\b|\b(?:for it|about it|its requirements|the interview)\b', text)
    explicit_target = re.search(r'\b(?:at|for|about|with)\s+(?:the\s+)?(.+)', text)
    if not ids and explicit_target and not implicit:
        return [], 'I could not resolve the requested internship. Please provide its job ID or select a recommendation.'
    if not ids and context.active_job_id:
        ids = [context.active_job_id]
    if not ids and len(ranked) == 1:
        ids = [ranked[0].job_id]
    if not ids:
        return [], 'Which internship do you mean? Please select a role or recommendation number.'
    if multiple and len(ids) < 2:
        return [], 'Please specify at least two internships to compare.'
    if not multiple and len(ids) > 1:
        return [], 'Please specify one internship for this request.'
    if len(ids) > 20:
        return [], 'Please select no more than 20 internships.'
    return ids, None


def interpret_message(message, context, catalog=()):
    names = detect_intents(message)
    if len(names) > 8:
        return [ConversationIntent(name='clarification', clarification='Please split this request into smaller tasks.')]
    results = []
    for name in names:
        if name in ('recommend_internships', 'general_conversation'):
            results.append(ConversationIntent(name=name))
            continue
        ids, clarification = resolve_references(message, context, catalog, multiple=name in ('compare_internships','career_advice'))
        results.append(ConversationIntent(name=name, job_ids=ids, clarification=clarification))
    return results
