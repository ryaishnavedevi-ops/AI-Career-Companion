# AI Career Companion Agent
## Internship Matching and Interview Preparation
**Final project report | Infosys Springboard Virtual Internship | 22 December 2026**
Mentor: Devender Pratap
Release baseline: M3 commit 831cb19; M4 implementation prepared and tested against that source. Windows verification passed all 47 checks on 22 December 2026.

### Abstract

AI Career Companion integrates a curated internship knowledge base, retrieval-augmented matching, structured resume analysis and multiple specialized career agents into a single local web application. It assists students with discovering opportunities, understanding their compatibility and qualification gaps, preparing evidence-grounded application drafts, practicing interviews and tracking application progress. Milestone 4 adds persistent lifecycle management, in-app reminders, an application dashboard, end-to-end validation and targeted retrieval and conversational refinements. The system is designed to distinguish missing evidence from confirmed ineligibility and to avoid treating compatibility as a hiring probability. Historical listings require independent availability verification.

## 1. Introduction

Students frequently need to search job portals, interpret diverse qualification statements and repeatedly adapt their resumes. AI Career Companion brings these tasks into a coherent workflow. The solution combines rule-based processing, semantic retrieval and narrowly constrained AI assistance; it does not automate employer decisions.

## 2. Problem statement

Manual internship searching is time-consuming and often produces noisy recommendations. A student may satisfy technical skills while failing a mandatory degree requirement, or may possess a skill that is poorly documented in a resume. Generic application materials and interview guidance ignore role context. Tracking deadlines, correspondence and interview results separately further fragments the process. The project addresses these limitations with traceable evidence, explicit eligibility checks and persistent tracking.

## 3. Objectives

- Extract and structure student resume evidence from PDF and DOCX.
- Retrieve relevant internships and rank compatibility using technical, academic and experience criteria.
- Identify evidence and qualification gaps and recommend practical improvement actions.
- Create role-specific resume and cover letter drafts without inventing unsupported achievements.
- Generate personalized interview questions, guidance and revision topics.
- Maintain conversation context, handle ambiguity and support role comparison.
- Track applications, dates, interview outcomes and reviewed drafts in one workspace.
- Validate the integrated pipeline, optimize safe components and document reproducible results.

## 4. System requirements

The application runs locally using Python, FastAPI, Uvicorn, SQLAlchemy, SQLite, Pydantic, NumPy, PyMuPDF, Python-DOCX, Gemini API, and a React/Vite frontend styled with Tailwind CSS. A compatible Python virtual environment and Node/npm are required; use the existing requirements and lockfile. Live embedding calls need a configured Gemini API key and internet access. The curated data and vector artifacts are stored locally, not tracked by Git. The system is intended for a single student workstation rather than an authenticated public deployment.

## 5. System architecture

The frontend invokes REST endpoints through Vite's API proxy. The backend validates candidate and resume relationships, parses documents and constructs a structured profile. Semantic retrieval compares query and internship vectors. A matching agent evaluates retrieved jobs before downstream agents generate gap reports, application drafts and interview plans. The conversation coordinator resolves natural-language requests to those same services. Reviewed application materials and lifecycle details are persisted in a new SQLite tracker table.

```text
React workspace → FastAPI API → Student/resume records (SQLite)
                       │
                       ├─ Profile → RAG → matching → skill gap
                       │                            → application drafts
                       │                            → interview preparation
                       ├─ Conversation coordinator → existing agents + evidence
                       └─ Application tracker → SQLite → dashboard/reminders
Local internship JSON → chunking → Gemini embeddings → NumPy vector index
```

Detailed architecture, endpoint contracts and implementation files are in docs/M4_TECHNICAL_DOCUMENTATION.md.

## 6. Dataset and knowledge base

The prior M2 documentation records 123,849 original LinkedIn 2023–2024 postings, filtered to 150 curated internship records across 20 technology domains. All 150 are labeled Real by the source metadata, but they are historical records and current availability is unverified. Major categories include software development (24), information technology (16), AI and machine learning (15), data analytics (15), data science (12), cybersecurity (11), and 14 other domains (57 combined).

