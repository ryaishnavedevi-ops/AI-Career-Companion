import { useEffect, useRef, useState } from "react";
import { Sparkles, LoaderCircle, AlertCircle, CheckCircle, ChevronDown, ChevronUp, Info } from "lucide-react";

const categories = ["technical", "resume_based", "project_based", "role_specific", "hr_general"];
const label = (value) => String(value ?? "").replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
const selectStyle = "mt-2 block w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm";

function TextList({ title, items = [] }) {
  if (!items.length) return null;
  return <div className="mt-3">
    <h5 className="text-sm font-semibold text-slate-800">{title}</h5>
    <ul className="mt-1 list-disc space-y-1 pl-5 text-sm leading-6 text-slate-600">
      {items.map((item, index) => <li key={index}>{item}</li>)}
    </ul>
  </div>;
}

function Evidence({ ids = [], lookup }) {
  return <details className="mt-3 rounded-lg bg-slate-50 p-3">
    <summary className="cursor-pointer text-xs font-semibold text-slate-700">Supporting evidence ({ids.length})</summary>
    {!ids.length && <p className="mt-2 text-xs text-slate-500">No specific evidence linked. Treat this as general practice.</p>}
    {ids.map((id) => <div key={id} className="mt-3 break-words text-xs leading-5 text-slate-600">
      <strong>{label(lookup.get(id)?.source)}</strong>
      <p>{lookup.get(id)?.text ?? "Evidence unavailable"}</p>
    </div>)}
  </details>;
}

