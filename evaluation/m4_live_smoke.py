"""Optional real-index and Gemini test using a temporary DB and synthetic resume.

No student data is read or written. --index-only checks integrity and cosine
retrieval against a known stored document vector without any network call.
"""
import argparse
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path
import tempfile
from time import perf_counter
from unittest.mock import patch
import json

from docx import Document
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app import models, extraction_service, job_retriever
from app.routes import students, resumes, recommendations, skill_gap, applications, interviews, conversations, tracker


def index_check():
    with patch.object(job_retriever, "create_client", return_value=None):
        retriever = job_retriever.JobRetriever()
    import numpy as np
    index = next(i for i, c in enumerate(retriever.chunks) if c["job_id"] not in retriever.quarantined_job_ids)
    vector = retriever.embeddings[index]
    scores = np.clip(retriever.embeddings @ vector, -1, 1)
    hits = retriever.rank_scores(scores, 15)
    assert hits and hits[0]["semantic_score"] >= .999, "Expected near-identical stored vector"
    assert all(row["job_id"] not in retriever.quarantined_job_ids for row in hits)
    assert len({row["job_id"] for row in hits}) == len(hits)
    print(json.dumps({"index_valid":True,"indexed_chunks":len(retriever.chunks),"jobs":len(retriever.jobs),
                      "quarantined":len(retriever.quarantined_job_ids),"self_similarity":hits[0]["semantic_score"]},indent=2))


def live():
    """Use actual configured query embeddings. Application/interview agents remain deterministic."""
    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        root = Path(temp)
        engine = create_engine("sqlite:///"+str(root/"live.db"),connect_args={"check_same_thread":False})
        stack.callback(engine.dispose)
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        directory = root/"uploads"
        directory.mkdir()
        stack.enter_context(patch.object(resumes,"UPLOAD_DIR",directory))
        stack.enter_context(patch.object(extraction_service,"SessionLocal",Session))
        # Isolate retrieval API latency; explicitly use fallback extraction.
        stack.enter_context(patch.object(extraction_service,"extract_resume_with_ai",side_effect=ValueError("Live retrieval smoke: deterministic parsing")))
        app = FastAPI()
        for route in (students,resumes,recommendations,skill_gap,applications,interviews,conversations,tracker):
            app.include_router(route.router)
        def db_dep():
            with Session() as db:
                yield db
        app.dependency_overrides[get_db] = db_dep
        app.dependency_overrides[conversations.get_session] = db_dep
        timings = {}
        with TestClient(app) as client:
            def post(name,path,data,expected=200):
                started=perf_counter()
                response=client.post(path,json=data)
                timings[name]=round(perf_counter()-started,3)
                if response.status_code!=expected:
                    raise RuntimeError(f"{name}: HTTP {response.status_code}: {response.text[:300]}")
                return response.json()
            cid=post("profile","/students/",{"full_name":"Synthetic Evaluation Student","email":"live-test@example.com"},201)["candidate_id"]
            doc=Document()
            for line in ["SKILLS","Programming: Python, Java, C++, JavaScript, Git","EDUCATION","Bachelor of Computer Science","Example University","PROJECTS","Python Web Application","Built a web application using Python and Git."]:
                doc.add_paragraph(line)
            buffer=BytesIO()
            doc.save(buffer)
            started=perf_counter()
            r=client.post(f"/resumes/upload/{cid}",files={"file":("sample.docx",buffer.getvalue(),"application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
            timings["upload"]=round(perf_counter()-started,3)
            assert r.status_code==201,r.text
            rid=r.json()["resume_id"]
            post("parse",f"/resumes/process/{rid}",None)
            ids={"candidate_id":cid,"resume_id":rid}
            matches=post("real_embedding_retrieval_and_matching","/recommendations/generate",{**ids,"top_k":5})
            assert matches["recommendations"],"No recommendation returned"
            eligible=[r for r in matches["recommendations"] if not r["mandatory_eligibility_mismatch"]]
            selected=(eligible or matches["recommendations"])[0]
            jid=selected["job_id"]
            selected_ids={**ids,"job_id":jid}
            gap=post("skill_gap","/skill-gap/analyze",selected_ids)
            materials=post("application","/applications/generate",{**selected_ids,"use_ai":False})
            plan=post("interview","/interviews/generate",{**selected_ids,"use_ai":False,"question_count":10})
            assert gap["job_id"]==materials["job_id"]==plan["job_id"]==jid
            assert materials["validation"]["passed"] and plan["validation"]["passed"]
            chat=post("chat","/conversations/chat",{**ids,"message":f"Tell me more about job ID {jid}","use_ai":False})
            assert chat["active_job_id"]==jid
            follow=post("chat_follow_up","/conversations/chat",{**ids,"conversation_id":chat["conversation_id"],"message":"What skills am I missing for this internship?","use_ai":False})
            assert follow["tool_results"][0]["job_ids"]==[jid]
            saved=post("tracker",f"/tracker/{cid}/applications",{"job_id":jid},201)
            r=client.put(f"/tracker/{cid}/applications/{saved['application_id']}/materials",json={"resume_id":rid,"tailored_resume":materials["tailored_resume"]["plain_text"],"cover_letter":materials["cover_letter"]["plain_text"]})
            assert r.status_code==200,r.text
            assert client.get(f"/tracker/{cid}/dashboard").json()["total"]==1
            client.delete(f"/conversations/{chat['conversation_id']}",params=ids)
            print(json.dumps({"result":"PASS","selected_job":jid,"timings_seconds":timings,
                              "returned_jobs":len(matches["recommendations"]),
                              "note":"Synthetic resume, live query embeddings, deterministic drafts; no hiring or availability claims. Token consumption not measured."},indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-only",action="store_true")
    args=parser.parse_args()
    index_check()
    if not args.index_only:
        live()