Preprocessing covers filtering, deduplication, classification, structured extraction, manual overrides and schema validation. M3 introduced runtime quarantine for conflicting source records: one Raytheon record contains concatenated roles, so 149 records remain usable for retrieval. The original dataset is not overwritten. The archived dataset/chunks/metadata supplied for M4 match previously recorded SHA-256 hashes.

## 7. Retrieval-augmented generation pipeline

Job descriptions are split by overview, responsibilities, skills and qualifications. The original index has 871 chunks: 399 overview, 151 responsibilities, 125 skills and 196 qualifications. Content windows are 250 words with a 30-word overlap; metadata is prefixed to each chunk. Gemini embedding model gemini-embedding-001 produces 768-dimensional normalized vectors (float32); a persistent NumPy matrix supports exact cosine similarity. Query embeddings use the retrieval-query task type. Top-K aggregation retrieves distinct jobs and three supporting chunks per job, excluding the 14 chunks of the quarantined record. Candidate retrieval keeps depth 15 per query and a 40-candidate cap; the existing evidence-aware ranking then orders results.

## 8. Multi-agent architecture

Agent orchestration is modular, with a common structured profile and normalized job identity. The matching and skill-gap agents use deterministic comparisons; application and interview agents build deterministic evidence-based outputs with optional AI-assisted ordering; the career assistant resolves intent, invokes tools and returns grounded summaries and supporting evidence. The tracker is a separate persistent module consuming student-reviewed output.

## 9. Agent design and implementation

- Job-resume matching: compares required/preferred skills, education, experience, projects and semantic relevance, reporting compatibility, evidence coverage and ranking. Weights are 40%, 10%, 15%, 15%, 10% and 10% respectively. Mandatory eligibility mismatch is separately identified and de-prioritized.
- Skill gap analysis: classifies missing/partial evidence, preferred gaps, experience and qualifications; attaches priority, rationale and improvement recommendations.
- Application customization: selects supported resume evidence, prioritizes relevant sections, creates tailored resume and cover letter text, validates links to original evidence and requires student review.
- Interview preparation: generates technical, resume, project, role-specific and HR practice questions with answer approaches and revision topics.
- Conversational assistant: supports recommendations, named or ordinal reference resolution, role details, eligibility, gaps, application drafts, interview plans and comparison. M4 recognizes the phrase “Generate a tailored resume” and shows title options when a company name matches multiple roles.

## 10. Application tracking module

The new SQLAlchemy tracked_applications table stores candidate-scoped role snapshots, optional catalog job IDs, application and deadline dates, status, interview date/status/outcome, follow-up date, notes and reviewed resume/cover letter text. Users save roles from recommendation cards or the assistant, add manual opportunities, edit status and notes, schedule interviews, filter by company/title/status/date, and view active and completed records.

The dashboard provides totals, active applications, upcoming and overdue deadlines, scheduled interviews, offers, rejected and pending applications. In-app reminders cover seven days and overdue tasks. Repeated saves of the same catalog role are idempotent. Draft attachment requires candidate-owned processed resume evidence and an explicit student save; the tracker does not independently certify edited claims. It does not submit applications, send email reminders or track employer responses automatically.

## 11. Testing and evaluation

M4 validation used archived production catalog/chunk metadata, isolated SQLite test databases, controlled synthetic vectors and synthetic student resumes. The end-to-end HTTP integration test exercised real student creation, DOCX upload, parsing, candidate retrieval, ranking, skill gap analysis, resume/cover letter generation, interview generation, chat and tracker persistence. Only external extraction and embedding services were replaced by controlled fixtures. The actual browser smoke test used the real local catalog and a synthetic student, including Adobe draft generation through chat, saving reviewed drafts, downloading text and changing interview dates/status.

The Windows run covered 43 test suites, the CPU benchmark, original vector index validation, frontend build and lint. The historical eligibility regression passed with the original diagnostic file. The index contained 871 chunks across 150 jobs with one quarantined record. Self-similarity measured 0.99999988. The student also demonstrated saving the Adobe role, scheduling an interview and follow-up, viewing both saved drafts and downloading both text files. The sample profile contained placeholder data and the resume showed broken lines. Students should review both exports before use.

## 12. Results and analysis

