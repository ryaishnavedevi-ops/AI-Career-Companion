import TrackerSave from "./TrackerSave";

import { useEffect, useRef, useState } from "react";

import {
  FileText,
  Sparkles,
  LoaderCircle,
  AlertCircle,
  CheckCircle,
  Copy,
  RotateCcw,
  ChevronDown,
  ChevronUp,
  Info,
} from "lucide-react";


function MaterialEditor({
  title,
  value,
  original,
  onChange,
}) {
  const [copyStatus, setCopyStatus] = useState("");

  const edited = value !== original;

  async function copyMaterial() {
    try {
      await navigator.clipboard.writeText(value);
      setCopyStatus("Copied successfully.");
    } catch {
      setCopyStatus(
        "Unable to copy automatically. Select and copy the text manually."
      );
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 p-4">

      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">

        <h4 className="font-semibold text-slate-900">
          {title}
        </h4>

        <div className="flex flex-wrap gap-2">

          <button
            type="button"
            onClick={() => {
              onChange(original);
              setCopyStatus("");
            }}
            disabled={!edited}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-40"
          >
            <RotateCcw size={14} />
            Reset
          </button>

          <button
            type="button"
            onClick={copyMaterial}
            disabled={!value.trim()}
            className="inline-flex items-center gap-2 rounded-lg bg-violet-100 px-3 py-2 text-xs font-semibold text-violet-700 hover:bg-violet-200 disabled:opacity-40"
          >
            <Copy size={14} />
            Copy
          </button>

        </div>

      </div>

      <textarea
        aria-label={title}
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
          setCopyStatus("");
        }}
        spellCheck={true}
        className="min-h-96 w-full resize-y rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 text-slate-800 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
      />

      {edited && (
        <p className="mt-2 text-xs leading-5 text-amber-700">
          You have edited this material. Your changes have
          not been checked by the factual consistency validator.
        </p>
      )}

      {copyStatus && (
        <p
          role="status"
          className="mt-2 text-xs text-slate-600"
        >
          {copyStatus}
        </p>
      )}

    </div>
  );
}


