# AI Career Companion — Milestone 4 technical documentation

## Scope and release baseline

Project: AI Career Companion Agent for Internship Matching and Interview Preparation
Program: Infosys Springboard virtual internship
Baseline: committed Milestone 3, `831cb19114126c5f99db92dcad66156b99ea011e`
M4 implementation: application tracking, end-to-end regression, focused retrieval/prompt optimization, final documentation and demonstration instructions.

The project remains a local single-user prototype, not a production recruiting platform. The acceptance procedure below distinguishes completed implementation from the actual workstation's final verification.

## Architecture

```mermaid
flowchart TD
    UI[React / Vite workspace] --> API[FastAPI REST API]
    API --> S[Student profile and resume upload]
    S --> P[PDF / DOCX parsing]
    P --> X[Gemini structured extraction or rules fallback]
    X --> DB[(SQLite candidates, resumes, extractions)]
    DB --> Profile[Structured student profile]
    Profile --> Q[Profile-derived retrieval queries]
    Q --> E[Gemini query embeddings]
    KB[Local internship JSON] --> C[Section-aware chunks]
    C --> D[Gemini document embeddings]
    D --> V[Normalized NumPy vector index, metadata]
    E --> R[Cosine search and job-level aggregation]
    V --> R
    R --> M[Job-resume matching and eligibility ranking]
    Profile --> M
    KB --> M
    M --> G[Skill gap analysis]
    M --> A[Resume / cover letter customization]
    M --> I[Interview preparation]
    Profile --> G
    Profile --> A
    Profile --> I
    API --> Chat[Context-aware conversation coordinator]
    Chat --> M
    Chat --> G
    Chat --> A
    Chat --> I
    Chat --> KB
    UI --> T[Application tracker API]
    KB --> T
    A --> Review[Student review and explicit save]
    Review --> T
    T --> DB2[(SQLite tracked_applications)]
    DB2 --> Dash[Dashboard, status, dates, reminders, saved drafts]
    Dash --> UI
```

The database boxes are logical groups in the same local SQLite database. The tracker is an additional table; existing student and resume data remain unchanged. Catalog roles are resolved server-side and quarantined records are refused. Manual roles are user-provided records and are not represented as verified internship knowledge.

## Major components

| Layer | Key files / technologies | Responsibility |
|---|---|---|
| Frontend | `frontend/src/App.jsx`, components, React, Vite, Tailwind CSS | Profile, resume, skills, recommendations, application generation, interview prep, chat, tracker |
| API | `app/main.py`, `app/routes/`, FastAPI, Pydantic | Validated HTTP requests and orchestration |
| Persistence | `app/database.py`, `app/models.py`, SQLAlchemy, SQLite | Student, resume, extraction and application records |
| Resume extraction | `resume_parser.py`, `structured_extractor.py`, `ai_extractor.py`, `extraction_service.py` | Parse PDF/DOCX, structure evidence, fallback |
| Knowledge base | `data/internships.json`, normalizer, integrity guard | Curated posting records with source provenance |
| RAG | `job_chunker.py`, `job_embedder.py`, `job_retriever.py`, `job_candidate_retriever.py` | Section chunks, embeddings, similarity, aggregation |
| Matching | `job_ranking_engine.py`, comparator, scorer, refinement and explanation modules | Skills, education, experience, projects, eligibility and ranking |
| Skill gaps | `skill_gap_agent.py` and classifiers | Evidence status, priority, explanations, learning actions |
| Application generation | `application_agent.py`, evidence, customizer, cover letter, validator | Supported role-specific drafts and optional AI ordering |
| Interview | `interview_agent.py`, context, guidance, question bank, validator | Role-specific practice, answer guidance and revision topics |
| Conversation | `conversation_agent.py`, context, intent, tools, summary, retrieval | Session context, role resolution, agent routing and evidence |
| Tracker | `tracker_schema.py`, `tracker_service.py`, `routes/tracker.py`, `ApplicationTracker.jsx`, `TrackerSave.jsx` | CRUD, filtering, reminders, reviewed draft attachment |