| Measurement | Result |
|---|---|
| Regression/verification commands | 47 of 47 passed on Windows |
| New tracker tests | 7/7 passed |
| Full HTTP workflow test | 1/1 passed |
| Optimization and actual-catalog consistency tests | 5/5 passed |
| Frontend production build and ESLint | Passed |
| Browser functional smoke test | Passed; no page errors or horizontal mobile overflow |
| Protected data available here | 6/6 hashes unchanged on Windows |
| Retrieval aggregation equivalence | 200/200 outputs identical at depth 15 |
| Median CPU aggregation | 0.399 ms baseline, 0.218 ms optimized (45.36% lower) |

CPU benchmark uses synthetic score arrays over the 871 real archived chunk records. It isolates aggregation rather than Gemini, full search or total response latency; it does not prove semantic accuracy improvement.

M2's previously documented matching-only pairwise ranking accuracy was 88.46% (46/52 annotated pairs), versus 73.08% (38/52) initially. Its live evaluation retrieved 19/25 known relevant pairs and 17/17 known suitable pairs and reported a mean profile execution time of 2.51 seconds. These are historical, partially annotated, not independently human-validated results; M4 does not claim a newly measured accuracy or live latency. The selected chunking, embedding model and retrieval settings remain unchanged because new quality gains cannot be established without fresh labeled data and a live retrieval evaluation. Prompt refinements clarify evidence priority, treat source content as data, and confine optional AI outputs. Matching regression safeguards distinguish language alternatives, missing evidence and mandatory degree restrictions without reweighting scores.

## 13. Limitations

- Historical postings are not verified open vacancies; no live scraping or employer integration.
- The selected dataset is small and partially annotated; some job text may be incomplete or noisy.
- Semantic relevance and matching scores do not measure hiring probability. Eligibility should be independently confirmed.
- Gemini availability, quotas and network connectivity affect live retrieval; actual query embeddings and token consumption were not measured in this workspace.
- Conversation state is held in memory; the tracker persists only explicitly saved application information.
- Reminders are in-app only; saved material drafts require user review; no revision history is retained.
- Candidate-scoped UUID access is not authentication; the application is a local prototype. No production concurrency, access-control or scalability guarantees are made.

## 14. Future scope

Introduce verified live vacancy sources with permission, stronger dataset labeling and evaluation, production authentication and encryption, asynchronous jobs and secure notification delivery, calendar integration, document version history, multilingual career guidance, larger-index similarity benchmarking and token/latency instrumentation. A fresh M4 live benchmark and independent human relevance judgments are recommended before claiming improved semantic retrieval quality or production scalability.

## 15. Conclusion

AI Career Companion integrates student information, resume evidence, semantic matching, career agents and application lifecycle management into a coherent local workflow. M4 implements the tracker, delivers a reproducible testing harness, reduces retrieval aggregation work without changing ranked output, improves natural-language handling and completes written technical documentation and demonstration instructions. The Windows verification passed all 47 checks. Live Gemini latency and semantic quality remain unevaluated in this run. The system supports informed career decisions while preserving human judgment over eligibility, document accuracy and actual application submission.

## References and reproducibility

- AI Career Companion project repository: https://github.com/ryaishnavedevi-ops/AI-Career-Companion (baseline commit 831cb19).
- Repository README, sections “Internship Knowledge Base,” “RAG Pipeline and Semantic Search,” “Matching and Retrieval Evaluation,” and Milestone 3 agent documentation.
- docs/M3_COMPLETION.md; original M3 evidence, integration and quarantine verification.
- docs/M4_TECHNICAL_DOCUMENTATION.md and docs/M4_FINAL_DEMONSTRATION.md; M4 implementation and demo instructions.
- evaluation/test_tracker.py, evaluation/test_m4_end_to_end.py, evaluation/test_m4_optimization.py, evaluation/verify_m4.py and evaluation/m4_live_smoke.py; reproducible checks.
- Windows verification output, original index check and protected file hashes, 22 December 2026.

Run the original project on Windows, then execute python -m evaluation.verify_m4 --require-full-index --frontend. Optionally execute python -m evaluation.m4_live_smoke for real Gemini query embedding smoke validation. Do not commit generated private test artifacts, source datasets or API keys.
