"""Full local HTTP workflow: real agents and SQLite, controlled external AI calls.

The vector index and query embeddings are synthetic fixtures. These assertions
validate the retrieval plumbing and evidence consistency, not Gemini relevance.
"""
import io
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from docx import Document
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app import models, extraction_service, job_retriever
from app.conversation_schema import InternshipReference
from app.job_embedder import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, get_dataset_signature
from app.job_chunker import chunk_job
from app.routes import students, resumes, recommendations, skill_gap, applications, interviews, conversations, tracker


def fixture_job(job_id, company, title, skills, domain):
    return dict(job_id=job_id, job_title=title, company=company, location="Test City",
                domain=domain, work_mode="Remote", employment_type="Internship",
                job_description=f"Develop projects using {', '.join(skills)}.",
                required_skills=skills, preferred_skills=[], qualifications=[],
                responsibilities=[f"Build projects using {skills[0]}."],
                education_requirements=None, experience_requirements=None,
                source_type="Synthetic", source_url=None, collected_date=None)


class EndToEnd(unittest.TestCase):
    def test_full_workflow(self):
        with tempfile.TemporaryDirectory() as temp, ExitStack() as patches:
            root = Path(temp)
            upload_dir = root / "uploads"
            upload_dir.mkdir()
            engine = create_engine("sqlite:///" + str(root / "e2e.db"),
                                   connect_args={"check_same_thread": False})
            patches.callback(engine.dispose)
            Base.metadata.create_all(engine)
            session = sessionmaker(bind=engine)
            jobs = [
                fixture_job("J1", "Example Software", "Python Software Intern", ["Python", "Git"], "Software Development"),
                fixture_job("J2", "Example Data", "Data Analytics Intern", ["Python", "SQL"], "Data Science"),
                fixture_job("J3", "Example Networks", "Network Intern", ["TCP/IP"], "Cybersecurity"),
            ]
            # This corrupted record has the strongest mock embedding; it must still be excluded.
            bad = fixture_job("J4", "Example Mixed", "Corrupted Intern", ["Python"], "Software Development")
            bad["job_description"] = "Date Posted: 2024-01-01 Position Role Type: Hybrid Date Posted: 2024-02-01 Position Role Type: Onsite"
            jobs.append(bad)
            chunks = [chunk for job in jobs for chunk in chunk_job(job)]
            vectors = []
            scores = {"J1": .95, "J2": .80, "J3": .05, "J4": 1.0}
            for chunk in chunks:
                score = scores[chunk["job_id"]]
                vector = np.zeros(EMBEDDING_DIMENSIONS, dtype=np.float32)
                vector[:2] = [score, np.sqrt(1 - score**2)]
                vectors.append(vector)
            paths = {"DATASET_PATH": root/"jobs.json", "CHUNKS_PATH": root/"chunks.json",
                     "METADATA_PATH": root/"metadata.json", "EMBEDDINGS_PATH": root/"vectors.npy"}
            paths["DATASET_PATH"].write_text(json.dumps(jobs), encoding="utf-8")
            paths["CHUNKS_PATH"].write_text(json.dumps(chunks), encoding="utf-8")
            paths["METADATA_PATH"].write_text(json.dumps(dict(
                embedding_model=EMBEDDING_MODEL, embedding_dimensions=EMBEDDING_DIMENSIONS,
                total_chunks=len(chunks), chunk_ids=[c["chunk_id"] for c in chunks],
                dataset_signature=get_dataset_signature(chunks))), encoding="utf-8")
            np.save(paths["EMBEDDINGS_PATH"], np.array(vectors))
            for key, value in paths.items():
                patches.enter_context(patch.object(job_retriever, key, value))
            patches.enter_context(patch.object(skill_gap, "DATASET_PATH", paths["DATASET_PATH"]))
            patches.enter_context(patch.object(resumes, "UPLOAD_DIR", upload_dir))
            patches.enter_context(patch.object(extraction_service, "SessionLocal", session))
            patches.enter_context(patch.object(extraction_service, "extract_resume_with_ai", side_effect=ValueError("Offline fixture")))
            query = [1.0] + [0.0]*(EMBEDDING_DIMENSIONS-1)
            embed_calls = []
            def embed_content(**kw):
                embed_calls.append(kw["contents"])
                return SimpleNamespace(embeddings=[SimpleNamespace(values=query)])
            patches.enter_context(patch.object(job_retriever, "create_client", return_value=SimpleNamespace(models=SimpleNamespace(embed_content=embed_content))))
            patches.enter_context(patch("app.conversation_agent.load_catalog", return_value=[
                InternshipReference(job_id=j["job_id"], job_title=j["job_title"], company=j["company"]) for j in jobs
            ]))

            app = FastAPI()
            for route in (students, resumes, recommendations, skill_gap, applications, interviews, conversations, tracker):
                app.include_router(route.router)
            def db_dep():
                with session() as db:
                    yield db
            app.dependency_overrides[get_db] = db_dep
            app.dependency_overrides[conversations.get_session] = db_dep
            with TestClient(app) as client:
                def post(path, body, expected=200):
                    r = client.post(path, json=body)
                    self.assertEqual(r.status_code, expected, f"{path}: {r.text[:1000]}")
                    return r.json()

                candidate = post("/students/", {"full_name":"Integration Student", "email":"integration@example.com"}, 201)["candidate_id"]
                doc = Document()
                for line in ("SKILLS", "Programming: Python, Git", "EDUCATION", "Bachelor of Computer Science",
                             "Example University", "PROJECTS", "Python Web Application", "Built a web application using Python and Git."):
                    doc.add_paragraph(line)
                buf = io.BytesIO()
                doc.save(buf)
                response = client.post(f"/resumes/upload/{candidate}", files={
                    "file": ("sample.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
                self.assertEqual(response.status_code, 201, response.text)
                resume = response.json()["resume_id"]
                extracted = post(f"/resumes/process/{resume}", None)["extracted_data"]
                self.assertIn("Python", str(extracted["skills"]))
                ids = {"candidate_id":candidate, "resume_id":resume}
                result = post("/recommendations/generate", {**ids,"top_k":3})
                recommendations_list = result["recommendations"]
                self.assertEqual(result["candidate_id"], candidate)
                self.assertGreater(len(embed_calls), 0)
                self.assertNotIn("J4", [r["job_id"] for r in recommendations_list])
                self.assertEqual(recommendations_list[0]["job_id"], "J1")
                self.assertEqual(recommendations_list[0]["semantic_score"], float(np.float32(.95)))
                target = {**ids,"job_id":"J1"}
                gap = post("/skill-gap/analyze", target)
                self.assertEqual(gap["job_id"], "J1")
                material = post("/applications/generate", {**target,"use_ai":False})
                self.assertTrue(material["validation"]["passed"])
                self.assertEqual(material["job_id"], "J1")
                self.assertEqual(material["candidate_id"], candidate)
                self.assertNotIn("TCP/IP", material["tailored_resume"]["plain_text"])
                interview = post("/interviews/generate", {**target,"question_count":10,"use_ai":False})
                self.assertEqual(interview["summary"]["total_questions"], 10)
                self.assertTrue(interview["validation"]["passed"])
                self.assertEqual(interview["job_id"], "J1")
                for endpoint in ("/skill-gap/analyze", "/applications/generate", "/interviews/generate"):
                    post(endpoint, {**ids,"job_id":"J4", **({"use_ai":False} if endpoint != "/skill-gap/analyze" else {})}, 409)
                chat = post("/conversations/chat", {**ids,"message":"Tell me more about Python Software Intern","use_ai":False})
                self.assertEqual(chat["active_job_id"], "J1")
                follow = post("/conversations/chat", {**ids,"conversation_id":chat["conversation_id"], "message":"Generate a tailored resume for this internship", "use_ai":False})
                self.assertEqual(follow["tool_results"][0]["tool"], "application")
                self.assertEqual(follow["tool_results"][0]["job_ids"], ["J1"])
                compare = post("/conversations/chat", {**ids,"conversation_id":chat["conversation_id"],"message":"Compare Example Software with Example Data","use_ai":False})
                self.assertEqual(set(compare["tool_results"][0]["job_ids"]), {"J1","J2"})
                self.assertEqual(compare["tool_results"][0]["status"], "success")
                base = f"/tracker/{candidate}"
                saved = post(base+"/applications", {"job_id":"J1"}, 201)
                self.assertEqual(saved["company"], material["company"])
                url = base+"/applications/"+saved["application_id"]
                r = client.put(url+"/materials", json={"resume_id":resume,
                  "tailored_resume":material["tailored_resume"]["plain_text"], "cover_letter":material["cover_letter"]["plain_text"]})
                self.assertEqual(r.status_code, 200, r.text)
                r = client.patch(url, json={"status":"applied", "notes":"Integration check"})
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(client.get(base+"/dashboard").json()["total"], 1)
                self.assertEqual(client.get(url).json()["cover_letter"], material["cover_letter"]["plain_text"])
                with session() as db:
                    self.assertEqual(db.query(models.ResumeExtraction).one().extracted_data, extracted)
                client.delete(f"/conversations/{chat['conversation_id']}", params=ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
