import { useEffect, useRef, useState } from "react";
import {
  Target,
  LoaderCircle,
  AlertCircle,
  CheckCircle,
  ChevronDown,
  Info,
} from "lucide-react";


const PRIORITY_STYLES = {
  critical: "border-red-200 bg-red-50 text-red-800",
  high: "border-orange-200 bg-orange-50 text-orange-800",
  medium: "border-amber-200 bg-amber-50 text-amber-800",
  low: "border-slate-200 bg-slate-50 text-slate-700",
};


function formatLabel(value) {
  return String(value ?? "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}


function formatRatio(value) {
  return typeof value === "number"
    ? `${(value * 100).toFixed(1)}%`
    : "Not specified";
}


function TextList({ title, items = [] }) {
  if (!items.length) return null;

  return (
    <div className="mt-3">
      <h6 className="text-xs font-semibold text-slate-700">
        {title}
      </h6>

      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-6 text-slate-600">
        {items.map((item, index) => (
          <li key={index}>{item}</li>
        ))}
      </ul>
    </div>
  );
}


function ImprovementRecommendation({ recommendation }) {
  return (
    <div className="rounded-xl border border-violet-100 bg-violet-50/50 p-4">

      <p className="text-xs font-semibold text-violet-700">
        {formatLabel(recommendation.recommendation_type)}
      </p>

      <h5 className="mt-1 font-semibold text-slate-900">
        {recommendation.title}
      </h5>

      <p className="mt-2 text-sm leading-6 text-slate-600">
        {recommendation.description}
      </p>

      <TextList
        title="Action steps"
        items={recommendation.action_steps}
      />

      <div className="mt-4 rounded-lg bg-white p-3">
        <p className="text-xs font-semibold text-emerald-700">
          Expected outcome
        </p>

        <p className="mt-1 text-sm leading-6 text-slate-700">
          {recommendation.expected_outcome}
        </p>
      </div>

      <TextList
        title="Completion evidence"
        items={recommendation.completion_evidence}
      />

    </div>
  );
}


function GapCard({ gap }) {
  return (
    <details className="rounded-xl border border-slate-200 bg-white">

      <summary className="flex cursor-pointer list-none items-start justify-between gap-3 p-4">

        <div className="min-w-0">

          <h4 className="break-words font-semibold text-slate-900">
            {gap.requirement}
          </h4>

          <div className="mt-2 flex flex-wrap gap-2">

            <span
              className={`rounded-lg border px-2 py-1 text-xs font-medium ${
                PRIORITY_STYLES[gap.priority] ??
                PRIORITY_STYLES.medium
              }`}
            >
              {formatLabel(gap.priority)} priority
            </span>

            <span className="rounded-lg bg-slate-100 px-2 py-1 text-xs text-slate-600">
              {formatLabel(gap.evidence_status)}
            </span>

          </div>

          <p className="mt-2 text-xs text-slate-500">
            {formatLabel(gap.component)}
            {" · "}
            {gap.recommendations?.length ?? 0} recommendations
          </p>

        </div>

        <ChevronDown
          size={18}
          className="mt-1 shrink-0 text-slate-500"
        />

      </summary>

      <div className="space-y-4 border-t border-slate-100 p-4">

        <div className="flex flex-wrap gap-2 text-xs text-slate-600">

          <span className="rounded-lg bg-slate-100 px-2 py-1">
            {formatLabel(gap.category)}
          </span>

          <span className="rounded-lg bg-slate-100 px-2 py-1">
            {formatLabel(gap.requirement_level)}
          </span>

          {gap.skill_type !== "not_applicable" && (
            <span className="rounded-lg bg-slate-100 px-2 py-1">
              {formatLabel(gap.skill_type)}
            </span>
          )}

        </div>

        <div>
          <h5 className="text-sm font-semibold text-slate-800">
            Why this gap was identified
          </h5>

          <p className="mt-2 text-sm leading-6 text-slate-600">
            {gap.explanation}
          </p>
        </div>

        <div>
          <h5 className="text-sm font-semibold text-slate-800">
            Importance for this role
          </h5>

          <p className="mt-2 text-sm leading-6 text-slate-600">
            {gap.role_importance}
          </p>
        </div>

        {gap.alternative_options?.length > 0 && (
          <div className="rounded-xl bg-blue-50 p-3">

            <p className="text-xs font-semibold text-blue-800">
              Accepted alternative pathways
            </p>

            <p className="mt-2 text-sm leading-6 text-blue-700">
              {gap.alternative_options.join(" OR ")}
            </p>

            <TextList
              title="Recorded matching options"
              items={gap.matched_options}
            />

          </div>
        )}

        <TextList
          title="Internship requirement evidence"
          items={gap.job_evidence}
        />

        {gap.student_evidence?.length > 0 && (
          <details className="rounded-lg bg-slate-50 p-3">

            <summary className="cursor-pointer text-sm font-medium text-slate-700">
              View recorded student evidence
            </summary>

            <pre className="mt-3 whitespace-pre-wrap break-all text-xs leading-5 text-slate-600">
              {JSON.stringify(gap.student_evidence, null, 2)}
            </pre>

          </details>
        )}

        <TextList
          title="Unresolved constraints"
          items={(gap.unresolved_constraints ?? []).map(formatLabel)}
        />

        <div>

          <h5 className="mb-3 font-semibold text-slate-900">
            Personalized improvement plan
          </h5>

          <div className="space-y-3">

            {(gap.recommendations ?? []).map(
              (recommendation, index) => (
                <ImprovementRecommendation
                  key={index}
                  recommendation={recommendation}
                />
              )
            )}

          </div>

        </div>

      </div>

    </details>
  );
}


function SkillGapReport({ report }) {
  const summary = report.summary;
  const gaps = report.gaps ?? [];

  const recommendationCount = gaps.reduce(
    (total, gap) =>
      total + (gap.recommendations?.length ?? 0),
    0
  );

  const [priorityFilter, setPriorityFilter] = useState("all");

  const visibleGaps = gaps.filter(
    (gap) =>
      priorityFilter === "all" ||
      gap.priority === priorityFilter
  );

  const statistics = [
    {
      label: "Identified gaps",
      value: summary.total_gaps,
    },
    {
      label: "Improvement recommendations",
      value: recommendationCount,
    },
    {
      label: "Required skill alignment",
      value: formatRatio(summary.required_skill_match_ratio),
    },
    {
      label: "Preferred skill alignment",
      value: formatRatio(summary.preferred_skill_match_ratio),
    },
  ];

  return (
    <div className="mt-5 space-y-5">

      <div>

        <h3 className="text-lg font-bold text-slate-900">
          Personalized Skill Gap Report
        </h3>

        <p className="mt-1 break-words text-sm text-slate-500">
          {report.job_title} · {report.company}
        </p>

      </div>

      <div className="grid grid-cols-2 gap-3">

        {statistics.map((stat) => (
          <div
            key={stat.label}
            className="min-w-0 rounded-xl border border-slate-200 bg-white p-3 sm:p-4"
          >

            <p className="text-xs leading-5 text-slate-500">
              {stat.label}
            </p>

            <p className="mt-2 break-words text-xl font-bold text-violet-700">
              {stat.value}
            </p>

          </div>
        ))}

      </div>

      <p className="text-xs leading-5 text-slate-500">
        Skill alignment measures recorded requirement matches,
        not verified proficiency or probability of selection.
      </p>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">

        {["critical", "high", "medium", "low"].map(
          (priority) => (
            <div
              key={priority}
              className={`rounded-xl border p-3 ${
                PRIORITY_STYLES[priority]
              }`}
            >

              <p className="text-xs font-medium">
                {formatLabel(priority)}
              </p>

              <p className="mt-1 text-xl font-bold">
                {summary[`${priority}_priority_count`] ?? 0}
              </p>

            </div>
          )
        )}

      </div>

      {summary.mandatory_eligibility_mismatch ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4">

          <p className="flex items-center gap-2 text-sm font-bold text-red-800">
            <AlertCircle size={18} />
            Mandatory eligibility mismatch
          </p>

          <p className="mt-2 text-sm leading-6 text-red-700">
            The available evidence indicates a mismatch with
            a mandatory requirement. Review the relevant
            qualification before applying.
          </p>

        </div>
      ) : summary.eligibility_review_required && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">

          <p className="text-sm font-bold text-amber-800">
            Eligibility verification required
          </p>

          <p className="mt-2 text-sm leading-6 text-amber-700">
            Some eligibility conditions require clarification.
            This does not establish that you are ineligible.
          </p>

        </div>
      )}

      {report.strengths?.length > 0 && (
        <div className="rounded-xl bg-emerald-50 p-4">

          <h4 className="flex items-center gap-2 font-semibold text-emerald-800">
            <CheckCircle size={18} />
            Recorded strengths
          </h4>

          <TextList items={report.strengths} />

        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">

        <h4 className="font-bold text-slate-900">
          Detailed gaps and improvement plans
        </h4>

        <select
          aria-label="Filter gaps by priority"
          value={priorityFilter}
          onChange={(event) =>
            setPriorityFilter(event.target.value)
          }
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700"
        >

          <option value="all">All priorities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>

        </select>

      </div>

      <div className="space-y-3">

        {visibleGaps.map((gap) => (
          <GapCard key={gap.gap_id} gap={gap} />
        ))}

        {visibleGaps.length === 0 && (
          <p className="rounded-xl bg-slate-50 p-4 text-sm leading-6 text-slate-600">
            {gaps.length === 0
              ? "No gaps were identified from the available evidence. This does not guarantee complete suitability."
              : "No gaps match the selected priority."}
          </p>
        )}

      </div>

      {report.requirement_adjustments?.length > 0 && (
        <details className="rounded-xl border border-slate-200 p-4">

          <summary className="cursor-pointer font-semibold text-slate-800">
            Requirement interpretation adjustments
          </summary>

          <div className="mt-3 space-y-3">

            {report.requirement_adjustments.map(
              (adjustment, index) => (
                <div
                  key={index}
                  className="rounded-lg bg-slate-50 p-3"
                >

                  <p className="text-xs font-semibold text-violet-700">
                    {formatLabel(adjustment.type)}
                  </p>

                  <p className="mt-2 text-sm leading-6 text-slate-600">
                    {adjustment.reason ?? adjustment.message}
                  </p>

                </div>
              )
            )}

          </div>

        </details>
      )}

      <details className="rounded-xl border border-slate-200 p-4">

        <summary className="cursor-pointer font-semibold text-slate-800">
          Analysis coverage
        </summary>

        <div className="mt-3 space-y-2">

          {Object.entries(report.component_statuses ?? {}).map(
            ([component, status]) => (
              <div
                key={component}
                className="flex flex-wrap justify-between gap-2 text-sm"
              >

                <span className="text-slate-700">
                  {formatLabel(component)}
                </span>

                <span className="text-slate-500">
                  {formatLabel(status)}
                </span>

              </div>
            )
          )}

        </div>

      </details>

      <div className="rounded-xl bg-slate-100 p-4">

        <h4 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <Info size={17} />
          Analysis limitations
        </h4>

        <TextList items={report.analysis_limitations} />

      </div>

    </div>
  );
}


export default function SkillGapAnalysis({
  candidateId,
  resumeId,
  jobId,
}) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState(null);
  const [expanded, setExpanded] = useState(false);

  const controllerRef = useRef(null);

  const canAnalyze = Boolean(
    candidateId && resumeId && jobId
  );

  useEffect(() => {
    return () => {
      controllerRef.current?.abort();
    };
  }, []);

  async function analyzeSkillGaps() {
    if (controllerRef.current || !canAnalyze) return;

    const controller = new AbortController();

    controllerRef.current = controller;

    setLoading(true);
    setError("");
    setReport(null);
    setExpanded(true);

    try {
      const response = await fetch(
        "/api/skill-gap/analyze",
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            candidate_id: candidateId,
            resume_id: resumeId,
            job_id: String(jobId),
          }),

          signal: controller.signal,
        }
      );

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : `Skill gap analysis failed (${response.status}).`
        );
      }

      if (
        !data?.summary ||
        !Array.isArray(data?.gaps) ||
        String(data.job_id) !== String(jobId) ||
        data.candidate_id !== candidateId ||
        data.resume_id !== resumeId
      ) {
        throw new Error(
          "The analysis service returned an invalid response."
        );
      }

      if (!controller.signal.aborted) {
        setReport(data);
      }

    } catch (err) {
      if (!controller.signal.aborted) {
        setError(
          err.message || "Unable to analyze skill gaps."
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
    <section className="mt-5 rounded-2xl border border-violet-100 bg-violet-50/30 p-4 sm:p-5">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <div>

          <h3 className="flex items-center gap-2 font-bold text-slate-900">
            <Target size={20} className="text-violet-600" />
            Skill Gap Analysis
          </h3>

          <p className="mt-1 text-xs leading-5 text-slate-500">
            Discover missing evidence and personalized
            improvement actions for this internship.
          </p>

        </div>

        <button
          type="button"
          disabled={loading || !canAnalyze}
          onClick={() => {
            if (report) {
              setExpanded((previous) => !previous);
            } else {
              analyzeSkillGaps();
            }
          }}
          className="inline-flex items-center gap-2 rounded-xl bg-violet-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50"
        >

          {loading ? (
            <LoaderCircle size={17} className="animate-spin" />
          ) : (
            <Target size={17} />
          )}

          {loading
            ? "Analyzing..."
            : report
              ? expanded
                ? "Hide Analysis"
                : "View Analysis"
              : "Analyze Skill Gaps"}

        </button>

      </div>

      {!canAnalyze && (
        <p className="mt-3 text-sm text-amber-700">
          A student profile and processed resume are required.
        </p>
      )}

      {loading && (
        <div
          role="status"
          className="mt-4 rounded-xl bg-white p-5 text-center"
        >

          <LoaderCircle
            size={28}
            className="mx-auto animate-spin text-violet-600"
          />

          <p className="mt-3 text-sm text-slate-600">
            Comparing your resume evidence with internship
            requirements...
          </p>

        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mt-4 rounded-xl border border-red-100 bg-red-50 p-4 text-sm text-red-700"
        >
          {error}
        </div>
      )}

      {report && expanded && (
        <>
          <SkillGapReport report={report} />

          <button
            type="button"
            onClick={analyzeSkillGaps}
            disabled={loading}
            className="mt-4 rounded-lg border border-violet-200 bg-white px-4 py-2 text-sm font-medium text-violet-700 hover:bg-violet-50"
          >
            Reanalyze Skill Gaps
          </button>
        </>
      )}

    </section>
  );
}