### Agent contracts

| Agent | Inputs | Outputs and safeguards |
|---|---|---|
| Job-resume matching | Structured profile, candidate jobs, semantic scores | Ranked recommendation records, compatibility, evidence coverage, skill matches, eligibility and explanations; mandatory mismatches ranked after other roles |
| Skill gap | Selected normalized posting, structured profile | Required/preferred skill, experience, education and qualification gaps; partial/missing/unverified/confirmed mismatch evidence and actions |
| Application | Profile, raw normalized extraction, job, candidate contact, tone | Tailored resume, cover letter, evidence report, validation and review warning; unsupported claims not added intentionally |
| Interview | Profile, normalized resume evidence, selected job, difficulty, question count | Technical, resume, project, role and HR practice questions; guidance, revision topics, referenced evidence; not employer-verified questions |
| Conversation | Candidate and resume IDs, message, optional conversation ID | Resolved intents, agent outputs, turn-local evidence and reply; active job retained only with safe selection; ambiguity asks for the title |
| Tracker | Candidate ID, catalog job ID or manual role, dates, statuses, notes, explicitly saved text | Persistent application and dashboard; does not submit job applications or confirm listing availability |

## Dataset, retrieval and matching

The source repository documents LinkedIn Job Postings (2023–2024) as the original dataset, containing 123,849 records before filtering. The local curated dataset has 150 records labeled Real and 20 technology domains. This is historical data, not an active vacancy service.

The archived M3 audit copy was checked in M4: 150 jobs and 871 chunks. One conflicting Raytheon posting (job 3902332069) was detected and remains quarantined; its 14 chunks are skipped. Active retrieval therefore considers up to 149 catalog records and 857 chunks. Nothing is removed from the stored files.

Preprocessing: relevance filter → deduplicate → domain classification → structured requirement extraction → manual overrides → schema validation → runtime integrity check. Chunks carry job, company, domain, location and section labels; maximum content is 250 words, overlap 30 words. Index metadata records exact chunk IDs and the dataset signature. The Gemini model is `gemini-embedding-001`, with 768 float32 dimensions; document and query task types differ. Each vector is L2-normalized. Cosine similarity is calculated by a NumPy matrix–vector product. Original index files are kept unchanged.

| Section | Chunks |
|---|---:|
| Overview | 399 |
| Qualifications | 196 |
| Responsibilities | 151 |
| Skills | 125 |
| Total | 871 |

Retrieval depth remains 15 distinct jobs per query, maximum 40 unique candidate jobs. Source README's M2 experiment selected depth 15 for strongest known Top-10 and Top-20 suitability among the tested settings. The public recommendation API returns up to 20 roles (default 10). M4 does not retune this depth without a new labeled evaluation.

Compatibility weights: required skills 40%, preferred skills 10%, education 15%, experience 15%, projects 10%, semantic relevance 10%. Compatibility = earned weight / evaluated weight × 100. Evidence coverage = evaluated / applicable weight; base ranking = compatibility × coverage, then adjusted by technical evidence factor. Confirmed mandatory education mismatch is handled separately; unknown eligibility is not a claim of rejection or acceptance.

## M4.1 tracker data and API

Table `tracked_applications` has an application UUID, candidate foreign key, optional catalog job ID, company, title, description, optional source link, status, application/deadline/interview/follow-up dates, interview status/outcome, notes, source resume ID, saved resume and cover letter text, last material save and creation/update timestamps.

Unique constraint on candidate plus non-null catalog job ID prevents repeat saves from creating duplicates. Manual entries have no catalog ID and may be created separately. Each operation scopes the database query by candidate ID and application ID. This is not authentication: public/shared deployment requires an authenticated identity mechanism.

The following endpoints are relative to `/tracker/{candidate_id}`.

