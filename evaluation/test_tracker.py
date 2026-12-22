"""Application tracker API and persistence regression coverage."""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.models import Candidate, Resume
from app.routes import tracker, skill_gap
from unittest.mock import patch
import json


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = create_engine("sqlite:///" + str(Path(self.temp.name) / "tracker.db"),
                                    connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)
        with self.session() as db:
            db.add_all([Candidate(candidate_id="one", full_name="One", email="one@example.com"),
                        Candidate(candidate_id="two", full_name="Two", email="two@example.com")])
            db.add_all([Resume(resume_id="r1", candidate_id="one", file_name="resume.pdf",
                               file_path="r1.pdf", file_type=".pdf", file_size=1, parsing_status="completed"),
                        Resume(resume_id="r2", candidate_id="two", file_name="other.pdf",
                               file_path="r2.pdf", file_type=".pdf", file_size=1, parsing_status="completed"),
                        Resume(resume_id="pending", candidate_id="one", file_name="pending.pdf",
                               file_path="pending.pdf", file_type=".pdf", file_size=1, parsing_status="pending")])
            db.commit()
        app = FastAPI()
        app.include_router(tracker.router)
        def session_dep():
            with self.session() as db:
                yield db
        app.dependency_overrides[get_db] = session_dep
        self.client = TestClient(app)
        self.base = "/tracker/one"
        self.today = date.today()
        job = dict(job_id="J", company="Acme", job_title="Python Intern",
                   job_description="Build software with Python.", source_url="https://example.com/job",
                   required_skills=["Python"])
        bad = dict(job, job_id="BAD", job_description="Date Posted: 2024-01-01 Position Role Type: Hybrid Date Posted: 2024-02-01 Position Role Type: Onsite")
        path = Path(self.temp.name) / "jobs.json"
        path.write_text(json.dumps([job, bad]), encoding="utf-8")
        self.patch = patch.object(skill_gap, "DATASET_PATH", path)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.client.close()
        self.engine.dispose()
        self.temp.cleanup()

    def create(self, **payload):
        r = self.client.post(self.base + "/applications", json=payload)
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def url(self, row):
        return self.base + "/applications/" + row["application_id"]

    def test_catalog_and_duplicates(self):
        row = self.create(job_id="J")
        self.assertEqual(row["company"], "Acme")
        self.assertEqual(row["status"], "saved")
        self.assertEqual(row["source_url"], "https://example.com/job")
        r = self.client.patch(self.url(row), json={"notes": "Keep this"})
        self.assertEqual(r.status_code, 200)
        repeat = self.client.post(self.base + "/applications", json={"job_id": "J"})
        self.assertEqual(repeat.status_code, 200)
        self.assertEqual(repeat.json()["application_id"], row["application_id"])
        self.assertEqual(repeat.json()["notes"], "Keep this")
        self.assertEqual(len(self.client.get(self.base + "/applications").json()), 1)

    def test_manual_and_validation(self):
        row = self.create(company="Manual", job_title="Research Intern", description="Research")
        self.assertIsNone(row["job_id"])
        self.assertEqual(self.client.post(self.base + "/applications", json={"company":"Missing title"}).status_code, 422)
        self.assertEqual(self.client.post(self.base + "/applications", json={"company":"A","job_title":"B","job_id":"J"}).status_code, 422)
        self.assertEqual(self.client.patch(self.url(row), json={"status":"unknown"}).status_code, 422)
        self.assertEqual(self.client.patch(self.url(row), json={"notes":None}).status_code, 422)
        self.assertEqual(self.client.patch(self.url(row), json={"candidate_id":"two"}).status_code, 422)
        self.assertEqual(self.client.patch(self.url(row), json={"company":"New name"}).json()["company"], "New name")

    def test_quarantine_and_not_found(self):
        for job, expected in [("BAD", 409), ("UNKNOWN", 404)]:
            self.assertEqual(self.client.post(self.base + "/applications", json={"job_id":job}).status_code, expected)
        self.assertEqual(self.client.get("/tracker/unknown/dashboard").status_code, 404)
        row = self.create(job_id="J")
        self.assertEqual(self.client.patch(self.url(row), json={"company":"Wrong"}).status_code, 422)

    def test_status_and_interview(self):
        row = self.create(job_id="J")
        url = self.url(row)
        self.assertEqual(self.client.patch(url, json={"status":"interview_scheduled"}).status_code, 422)
        r = self.client.patch(url, json={"status":"interview_scheduled", "interview_date": (self.today+timedelta(days=1)).isoformat()})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["interview_status"], "scheduled")
        self.assertEqual(self.client.patch(url, json={"status":"interview_completed"}).status_code, 422)
        r = self.client.patch(url, json={"status":"interview_completed", "interview_date":self.today.isoformat(), "interview_outcome":"Finished"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["interview_status"], "completed")
        self.assertEqual(self.client.patch(url, json={"status":"offer_received"}).status_code, 200)
        dash = self.client.get(self.base + "/dashboard").json()
        self.assertEqual((dash["completed"], dash["offers_received"], dash["interviews_scheduled"]), (1,1,0))

    def test_dashboard_and_filter(self):
        past = (self.today-timedelta(days=1)).isoformat()
        soon = (self.today+timedelta(days=2)).isoformat()
        row = self.create(job_id="J", deadline=soon)
        other = self.create(company="Other", job_title="Web Intern", deadline=past)
        self.client.patch(self.url(row), json={"follow_up_date":soon})
        self.client.patch(self.url(other), json={"notes":"Pending"})
        dash = self.client.get(self.base + "/dashboard", params={"as_of":self.today.isoformat()}).json()
        self.assertEqual((dash["total"], dash["active"], dash["upcoming_deadlines"], dash["overdue_deadlines"]), (2,2,1,1))
        self.assertEqual(len(dash["reminders"]), 5)
        self.assertEqual(len(self.client.get(self.base + "/applications", params={"search":"PYTHON","deadline_from":soon}).json()), 1)
        self.client.patch(self.url(other), json={"status":"rejected", "application_date":past})
        filtered = self.client.get(self.base + "/applications", params={"applied_from":past,"activity":"completed"}).json()
        self.assertEqual([r["application_id"] for r in filtered], [other["application_id"]])
        self.assertEqual(self.client.get(self.base + "/dashboard").json()["overdue_deadlines"], 0)
        self.assertEqual(self.client.get(self.base + "/applications", params={"deadline_from":soon,"deadline_to":past}).status_code, 422)

    def test_materials_and_persistence(self):
        row = self.create(job_id="J")
        url = self.url(row)
        materials = {"resume_id":"r1","tailored_resume":"Python project","cover_letter":"I have Python experience"}
        self.assertEqual(self.client.put(url + "/materials", json={**materials,"resume_id":"r2"}).status_code, 404)
        self.assertEqual(self.client.put(url + "/materials", json={**materials,"resume_id":"pending"}).status_code, 409)
        self.assertEqual(self.client.put(url + "/materials", json={**materials,"cover_letter":""}).status_code, 422)
        r = self.client.put(url + "/materials", json=materials)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["cover_letter"], materials["cover_letter"])
        # Reopen a separate session to verify persisted values.
        from app.models import TrackedApplication
        with self.session() as db:
            self.assertEqual(db.get(TrackedApplication, row["application_id"]).tailored_resume, "Python project")
        self.assertEqual(self.client.get(url).json()["material_resume_id"], "r1")

    def test_candidate_scope_and_delete(self):
        row = self.create(job_id="J")
        other_url = self.url(row).replace("/one/", "/two/")
        self.assertEqual(self.client.get(other_url).status_code, 404)
        self.assertEqual(self.client.patch(other_url, json={"notes":"x"}).status_code, 404)
        self.assertEqual(self.client.delete(other_url).status_code, 404)
        self.assertEqual(self.client.get("/tracker/two/applications").json(), [])
        self.assertEqual(self.client.delete(self.url(row)).status_code, 204)
        self.assertEqual(self.client.get(self.url(row)).status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