function KeywordGroup({ title, keywords, supported }) {
  return (
    <div>

      <h5 className="mb-2 text-sm font-semibold text-slate-700">
        {title}
      </h5>

      {keywords.length > 0 ? (
        <div className="flex flex-wrap gap-2">

          {keywords.map((keyword) => (
            <span
              key={keyword}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                supported
                  ? "bg-emerald-50 text-emerald-700"
                  : "bg-amber-50 text-amber-700"
              }`}
            >
              {keyword}
            </span>
          ))}

        </div>
      ) : (
        <p className="text-xs text-slate-500">
          None identified.
        </p>
      )}

    </div>
  );
}


export default function ApplicationCustomization({
  candidateId,
  resumeId,
  jobId,
}) {
  const [expanded, setExpanded] = useState(false);
  const [tone, setTone] = useState("professional");
  const [useAI, setUseAI] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const [resumeText, setResumeText] = useState("");
  const [letterText, setLetterText] = useState("");

  const [activeTab, setActiveTab] = useState("resume");
  const [reviewed, setReviewed] = useState(false);

  const controllerRef = useRef(null);

  const canGenerate = Boolean(
    candidateId && resumeId && jobId
  );

  useEffect(() => {
    return () => {
      controllerRef.current?.abort();
    };
  }, []);

  const originalResume =
    result?.tailored_resume?.plain_text ?? "";

  const originalLetter =
    result?.cover_letter?.plain_text ?? "";

  const hasEdits = Boolean(
    result &&
    (
      resumeText !== originalResume ||
      letterText !== originalLetter
    )
  );

  const evidence = result?.evidence_report ?? {};
  const validation = result?.validation ?? {};

  const sections =
    result?.tailored_resume?.sections ?? [];

  const evidenceLookup = new Map(
    (evidence.evidence ?? []).map((item) => [
      item.evidence_id,
      item,
    ])
  );

  function updateResume(value) {
    setResumeText(value);
    setReviewed(false);
  }

  function updateLetter(value) {
    setLetterText(value);
    setReviewed(false);
  }

  async function generateApplication() {

    if (loading || controllerRef.current) return;

    if (!canGenerate) {
      setError(
        "A student profile, processed resume and selected internship are required."
      );
      return;
    }

    if (hasEdits) {
      const confirmed = window.confirm(
        "Generating new materials will replace your current edits. Continue?"
      );

      if (!confirmed) return;
    }

    const controller = new AbortController();

    controllerRef.current = controller;

    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        "/api/applications/generate",
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            candidate_id: candidateId,
            resume_id: resumeId,
            job_id: String(jobId),
            tone,
            use_ai: useAI,
          }),

          signal: controller.signal,
        }
      );

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : `Application generation failed (${response.status}).`
        );
      }

      if (
        typeof data?.tailored_resume?.plain_text !== "string" ||
        typeof data?.cover_letter?.plain_text !== "string" ||
        data?.validation?.passed !== true
      ) {
        throw new Error(
          "The application service returned invalid or unvalidated materials."
        );
      }

      if (!controller.signal.aborted) {
        setResult(data);
        setResumeText(data.tailored_resume.plain_text);
        setLetterText(data.cover_letter.plain_text);
        setActiveTab("resume");
        setReviewed(false);
      }

    } catch (err) {

      if (!controller.signal.aborted) {
        setError(
          err.message || "Unable to generate application materials."
        );
      }

    } finally {

      if (controllerRef.current === controller) {
        controllerRef.current = null;
      }

      if (!controller.signal.aborted) {
        setLoading(false);
      }

    }
  }

  return (
    <section className="mt-3 rounded-2xl border border-slate-200 bg-white shadow-sm">

      {/* Expandable header */}

      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded((previous) => !previous)}
        className="flex w-full items-center justify-between gap-3 p-5 text-left"
      >

        <div className="flex items-center gap-3">

          <div className="rounded-xl bg-violet-100 p-3 text-violet-600">
            <FileText size={22} />
          </div>

          <div>

            <h3 className="font-bold text-slate-900">
              Application Customization
            </h3>

            <p className="mt-1 text-xs text-slate-500">
              Tailor your resume and cover letter for this role.
            </p>

          </div>

        </div>

        {expanded ? (
          <ChevronUp size={20} className="shrink-0 text-slate-500" />
        ) : (
          <ChevronDown size={20} className="shrink-0 text-slate-500" />
        )}

      </button>

      {expanded && (
        <div className="space-y-5 border-t border-slate-100 p-5">

          {/* Generation controls */}

          <div className="rounded-xl bg-slate-50 p-4">

            <label className="block text-sm font-semibold text-slate-700">

              Cover letter tone

              <select
                value={tone}
                disabled={loading}
                onChange={(event) => setTone(event.target.value)}
                className="mt-2 block w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm sm:w-auto"
              >
                <option value="professional">
                  Professional
                </option>

                <option value="concise">
                  Concise
                </option>

                <option value="enthusiastic">
                  Enthusiastic
                </option>
              </select>

            </label>

            <label className="mt-4 flex items-start gap-3">

              <input
                type="checkbox"
                checked={useAI}
                disabled={loading}
                onChange={(event) => setUseAI(event.target.checked)}
                className="mt-1 h-4 w-4 accent-violet-600"
              />

              <span>

                <span className="block text-sm font-medium text-slate-700">
                  Enable AI-assisted customization
                </span>

                <span className="mt-1 block text-xs leading-5 text-slate-500">
                  Sends selected resume evidence and job information
                  to Gemini. Contact redaction is best-effort.
                  Validated deterministic generation is used if AI
                  customization is unavailable.
                </span>

              </span>

            </label>

            <button
              type="button"
              disabled={loading || !canGenerate}
              onClick={generateApplication}
              className="mt-5 inline-flex items-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50"
            >

              {loading ? (
                <LoaderCircle size={18} className="animate-spin" />
              ) : (
                <Sparkles size={18} />
              )}

              {loading
                ? "Generating materials..."
                : result
                  ? "Regenerate Application Materials"
                  : "Generate Application Materials"}

            </button>

            {!canGenerate && (
              <p className="mt-3 text-xs text-amber-700">
                Complete your student profile and resume analysis first.
              </p>
            )}

          </div>

          {/* Historical posting notice */}

          <div className="flex items-start gap-2 rounded-xl bg-blue-50 p-3 text-xs leading-5 text-blue-800">

            <Info size={16} className="mt-0.5 shrink-0" />

            <p>
              These materials are based on a historical internship
              posting. Verify that the opportunity is still active
              before applying.
            </p>

          </div>

          {loading && (
            <p role="status" className="text-sm text-violet-700">
              Preparing and validating your application materials.
              Please wait.
            </p>
          )}

          {error && (
            <div
              role="alert"
              className="flex items-start gap-3 rounded-xl bg-red-50 p-4 text-sm text-red-700"
            >
              <AlertCircle size={18} className="shrink-0" />
              {error}
            </div>
          )}

          {result && !loading && (
            <>

              {/* Generation summary */}

              <div className="rounded-xl border border-slate-200 p-4">

                <h4 className="font-bold text-slate-900">
                  {result.job_title}
                </h4>

                <p className="mt-1 text-sm text-slate-600">
                  {result.company}
                </p>

                <div className="mt-3 flex flex-wrap gap-2">

                  <span className="rounded-lg bg-violet-100 px-3 py-1.5 text-xs font-semibold text-violet-700">
                    {result.generation_mode === "hybrid"
                      ? "AI-assisted"
                      : "Deterministic"}
                  </span>

                  <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-700">
                    <CheckCircle size={14} />
                    Generated draft validated
                  </span>

                  <span className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-600">
                    {validation.checked_claims ?? 0} claim checks
                  </span>

                </div>

                <p className="mt-3 text-xs leading-5 text-slate-500">
                  Validation checks consistency with extracted resume
                  evidence, not independent verification of qualifications.
                </p>

              </div>

              {/* Keyword support */}

              <div className="space-y-4 rounded-xl border border-slate-200 p-4">

                <h4 className="font-semibold text-slate-900">
                  Internship keyword support
                </h4>

                <KeywordGroup
                  title="Supported keywords"
                  keywords={evidence.supported_keywords ?? []}
                  supported={true}
                />

                <KeywordGroup
                  title="Keywords without confirmed matching evidence"
                  keywords={evidence.unsupported_keywords ?? []}
                  supported={false}
                />

                <p className="text-xs leading-5 text-slate-500">
                  Keyword support is based on documented mentions.
                  It does not establish skill proficiency.
                </p>

              </div>

              {/* Material tabs */}

              <div className="flex flex-wrap gap-2">

                {[
                  { value: "resume", label: "Tailored Resume" },
                  { value: "letter", label: "Cover Letter" },
                  { value: "evidence", label: "Evidence & Suggestions" },
                ].map((tab) => (
                  <button
                    key={tab.value}
                    type="button"
                    aria-pressed={activeTab === tab.value}
                    onClick={() => setActiveTab(tab.value)}
                    className={`rounded-xl px-4 py-2.5 text-sm font-medium ${
                      activeTab === tab.value
                        ? "bg-violet-600 text-white"
                        : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}

              </div>

              {activeTab === "resume" && (
                <MaterialEditor
                  key="resume"
                  title="Tailored Resume"
                  value={resumeText}
                  original={originalResume}
                  onChange={updateResume}
                />
              )}

              {activeTab === "letter" && (
                <MaterialEditor
                  key="letter"
                  title="Cover Letter"
                  value={letterText}
                  original={originalLetter}
                  onChange={updateLetter}
                />
              )}

              {/* Original evidence and improvements */}

              {activeTab === "evidence" && (
                <div className="space-y-4">

                  <p className="text-xs leading-5 text-slate-500">
                    These suggestions describe the original generated
                    draft, not subsequent manual edits.
                  </p>

                  {sections.map((section) => (
                    <details
                      key={section.section}
                      className="rounded-xl border border-slate-200 p-4"
                    >

                      <summary className="cursor-pointer text-sm font-semibold text-slate-800">
                        {section.heading}
                        {" "}
                        ({section.bullets?.length ?? 0})
                      </summary>

                      <div className="mt-4 space-y-3">

                        {(section.bullets ?? []).map((bullet, index) => (
                          <div
                            key={index}
                            className="rounded-xl bg-slate-50 p-3"
                          >

                            <p className="text-xs font-semibold text-slate-500">
                              Original evidence
                            </p>

                            <p className="mt-1 text-sm text-slate-700">
                              {bullet.original_text}
                            </p>

                            <p className="mt-3 text-xs font-semibold text-violet-700">
                              Suggested wording
                            </p>

                            <p className="mt-1 text-sm text-slate-800">
                              {bullet.suggested_text}
                            </p>

                            <p className="mt-2 text-xs leading-5 text-slate-500">
                              {bullet.improvement_reason}
                            </p>

                          </div>
                        ))}

                      </div>

                    </details>
                  ))}

                  <details className="rounded-xl border border-slate-200 p-4">

                    <summary className="cursor-pointer text-sm font-semibold text-slate-800">
                      Cover letter evidence
                    </summary>

                    <div className="mt-4 space-y-3">

                      {(result.cover_letter.paragraphs ?? [])
                        .filter((paragraph) => paragraph.evidence_ids?.length)
                        .map((paragraph, index) => (
                          <div
                            key={index}
                            className="rounded-xl bg-slate-50 p-3"
                          >

                            <p className="text-sm text-slate-800">
                              {paragraph.text}
                            </p>

                            <p className="mt-3 text-xs font-semibold text-violet-700">
                              Supporting evidence
                            </p>

                            {(paragraph.evidence_ids ?? []).map((id) => (
                              <p
                                key={id}
                                className="mt-2 text-xs leading-5 text-slate-600"
                              >
                                {evidenceLookup.get(id)?.text ??
                                  "Evidence unavailable"}
                              </p>
                            ))}

                          </div>
                        ))}

                    </div>

                  </details>

                </div>
              )}

              {/* Validation limitations */}

              <details className="rounded-xl border border-amber-100 bg-amber-50/50 p-4">

                <summary className="cursor-pointer text-sm font-semibold text-amber-800">
                  Validation warnings and limitations
                </summary>

                <ul className="mt-3 list-disc space-y-2 pl-5 text-xs leading-5 text-slate-700">

                  {[...new Set([
                    ...(validation.warnings ?? []),
                    ...(result.limitations ?? []),
                  ])].map((message, index) => (
                    <li key={index}>{message}</li>
                  ))}

                </ul>

              </details>

              {/* Student review */}

              <div className="rounded-xl border border-slate-200 p-4">

                {hasEdits && (
                  <p className="mb-3 text-xs leading-5 text-amber-700">
                    Manual edits have not been automatically validated.
                    Review every changed statement carefully.
                  </p>
                )}

                <label className="flex items-start gap-3">

                  <input
                    type="checkbox"
                    checked={reviewed}
                    onChange={(event) => setReviewed(event.target.checked)}
                    className="mt-1 h-4 w-4 accent-violet-600"
                  />

                  <span className="text-sm leading-6 text-slate-700">
                    I have reviewed both application materials and
                    confirmed that the information accurately represents
                    my qualifications.
                  </span>

                </label>

                <div className="mt-3">
                  <TrackerSave candidateId={candidateId} jobId={jobId}
                    disabled={!reviewed || !resumeText.trim() || !letterText.trim()}
                    materials={{ resume_id: resumeId, tailored_resume: resumeText, cover_letter: letterText }} />
                </div>

                {reviewed && (
                  <p className="mt-3 text-xs font-medium text-emerald-700">
                    Student review acknowledged for the current drafts.
                  </p>
                )}

                <p className="mt-3 text-xs leading-5 text-slate-500">
                  Save reviewed materials to keep a copy in Application Tracker.
                  If you edit either draft, review and save both again before leaving.
                </p>

              </div>

            </>
          )}

        </div>
      )}

    </section>
  );
}
