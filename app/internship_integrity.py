"""Conservative quarantine of records with repeated posting metadata."""
import re
from datetime import date

WARNING = "This internship record contains conflicting information from multiple job postings. Reliable assessment is unavailable until the source is verified. Please select another internship."

class InternshipIntegrityError(ValueError):
    pass

def is_quarantined(job):
    text = job.get("job_description") or ""
    if not isinstance(text, str):
        return False
    dates = re.findall(r"\bDate Posted:\s*(\d{4}-\d{2}-\d{2})", text, re.I)
    modes = re.findall(r"\bPosition Role Type:\s*(Hybrid|On[- ]?site|Remote)\b", text, re.I)
    locations = re.findall(r"\bLocation:\s*([^\n]+?)(?=\s*Position Role Type:)", text, re.I)
    return len(dates) > 1 and (len(set(dates)) > 1 or len(set(x.lower() for x in modes)) > 1 or len(set(locations)) > 1)

def require_clean(job):
    if is_quarantined(job):
        raise InternshipIntegrityError(WARNING)

def historical_warning(job, year=None):
    year = date.today().year if year is None else year
    title = str(job.get("job_title") or "")
    years = re.findall(r"\b(20\d{2})\b", title)
    if years and max(map(int, years)) < year:
        return "Historical listing: the title refers to a past year; current availability is not verified."
    return "Listing availability is not verified."
