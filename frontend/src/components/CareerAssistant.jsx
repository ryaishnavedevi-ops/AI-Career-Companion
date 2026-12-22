import TrackerSave from "./TrackerSave";
import { useEffect, useRef, useState } from "react";
import { Sparkles, Send, LoaderCircle, RotateCcw } from "lucide-react";

const starters = ["Recommend internships for me", "What career advice can you give me?"];
const button = "rounded-xl bg-violet-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50";
async function readResponse(response) {
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(typeof data?.detail === "string" ? data.detail : `Request failed (${response.status}).`);
  return data;
}
function StructuredResult({ result }) {
  const [reviewed, setReviewed] = useState(false);
  if (result.status !== "success") return null;
  const d = result.data || {};
  if (result.tool === "application" && d.validation?.passed === true) {
    return <details className="rounded-xl border border-slate-200 p-3 text-sm"><summary className="cursor-pointer font-semibold">Application drafts — review before sending</summary>{[["Cover letter", d.cover_letter], ["Tailored resume", d.tailored_resume]].map(([label, draft]) => draft?.plain_text && <section key={label} className="mt-3"><h4 className="font-semibold">{label}</h4><p className="mt-1 whitespace-pre-wrap break-words">{draft.plain_text}</p></section>)}<label className="mt-3 flex items-center gap-2 text-xs text-slate-600"><input type="checkbox" checked={reviewed} onChange={e => setReviewed(e.target.checked)}/> I reviewed both drafts for accuracy.</label><div className="mt-2"><TrackerSave candidateId={d.candidate_id} jobId={d.job_id} disabled={!reviewed} materials={{resume_id:d.resume_id, tailored_resume:d.tailored_resume?.plain_text, cover_letter:d.cover_letter?.plain_text}} /></div></details>;
  }
  if (result.tool === "interview" && d.validation?.passed === true) {
    return <details className="rounded-xl border border-slate-200 p-3 text-sm"><summary className="cursor-pointer font-semibold">Full interview practice ({d.questions?.length || 0} questions)</summary>{d.questions?.map((q, i) => <section key={q.question_id} className="mt-3 border-t pt-2"><h4 className="font-semibold">{i + 1}. {q.question}</h4><p>{q.guidance?.answer_approach}</p><ul className="list-disc pl-5">{q.guidance?.key_points?.map((point, j) => <li key={j}>{point}</li>)}</ul></section>)}<h4 className="mt-3 font-semibold">Revision topics</h4><ul className="list-disc pl-5">{d.revision_topics?.map((t, i) => <li key={i}>{t.topic} — {t.priority}</li>)}</ul></details>;
  }
  if (result.tool === "skill_gap") {
    return <details className="rounded-xl border border-slate-200 p-3 text-sm"><summary className="cursor-pointer font-semibold">All evidence gaps ({d.gaps?.length || 0})</summary>{d.gaps?.map((g, i) => <section key={g.gap_id || i} className="mt-3 border-t pt-2"><h4 className="font-semibold">{g.requirement}</h4><p className="text-slate-600">{g.priority} · {g.evidence_status?.replaceAll("_", " ")}</p><p>{g.explanation}</p></section>)}</details>;
  }
  return null;
}
function AssistantMessage({ data, onAsk, busy }) {
  const showRecommendations = data.tool_results?.some(r => r.tool === "recommendations" && r.status === "success");
  return <div className="min-w-0 space-y-3 rounded-2xl border border-slate-200 bg-white p-4">
    <p className="whitespace-pre-wrap break-words text-sm leading-7">{data.answer}</p>
    {showRecommendations && data.recommended_internships?.length > 0 && <div className="grid gap-2 sm:grid-cols-2">
      {data.recommended_internships.map((job, index) => <article key={job.job_id} className="rounded-xl border border-violet-100 bg-violet-50 p-3">
        <p className="text-xs text-violet-700">#{index + 1}{data.active_job_id === job.job_id ? " · Active" : ""}</p>
        <p className="font-semibold break-words">{job.job_title}</p><p className="text-sm text-slate-600">{job.company}</p>
        <button type="button" disabled={busy} onClick={() => onAsk(`Explain my match for job ID ${job.job_id}`)} className="mt-2 text-sm font-semibold text-violet-700 disabled:opacity-50">Explain match</button>
        <div className="mt-2"><TrackerSave candidateId={data.candidate_id} jobId={job.job_id} /></div>
      </article>)}
    </div>}
    {data.tool_results?.map((r, i) => <StructuredResult key={i} result={r}/>)}
    {data.evidence?.length > 0 && <details className="rounded-xl bg-slate-50 p-3 text-sm"><summary className="cursor-pointer font-semibold">Supporting evidence ({data.evidence.length})</summary>{data.evidence.map(e => <p key={e.evidence_id} className="mt-2 whitespace-pre-wrap break-words">[{e.evidence_id}] {e.source.replaceAll("_", " ")}: {e.text}</p>)}</details>}
    {data.tool_results?.length > 0 && <details className="rounded-xl bg-slate-50 p-3 text-sm"><summary className="cursor-pointer font-semibold">Agent results</summary>{data.tool_results.map((r,i) => <div key={i} className="mt-2"><p>{r.tool} · {r.status}</p><pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs">{r.status === "error" ? r.error : JSON.stringify(r.data,null,2)}</pre></div>)}</details>}
    {data.limitations?.map((line,i) => <p key={i} className="text-xs text-amber-800">{line}</p>)}
    <p className="text-xs text-slate-500">Response mode: {data.generation_mode}</p>
    {showRecommendations && data.recommended_internships?.length >= 2 && <button disabled={busy} onClick={() => onAsk("Compare the first two internships")} className="text-sm font-semibold text-violet-700 disabled:opacity-50">Compare the first two internships</button>}
  </div>;
}
export default function CareerAssistant() {
  const [identity] = useState(() => ({candidate_id: localStorage.getItem("candidate_id"), resume_id: localStorage.getItem("resume_id")}));
  const [messages,setMessages] = useState([]);
  const [draft,setDraft] = useState("");
  const [session,setSession] = useState(null);
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  const [useAI,setUseAI] = useState(false);
  const pending = useRef(null);
  const end = useRef(null);
  useEffect(() => () => { pending.current?.abort(); pending.current = null; }, []);
  useEffect(() => { end.current?.scrollIntoView({block:"nearest"}); }, [messages,busy]);
  const ready = Boolean(identity.candidate_id && identity.resume_id);
  function identityValid() { return Object.entries(identity).every(([k,v]) => localStorage.getItem(k) === v); }
  async function send(value) {
    const message = value.trim();
    if (!ready || !message || message.length > 4000 || pending.current) return;
    if (!identityValid()) { setError("Profile changed. Reopen the assistant before continuing."); return; }
    const controller = new AbortController(); pending.current = controller;
    setBusy(true); setError("");
    try {
      const response = await fetch("/api/conversations/chat", {method:"POST",headers:{"Content-Type":"application/json"},signal:controller.signal,body:JSON.stringify({...identity,conversation_id:session,message,use_ai:useAI})});
      const data = await readResponse(response);
      if (pending.current !== controller) return;
      if (!identityValid()) throw new Error("Profile changed. Reopen the assistant.");
      if (!data?.conversation_id || typeof data.answer !== "string" || data.candidate_id !== identity.candidate_id || data.resume_id !== identity.resume_id) throw new Error("Unexpected conversation response.");
      setSession(data.conversation_id); setMessages(old => [...old,{role:"user",text:message},{role:"assistant",data}]); setDraft("");
    } catch (err) { if (pending.current === controller) { setError(`${err.message} If the session expired, start a new conversation.`); setDraft(message); } }
    finally { if (pending.current === controller) { pending.current = null; setBusy(false); } }
  }
  async function reset() {
    if (pending.current) return;
    if (!identityValid()) { setError("Profile changed. Reopen the assistant."); return; }
    const controller = new AbortController(); pending.current = controller; setBusy(true); setError("");
    try {
      if (session) { const response = await fetch(`/api/conversations/${encodeURIComponent(session)}?${new URLSearchParams(identity)}`,{method:"DELETE",signal:controller.signal}); if (response.status !== 404) await readResponse(response); }
      if (pending.current === controller) { setSession(null); setMessages([]); setDraft(""); }
    } catch(err) { if (pending.current === controller) setError(err.message); }
    finally { if (pending.current === controller) { pending.current = null; setBusy(false); } }
  }
  return <section className="space-y-4 rounded-3xl border border-slate-200 bg-white p-4 shadow-sm md:p-6">
    <header className="flex flex-wrap items-center gap-3"><Sparkles className="text-violet-600"/><div className="flex-1"><h2 className="text-xl font-bold">AI Career Assistant</h2><p className="text-sm text-slate-500">Explore internships, skills, applications and interviews.</p></div><button disabled={busy} onClick={reset} className="flex items-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-sm disabled:opacity-50"><RotateCcw size={16}/> New conversation</button></header>
    {!ready && <p role="alert" className="rounded-xl bg-amber-50 p-3 text-sm">Create your profile, upload and process a resume before chatting.</p>}
    <p className="text-xs text-slate-500">Uses your saved profile and resume. Chat history is cleared when you leave this page.</p>
    <div role="log" aria-live="polite" className="max-h-[60vh] min-h-64 space-y-4 overflow-y-auto rounded-2xl bg-slate-50 p-3 md:p-5">
      {!messages.length && <div className="space-y-3"><p className="font-semibold">How can I help with your career today?</p><div className="flex flex-wrap gap-2">{starters.map(s => <button key={s} disabled={!ready || busy} onClick={() => send(s)} className="rounded-xl border border-violet-200 bg-white p-3 text-sm text-violet-700 disabled:opacity-50">{s}</button>)}</div></div>}
      {messages.map((m,i) => m.role === "user" ? <div key={i} className="ml-auto max-w-[85%] whitespace-pre-wrap break-words rounded-2xl bg-violet-600 p-3 text-sm text-white">{m.text}</div> : <AssistantMessage key={i} data={m.data} onAsk={send} busy={busy}/>)}
      {busy && <p role="status" className="flex items-center gap-2 text-sm text-slate-600"><LoaderCircle className="animate-spin" size={16}/> Working…</p>}<div ref={end}/>
    </div>
    {error && <p role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-800">{error}</p>}
    <form onSubmit={e => {e.preventDefault(); send(draft);}} className="space-y-2"><label className="flex items-center gap-2 text-xs text-slate-600"><input type="checkbox" checked={useAI} disabled={busy} onChange={e => setUseAI(e.target.checked)}/> Optional AI-assisted comparison</label><label htmlFor="career-message" className="sr-only">Your message</label><textarea id="career-message" rows={3} maxLength={4000} value={draft} disabled={!ready || busy} onChange={e => setDraft(e.target.value)} placeholder="Ask about your career…" className="w-full rounded-xl border border-slate-300 p-3 text-sm"/><div className="flex items-center justify-between"><span className="text-xs text-slate-500">{draft.length}/4000</span><button type="submit" disabled={!ready || busy || !draft.trim()} className={button}><span className="flex items-center gap-2">Send <Send size={16}/></span></button></div></form>
  </section>;
}
