"""Exercise standalone HTTP routes with real deterministic agents and in-memory DB."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.models import Candidate, Resume, ResumeExtraction
from app.routes import applications, interviews, skill_gap
from app.internship_integrity import WARNING

class StandaloneResumeIntegration(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite://', poolclass=StaticPool,
                                    connect_args={'check_same_thread': False})
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.data = {'skills': ['Python', 'Git'],
                     'education': [{'qualification': 'Bachelor of Computer Science', 'institution': 'Example University'}],
                     'projects': [{'title': 'Flask Web Application', 'description': 'Built a Flask application using Python.'}],
                     'experience': [{'role': 'Software Intern', 'description': 'Developed Python applications.'}]}
        self.db.add(Candidate(candidate_id='C', full_name='Test Student', email='student@example.com'))
        self.db.add(Resume(resume_id='R', candidate_id='C', file_name='test.pdf', file_path='test.pdf', file_type='pdf', file_size=1, parsing_status='completed'))
        self.db.add(ResumeExtraction(resume_id='R', extracted_data=deepcopy(self.data)))
        self.db.commit()
        app = FastAPI()
        for route in (applications, interviews):
            app.include_router(route.router)
        app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(app)
        self.job = {'job_id': 'J', 'job_title': 'Software Engineering Intern', 'company': 'Test Company', 'required_skills': ['Python'], 'preferred_skills': ['Git']}
        self.body = {'candidate_id': 'C', 'resume_id': 'R', 'job_id': 'J', 'use_ai': False}

    def tearDown(self):
        self.client.close()
        self.db.close()
        self.engine.dispose()

    def check_route(self, route, endpoint, quarantined=False):
        job = dict(self.job)
        if quarantined:
            job['job_description'] = 'Date Posted: 2024-01-01 Position Role Type: Hybrid Date Posted: 2024-02-01 Position Role Type: Onsite'
        with patch.object(skill_gap, 'DATASET_PATH') as path:
            import json
            from io import StringIO
            path.open.return_value = StringIO(json.dumps([job]))
            response = self.client.post(endpoint, json=self.body)
        self.assertEqual(response.status_code, 409 if quarantined else 200, response.text)
        if quarantined:
            self.assertEqual(response.json()['detail'], WARNING)
        else:
            self.assertTrue(response.json()['validation']['passed'])
        self.db.expire_all()
        self.assertEqual(self.db.query(ResumeExtraction).one().extracted_data, self.data)

    def test_application(self):
        self.check_route(applications, '/applications/generate')

    def test_interview(self):
        self.check_route(interviews, '/interviews/generate')

    def test_application_quarantine(self):
        self.check_route(applications, '/applications/generate', True)

    def test_interview_quarantine(self):
        self.check_route(interviews, '/interviews/generate', True)