export default function InterviewPreparation({ candidateId, resumeId, jobId }) {
  const [expanded, setExpanded] = useState(false);
  const [difficulty, setDifficulty] = useState("intermediate");
  const [count, setCount] = useState(15);
  const [useAI, setUseAI] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [tab, setTab] = useState("questions");
  const [category, setCategory] = useState("all");
  const [priority, setPriority] = useState("all");
  const controllerRef = useRef(null);
  const canGenerate = Boolean(candidateId && resumeId && jobId);
  useEffect(() => () => controllerRef.current?.abort(), []);

  async function generate() {
    if (!canGenerate || controllerRef.current) return;
    const controller = new AbortController();
    controllerRef.current = controller;
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/api/interviews/generate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ candidate_id: candidateId, resume_id: resumeId, job_id: String(jobId), difficulty, question_count: count, use_ai: useAI }),
        signal: controller.signal,
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(typeof data?.detail === "string" ? data.detail : `Interview generation failed (${response.status}).`);
      if (!data?.summary || data.validation?.passed !== true || !Array.isArray(data.questions) || !Array.isArray(data.revision_topics) || !Array.isArray(data.evidence) || data.questions.length !== count || data.difficulty !== difficulty || data.candidate_id !== candidateId || data.resume_id !== resumeId || String(data.job_id) !== String(jobId)) {
        throw new Error("The interview service returned an invalid or unvalidated response.");
      }
      if (!controller.signal.aborted) {
        setResult(data); setTab("questions"); setCategory("all"); setPriority("all");
      }
    } catch (err) {
      if (!controller.signal.aborted) setError(err.message || "Unable to generate interview preparation.");
    } finally {
      if (controllerRef.current === controller) controllerRef.current = null;
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  const lookup = new Map((result?.evidence ?? []).map((item) => [item.evidence_id, item]));
  const questions = (result?.questions ?? []).filter((item) => category === "all" || item.category === category);
  const topics = (result?.revision_topics ?? []).filter((item) => priority === "all" || item.priority === priority);
  return <section className="mt-3 rounded-2xl border border-slate-200 bg-white shadow-sm">
    <button type="button" aria-expanded={expanded} onClick={() => setExpanded(!expanded)} className="flex w-full items-center justify-between gap-3 p-5 text-left">
      <div className="flex items-center gap-3"><div className="rounded-xl bg-violet-100 p-3 text-violet-600"><Sparkles size={22} /></div><div><h3 className="font-bold text-slate-900">Interview Preparation</h3><p className="mt-1 text-xs text-slate-500">Practice personalized questions and build a revision plan.</p></div></div>
      {expanded ? <ChevronUp size={20} className="shrink-0 text-slate-500" /> : <ChevronDown size={20} className="shrink-0 text-slate-500" />}
    </button>
    {expanded && <div className="space-y-5 border-t border-slate-100 p-4 sm:p-5">
      <div className="rounded-xl bg-slate-50 p-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-sm font-semibold text-slate-700">Difficulty<select className={selectStyle} disabled={loading} value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>{["beginner", "intermediate", "advanced"].map((value) => <option key={value} value={value}>{label(value)}</option>)}</select></label>
          <label className="text-sm font-semibold text-slate-700">Question count<select className={selectStyle} disabled={loading} value={count} onChange={(e) => setCount(Number(e.target.value))}>{[5,10,15,20,25,30].map((value) => <option key={value} value={value}>{value} questions</option>)}</select></label>
        </div>
        <label className="mt-4 flex items-start gap-3"><input type="checkbox" checked={useAI} disabled={loading} onChange={(e) => setUseAI(e.target.checked)} className="mt-1 h-4 w-4 accent-violet-600" /><span><span className="block text-sm font-medium text-slate-700">Enable optional AI enhancement</span><span className="mt-1 block text-xs leading-5 text-slate-500">Sends job information and selected preparation metadata to Gemini for ordering. Raw resume text is not sent by this feature. Deterministic preparation is used if AI is unavailable.</span></span></label>
        <button type="button" disabled={loading || !canGenerate} onClick={generate} className="mt-4 inline-flex items-center gap-2 rounded-xl bg-violet-600 px-4 py-3 text-sm font-semibold text-white hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50">{loading ? <LoaderCircle size={18} className="animate-spin" /> : <Sparkles size={18} />}{loading ? "Generating preparation..." : result ? "Regenerate Interview Preparation" : "Generate Interview Preparation"}</button>
        {!canGenerate && <p className="mt-2 text-xs text-amber-700">A student profile, processed resume and selected internship are required.</p>}
      </div>
      <div className="flex items-start gap-2 rounded-xl bg-blue-50 p-3 text-xs leading-5 text-blue-800"><Info size={16} className="shrink-0" /><p>Personalized practice questions, not verified employer interview questions. This posting is historical; verify current requirements.</p></div>
      {loading && <p role="status" className="text-sm text-violet-700">Preparing and validating your interview plan...</p>}
      {error && <div role="alert" className="flex items-start gap-2 rounded-xl bg-red-50 p-3 text-sm text-red-700"><AlertCircle size={18} className="shrink-0" /><span>{error}{result && " Previous preparation is retained below."}</span></div>}
      {result && !loading && <>
        <div className="rounded-xl border border-slate-200 p-4"><h4 className="break-words font-bold text-slate-900">{result.job_title}</h4><p className="text-sm text-slate-600">{result.company} · {label(result.difficulty)}</p><p className="mt-2 flex items-center gap-2 text-xs text-emerald-700"><CheckCircle size={16} /> Structural validation passed · {result.generation_mode === "hybrid" ? "AI-assisted ordering" : "Deterministic"}</p><p className="mt-2 text-xs text-slate-500">Validation does not establish proficiency or interview accuracy.</p></div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">{[["Questions",result.summary.total_questions],["Revision topics",result.summary.total_revision_topics],["High priority topics",result.summary.high_priority_topics]].map(([name,value]) => <div key={name} className="rounded-xl bg-slate-50 p-3"><p className="text-xs text-slate-500">{name}</p><p className="mt-1 text-xl font-bold text-violet-700">{value}</p></div>)}</div>
        <div className="rounded-xl border border-slate-200 p-3"><TextList title="Preparation focus" items={result.summary.preparation_focus} /></div>
        <div className="flex flex-wrap gap-2">{[["questions","Questions"],["revision","Revision Plan"],["evidence","Evidence"]].map(([value,name]) => <button key={value} type="button" aria-pressed={tab === value} onClick={() => setTab(value)} className={`rounded-xl px-3 py-2 text-sm font-medium ${tab === value ? "bg-violet-600 text-white" : "bg-slate-100 text-slate-600"}`}>{name}</button>)}</div>
        {tab === "questions" && <div className="space-y-3">
          <label className="block text-sm font-medium text-slate-700">Question category<select className={selectStyle} value={category} onChange={(e) => setCategory(e.target.value)}><option value="all">All categories</option>{categories.map((value) => <option key={value} value={value}>{label(value)}</option>)}</select></label>
          <p className="text-xs text-slate-500">Showing {questions.length} of {result.questions.length} questions</p>
          {questions.map((item) => <article key={item.question_id} className="rounded-xl border border-slate-200 p-4 break-words"><p className="text-xs font-medium text-violet-700">{label(item.category)} · {label(item.priority)} priority</p><h4 className="mt-2 font-semibold text-slate-900">{result.questions.indexOf(item)+1}. {item.question}</h4><details className="mt-3"><summary className="cursor-pointer text-sm font-semibold text-violet-700">View answer guidance</summary><p className="mt-3 text-sm text-slate-600">{item.purpose}</p><p className="mt-2 text-sm text-slate-700">{item.guidance.answer_approach}</p><TextList title="Key points" items={item.guidance.key_points} /><TextList title="Preparation steps" items={item.guidance.preparation_steps} /><TextList title="Common mistakes" items={item.guidance.common_mistakes} /><TextList title="Related topics" items={item.related_topics} /><Evidence ids={item.evidence_ids} lookup={lookup} /></details></article>)}
          {!questions.length && <p className="text-sm text-slate-500">No questions match this category.</p>}
        </div>}
        {tab === "revision" && <div className="space-y-3"><label className="block text-sm font-medium text-slate-700">Revision priority<select className={selectStyle} value={priority} onChange={(e) => setPriority(e.target.value)}>{["all","high","medium","low"].map((value) => <option key={value} value={value}>{value === "all" ? "All priorities" : label(value)}</option>)}</select></label><p className="text-xs text-slate-500">Showing {topics.length} of {result.revision_topics.length} topics</p>{topics.map((item) => <details key={item.topic_id} className="rounded-xl border border-slate-200 p-4 break-words"><summary className="cursor-pointer font-semibold text-slate-900">{item.topic}<span className="mt-1 block text-xs font-medium text-violet-700">{label(item.category)} · {label(item.priority)} priority</span></summary><p className="mt-3 text-sm text-slate-600">{item.reason}</p><TextList title="Concepts to review" items={item.concepts_to_review} /><TextList title="Practice tasks" items={item.practice_tasks} /><p className="mt-3 text-sm text-slate-700"><strong>Expected outcome:</strong> {item.expected_outcome}</p><TextList title="Related practice questions" items={result.questions.filter((q) => item.related_question_ids.includes(q.question_id)).map((q) => q.question)} /><Evidence ids={item.evidence_ids} lookup={lookup} /></details>)}{!topics.length && <p className="text-sm text-slate-500">No revision topics match this priority.</p>}</div>}
        {tab === "evidence" && <div className="space-y-2"><p className="text-xs text-slate-500">Recorded source evidence, not independently verified claims.</p>{result.evidence.map((item) => <div key={item.evidence_id} className="rounded-xl bg-slate-50 p-3 break-words"><p className="text-xs font-semibold text-violet-700">{label(item.source)}</p><p className="mt-1 text-sm text-slate-700">{item.text}</p>{item.reference && <p className="mt-1 text-xs text-slate-500">{item.reference}</p>}</div>)}</div>}
        <details className="rounded-xl border border-amber-100 bg-amber-50/50 p-4"><summary className="cursor-pointer text-sm font-semibold text-amber-800">Validation warnings and limitations</summary><TextList items={[...new Set([...(result.validation.warnings ?? []), ...(result.limitations ?? [])])]} /></details>
      </>}
    </div>}
  </section>;
}
