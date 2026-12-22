"""Pure tracker business logic: status/date consistency and reminders."""
from datetime import date, timedelta

from .tracker_schema import CLOSED_STATUSES, PENDING_STATUSES, Reminder, TrackerDashboard


def apply_changes(row, changes, today):
    """Validate the resulting state before mutating the persisted record."""
    changes = dict(changes)
    status = changes.get("status", row.status)
    interview_status = changes.get("interview_status", row.interview_status)
    interview_date = changes.get("interview_date", row.interview_date)
    if status == "interview_scheduled":
        if interview_status == "cancelled" and "status" not in changes:
            raise ValueError("Change the application status when cancelling its scheduled interview.")
        if "interview_status" in changes and interview_status != "scheduled":
            raise ValueError("A scheduled interview requires interview status Scheduled.")
        changes["interview_status"] = interview_status = "scheduled"
    elif status == "interview_completed":
        if "interview_status" in changes and interview_status != "completed":
            raise ValueError("A completed interview requires interview status Completed.")
        changes["interview_status"] = interview_status = "completed"
    if status in CLOSED_STATUSES and interview_status == "scheduled":
        if changes.get("interview_status") == "scheduled":
            raise ValueError("A closed application cannot have a scheduled interview.")
        changes["interview_status"] = interview_status = "cancelled"
    if interview_status in {"scheduled", "completed"} and interview_date is None:
        raise ValueError("Enter the interview date for a scheduled or completed interview.")
    if interview_status == "completed" and interview_date > today:
        raise ValueError("A completed interview cannot have a future date.")
    if changes.get("application_date") and changes["application_date"] > today:
        raise ValueError("Application date cannot be in the future.")
    for key, value in changes.items():
        setattr(row, key, value)
    return row


def build_dashboard(rows, today: date, horizon_days: int = 7):
    cutoff = today + timedelta(days=horizon_days)
    active = [row for row in rows if row.status not in CLOSED_STATUSES]
    pending = [row for row in active if row.status in PENDING_STATUSES]
    reminders = []

    def add(row, kind, due_date):
        reminders.append(Reminder(
            application_id=row.application_id, company=row.company, job_title=row.job_title,
            kind=kind, due_date=due_date, overdue=due_date is not None and due_date < today,
        ))

    for row in active:
        if row.status in PENDING_STATUSES:
            if row.deadline and row.deadline <= cutoff:
                add(row, "deadline", row.deadline)
            add(row, "pending_application", row.deadline)
        if row.interview_status == "scheduled" and row.interview_date and row.interview_date <= cutoff:
            add(row, "interview", row.interview_date)
        if row.follow_up_date and row.follow_up_date <= cutoff:
            add(row, "follow_up", row.follow_up_date)
    reminders.sort(key=lambda r: (r.due_date is None, r.due_date or date.max, r.kind, r.application_id))
    return TrackerDashboard(
        total=len(rows), active=len(active), completed=len(rows) - len(active),
        upcoming_deadlines=sum(today <= r.deadline <= cutoff for r in pending if r.deadline),
        overdue_deadlines=sum(r.deadline < today for r in pending if r.deadline),
        interviews_scheduled=sum(r.interview_status == "scheduled" for r in active),
        offers_received=sum(r.status == "offer_received" for r in rows),
        rejected=sum(r.status == "rejected" for r in rows),
        pending_applications=len(pending), reminders=reminders, as_of=today, horizon_days=horizon_days,
    )
