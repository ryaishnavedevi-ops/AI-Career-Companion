# Final demonstration — 5–7 minutes

## Prepare

1. Activate the backend environment and start Uvicorn; start Vite in a second terminal. Open the app at http://localhost:5173.
2. Confirm there is a usable local historical dataset and vector index; for live recommendations confirm Gemini configuration. Use a synthetic student and sample resume when presenting, not private data.
3. Run `python -m evaluation.verify_m4 --require-full-index --frontend` and retain its output. If quota permits, run `python -m evaluation.m4_live_smoke` once. Keep the result report and screenshots of the working page for the presentation.
4. If live Gemini retrieval is temporarily unavailable, explicitly say so. Use a known historical role by exact title in Career Assistant to demonstrate deterministic tools. Do not fabricate new recommendations or say an archived role is open.

## Demo flow

| Time | Screen/action | Explain |
|---|---|---|
| 0:00–0:40 | My Profile; create/select profile | Structured candidate identity and local data storage |
| 0:40–1:15 | My Resume; upload sample PDF/DOCX and process | Text extraction, skill and project evidence, Gemini or rules fallback |
| 1:15–2:00 | Recommendations; generate roles | RAG retrieves relevant chunks; structured matching ranks suitability, not hiring probability |
| 2:00–2:40 | Select a role; Analyze Skill Gaps | Missing evidence is different from missing ability; mandatory education gates remain separate |
| 2:40–3:20 | Generate resume and cover letter; review | Grounded drafts, supported keywords, manual review; save reviewed materials |
| 3:20–4:00 | Interview Preparation; generate 10–15 questions | Technical, project, resume, role and HR practice with guidance |
| 4:00–4:45 | Career Assistant; ask a named-role follow-up | Context retention, deterministic intent routing, supporting evidence |
| 4:45–6:00 | Application Tracker; edit saved role | Status, notes, dates, dashboard, reminders; verify saved materials; filter and refresh to show persistence |
| 6:00–7:00 | Testing and limitations | New tracker, integration and optimization tests; actual results, historical dataset, no hiring guarantees, no automated submission |

## Suggested chatbot prompts

- Recommend suitable internships based on my resume.
- Compare the first two recommended internships.
- Tell me more about 2024 Intern - Software Engineer at Adobe.
- What skills and qualifications am I missing for this internship?
- Am I eligible for this internship based on my resume?
- Generate a tailored resume for this internship.
- Generate a cover letter and tailored resume for this internship.
- Prepare me for an interview for this internship.
- What projects should I build to improve my skills?

If several jobs match a company name, the system asks for the specific title instead of guessing. Do not use a quarantined role for application generation; demonstrate the refusal if asked about data integrity.

## Tracker browser acceptance checklist

- Saving a recommendation creates a saved entry, repeated saves do not duplicate it.
- Add a manual sample application, provide a future deadline, notes and follow-up date.
- Set its status to Applied, then Interview scheduled with a date; verify dashboard counts.
- Change interview status to Completed, record outcome, set Offer received or Rejected; verify completed filters.
- Search by company/title and filter by status, deadline and application date.
- Generate drafts through the standalone application panel or assistant, review and save. Open tracker and view/download both text files.
- Refresh browser; data remains in SQLite. Test on a mobile-width viewport.
- Remove the demo record only after explicit confirmation.
- Never use this tracker to imply that an application has been sent automatically.

## Closing statement

The system connects internship retrieval, evidence-based matching, skill gap analysis, application customization, interview preparation, conversation context and persistent tracking. Its scores guide decisions rather than predict hiring. Evaluation of relevance remains limited by historical and partially annotated data; reliable current listings, authenticated multi-user access and automated reminders are future extensions.
