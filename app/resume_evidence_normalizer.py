"""Adapt JSON resume records to evidence lines without modifying stored data."""
import re

SECTIONS = ('skills', 'education', 'experience', 'projects', 'certifications', 'awards', 'languages')


def normalize_resume_evidence(data):
    if not isinstance(data, dict):
        raise ValueError('Extracted resume data must be a dictionary')

    def lines(value, label=''):
        if isinstance(value, str):
            value = ' '.join(value.split())
            if value:
                yield f'{label}: {value}' if label else value
        elif isinstance(value, dict):
            for key, item in value.items():
                if isinstance(key, str):
                    field = re.sub(r'[_-]+', ' ', key).strip()
                    yield from lines(item, f'{label} / {field}' if label else field)
        elif isinstance(value, list):
            for item in value:
                yield from lines(item, label)
        elif isinstance(value, (int, float)) and not isinstance(value, bool) and label:
            yield f'{label}: {value}'

    result = {}
    for section in SECTIONS:
        values = data.get(section, [])
        if not isinstance(values, list):
            raise ValueError(f'Resume section {section} must be a list')
        statements = []
        for value in values:
            if isinstance(value, dict) and section in ('education', 'projects', 'experience'):
                parts = list(lines(value))
                if parts:
                    statements.append('; '.join(parts))
            else:
                statements.extend(lines(value))
        result[section] = list(dict.fromkeys(statements))
    return result
