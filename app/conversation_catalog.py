"""Read trusted local internship references without exposing full records."""
import json
from pathlib import Path
from .conversation_schema import InternshipReference


def load_catalog():
    path = Path(__file__).resolve().parents[1] / 'data' / 'internships.json'
    with path.open(encoding='utf-8') as file:
        rows = json.load(file)
    if not isinstance(rows, list):
        raise ValueError('Invalid internship catalog')
    refs = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        try:
            refs.append(InternshipReference(job_id=str(row.get('job_id') or ''), job_title=row.get('job_title'), company=row.get('company')))
        except ValueError:
            continue
    return refs