| Method | Path | Purpose |
|---|---|---|
| POST | /applications | Add catalog role or manual job; repeated catalog save returns existing application (200), new application returns 201 |
| GET | /applications | List and filter company/title, status, active/completed, deadline and applied date ranges |
| GET | /dashboard | Counts; accepts as_of and horizon_days (default 7) |
| GET | /applications/{application_id} | Retrieve saved job and materials |
| PATCH | /applications/{application_id} | Update status, dates, notes, interview outcome; edit manual job metadata |
| PUT | /applications/{application_id}/materials | Explicitly attach student-reviewed text from processed, candidate-owned resume |
| DELETE | /applications/{application_id} | Delete the tracked record and stored drafts (204) |

Catalog job title/company/description are copied from verified local records; they cannot be overwritten in the tracker. Catalog records are not claims of active availability. A user may update lifecycle status and set dates manually. No real application date is fabricated when unknown. Status values support saved, planning, applied, under review, shortlisted, interview scheduled/completed, offer received, rejected, withdrawn. Offer, rejection and withdrawal are treated as completed for dashboard counts. Interview schedule/completion requires a date; completed interviews cannot have a future date. Scheduled interviews on closed records are cancelled. Date filters accept ISO dates.

Reminders cover the next seven days, past-due pending deadlines, scheduled interviews, follow-ups and saved/planning roles. Completed applications do not generate reminders. Reminders are in-app only, calculated as of dashboard loading; no email, calendar or background notification service.

Application materials are saved only through an explicit action after review. The text is the student's saved copy, not a new automatic factual validation. The existing draft generator and its validator remain responsible for the original drafts. The user can download stored text from the tracker. Re-saving materials replaces the previous copy after UI confirmation; there is no version history or DOCX export from the tracker.

## Local operation

PowerShell terminal 1:
```powershell
cd D:\PROJECTS\AI-Career-Companion
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

Terminal 2:
```powershell
cd D:\PROJECTS\AI-Career-Companion\frontend
npm run dev
```

Open http://localhost:5173. FastAPI interactive API docs: http://127.0.0.1:8000/docs. The Vite proxy forwards /api requests to the backend. Existing local dataset, embeddings and GEMINI_API_KEY in the untracked .env are required for live semantic recommendations. No new production dependency or data reindexing is required by M4. For a fresh frontend installation, use npm ci; for the backend, retain the project environment built using requirements.txt. The test runner additionally requires httpx (already needed by the M3 tests).

## Acceptance and verification commands

From the project root in the activated venv:
```powershell
python -m compileall -q app evaluation
python -m evaluation.verify_m4 --require-full-index --frontend
```

This runs unit suites and legacy script suites independently, measures CPU retrieval aggregation, validates original index shape/metadata and self-similarity if present, compares six protected file SHA-256 hashes before and after, builds/lints the frontend, and writes `evaluation/m4_verification_results.json` (ignored by Git). It does not regenerate embeddings. The existing `test_eligibility_coverage` also needs the original local `evaluation/end_to_end_component_diagnostic.json`. Do not fabricate that file; restore the previous evaluation artifact if missing.

Optional actual Gemini retrieval workflow (consumes quota; do not use repeatedly):
```powershell
python -m evaluation.m4_live_smoke
```

It uses a synthetic DOCX, temporary database and upload directory, actual existing index and real Gemini query embeddings. Deterministic parsing and application/interview generation isolate retrieval latency. It reports HTTP consistency and step timings, not new semantic accuracy or token usage. Optional AI ordering of drafts/interview plans and comparison remains subject to API access.

## Release and security limitations

Dataset and embeddings are excluded from Git pending redistribution permissions; the patch does not contain them. Never commit the local .env, database, uploaded resumes or audit archives. Back up the SQLite DB before first restart after installation. Database creation uses SQLAlchemy create_all and adds only the new table. A deployment with an existing table from another tracker implementation requires schema migration review.

This application is for local use; candidate UUID scoping alone is not user authentication. Production safeguards require session/account authorization, row-level access checks, encryption at rest, access logging, secure deletion, rate limits and data retention controls. Use a sample resume when exercising live AI APIs. Verify eligibility, deadlines and availability with original employers.
