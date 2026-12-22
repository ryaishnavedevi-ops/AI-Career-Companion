import { useEffect, useState } from "react";
import { Bell, BriefcaseBusiness, CalendarDays, Plus, Search, Trash2, X } from "lucide-react";

const statuses = {
  saved: "Saved", planning: "Planning to apply", applied: "Applied",
  under_review: "Application under review", shortlisted: "Shortlisted",
  interview_scheduled: "Interview scheduled", interview_completed: "Interview completed",
  offer_received: "Offer received", rejected: "Rejected", withdrawn: "Withdrawn",
};
const interviewStatuses = { none: "Not scheduled", scheduled: "Scheduled", completed: "Completed", cancelled: "Cancelled" };
const closed = ["offer_received", "rejected", "withdrawn"];
const field = "w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-violet-500 focus:outline-none";
const primary = "inline-flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-violet-700 disabled:opacity-50";
const secondary = "inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50";
const emptyFilters = { search: "", status: "", activity: "all", deadline_from: "", deadline_to: "", applied_from: "", applied_to: "" };
const dates = ["application_date", "deadline", "interview_date", "follow_up_date"];
const dateLabel = { application_date: "Application date", deadline: "Deadline", interview_date: "Interview date", follow_up_date: "Follow-up date" };
const reminderLabel = { deadline: "Application deadline", interview: "Interview", follow_up: "Follow-up", pending_application: "Pending application" };

function localToday() {
  const date = new Date();
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

async function readJson(url, options) {
  const res = await fetch(url, options);
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(typeof data?.detail === "string" ? data.detail : `Request failed (${res.status}). Check the form and try again.`);
  return data;
}

function jsonRequest(method, data) {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) };
}

function Label({ children, title }) {
  return <label className="block space-y-1"><span className="text-xs font-semibold text-slate-600">{title}</span>{children}</label>;
}

function Options({ values }) {
  return Object.entries(values).map(([value, label]) => <option value={value} key={value}>{label}</option>);
}

function TrackerEditor({ row, onSave, onClose, busy }) {
  const [form, setForm] = useState(() => row ? {
    company: row.company, job_title: row.job_title, description: row.description,
    status: row.status, notes: row.notes, interview_status: row.interview_status,
    interview_outcome: row.interview_outcome, ...Object.fromEntries(dates.map(key => [key, row[key] || ""])),
  } : { company: "", job_title: "", description: "", deadline: "", notes: "" });
  function change(key, value) {
    setForm(old => {
      const next = { ...old, [key]: value };
      if (key === "status") {
        if (value === "interview_scheduled") next.interview_status = "scheduled";
        if (value === "interview_completed") next.interview_status = "completed";
        if (closed.includes(value) && next.interview_status === "scheduled") next.interview_status = "cancelled";
      }
      return next;
    });
  }
  function submit(e) {
    e.preventDefault();
    const payload = { ...form };
    for (const key of dates) if (key in payload && !payload[key]) payload[key] = null;
    if (row?.job_id) for (const key of ["company", "job_title", "description"]) delete payload[key];
    if (row) {
      for (const key of Object.keys(payload)) if (payload[key] === row[key]) delete payload[key];
      if (!Object.keys(payload).length) { onClose(); return; }
    }
    onSave(payload);
  }
  return <form onSubmit={submit} className="space-y-4 rounded-2xl border border-violet-200 bg-white p-5 shadow-sm">
    <div className="flex items-center justify-between gap-3"><h3 className="font-bold">{row ? "Edit application" : "Add an internship manually"}</h3><button type="button" aria-label="Close editor" onClick={onClose} disabled={busy}><X size={20}/></button></div>
    {row?.job_id ? <p className="text-sm text-slate-600">{row.job_title} · {row.company}</p> : <div className="grid gap-3 sm:grid-cols-2">
      <Label title="Company"><input className={field} required maxLength={255} value={form.company} onChange={e => change("company", e.target.value)}/></Label>
      <Label title="Internship / job title"><input className={field} required maxLength={255} value={form.job_title} onChange={e => change("job_title", e.target.value)}/></Label>
      <div className="sm:col-span-2"><Label title="Job description"><textarea className={field} rows={3} maxLength={30000} value={form.description} onChange={e => change("description", e.target.value)}/></Label></div>
    </div>}
    <div className="grid gap-3 sm:grid-cols-2">
      {row && <Label title="Application status"><select className={field} value={form.status} onChange={e => change("status", e.target.value)}><Options values={statuses}/></select></Label>}
      {(row ? dates : ["deadline"]).map(key => <Label key={key} title={dateLabel[key]}><input type="date" className={field} value={form[key]} onChange={e => change(key, e.target.value)} max={key === "application_date" ? localToday() : undefined}/></Label>)}
      {row && <Label title="Interview status"><select className={field} value={form.interview_status} onChange={e => change("interview_status", e.target.value)}><Options values={interviewStatuses}/></select></Label>}
    </div>
    {row && <Label title="Interview outcome"><textarea className={field} rows={2} maxLength={10000} value={form.interview_outcome} onChange={e => change("interview_outcome", e.target.value)}/></Label>}
    <Label title="Notes and follow-up information"><textarea className={field} rows={3} maxLength={10000} value={form.notes} onChange={e => change("notes", e.target.value)}/></Label>
    <div className="flex gap-2"><button className={primary} disabled={busy} type="submit">{busy ? "Saving…" : row ? "Save changes" : "Add application"}</button><button className={secondary} disabled={busy} type="button" onClick={onClose}>Cancel</button></div>
  </form>;
}

function downloadText(text, filename) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function ApplicationCard({ row, onEdit, onDelete, busy }) {
  return <article className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0"><h3 className="break-words font-bold">{row.job_title}</h3><p className="text-sm text-slate-500">{row.company}</p></div>
      <span className={`rounded-full px-3 py-1 text-xs font-semibold ${row.status === "offer_received" ? "bg-emerald-100 text-emerald-700" : closed.includes(row.status) ? "bg-slate-100 text-slate-600" : "bg-violet-100 text-violet-700"}`}>{statuses[row.status]}</span>
    </div>
    <div className="grid gap-2 text-xs sm:grid-cols-2">
      {dates.filter(key => row[key]).map(key => <p key={key} className="flex items-center gap-1.5 text-slate-600"><CalendarDays size={14}/>{dateLabel[key]}: {row[key]}</p>)}
      {row.interview_status !== "none" && <p className="text-slate-600">Interview: {interviewStatuses[row.interview_status]}</p>}
    </div>
    {row.notes && <p className="whitespace-pre-wrap break-words text-sm text-slate-600">{row.notes}</p>}
    {row.interview_outcome && <p className="whitespace-pre-wrap break-words text-sm text-slate-600"><strong>Interview outcome:</strong> {row.interview_outcome}</p>}
    {row.job_id && <p className="text-xs text-amber-700">Catalog listing availability is not verified. Confirm the role and deadline with the employer.</p>}
    {row.source_url && <a className="text-sm font-semibold text-violet-700 underline" href={row.source_url} target="_blank" rel="noreferrer">Original listing</a>}
    {row.description && <details className="rounded-xl bg-slate-50 p-3 text-sm"><summary className="cursor-pointer font-medium">Job description</summary><p className="mt-2 whitespace-pre-wrap break-words">{row.description}</p></details>}
    {row.materials_saved_at && <details className="rounded-xl border border-violet-100 p-3 text-sm"><summary className="cursor-pointer font-semibold text-violet-700">Saved resume and cover letter</summary><p className="mt-2 text-xs text-slate-500">Student-saved drafts; review again before submitting.</p>
      {[["Tailored resume", row.tailored_resume, "tailored-resume.txt"], ["Cover letter", row.cover_letter, "cover-letter.txt"]].map(([name, text, filename]) => text && <section key={name} className="mt-3 space-y-2"><div className="flex items-center justify-between"><h4 className="font-semibold">{name}</h4><button className={secondary} type="button" onClick={() => downloadText(text, filename)}>Download</button></div><pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-3 text-xs">{text}</pre></section>)}
    </details>}
    <div className="flex gap-2"><button type="button" className={secondary} disabled={busy} onClick={() => onEdit(row)}>Edit application</button><button type="button" disabled={busy} onClick={() => onDelete(row)} className="inline-flex items-center gap-1 rounded-xl px-3 text-sm font-medium text-red-600 disabled:opacity-50"><Trash2 size={16}/> Remove</button></div>
  </article>;
}

export default function ApplicationTracker() {
  const [candidateId] = useState(() => localStorage.getItem("candidate_id"));
  const [filters, setFilters] = useState(emptyFilters);
  const [applied, setApplied] = useState(emptyFilters);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  const [editor, setEditor] = useState(null);
  const [busy, setBusy] = useState(false);
  const base = candidateId ? `/api/tracker/${encodeURIComponent(candidateId)}` : "";

  useEffect(() => {
    if (!base) return;
    const controller = new AbortController();
    const query = new URLSearchParams(Object.entries(applied).filter(([, value]) => value));
    Promise.all([
      readJson(`${base}/applications?${query}`, { signal: controller.signal }),
      readJson(`${base}/dashboard?as_of=${localToday()}`, { signal: controller.signal }),
    ]).then(([rows, dashboard]) => {
      if (!controller.signal.aborted) { setData({ rows, dashboard }); setError(""); }
    }).catch(err => { if (!controller.signal.aborted) setError(err.message); });
    return () => controller.abort();
  }, [base, applied, revision]);

  async function mutate(url, options) {
    if (busy || localStorage.getItem("candidate_id") !== candidateId) return;
    setBusy(true);
    setError("");
    try {
      await readJson(url, options);
      setEditor(null);
      setRevision(old => old + 1);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  if (!candidateId) return <section className="rounded-2xl border border-slate-200 bg-white p-6"><h2 className="font-bold">Create your student profile first</h2><p className="mt-2 text-sm text-slate-500">Use My Profile to create a student profile before tracking applications.</p></section>;
  const dashboard = data?.dashboard;
  const cards = [["Total applications", "total"], ["Active", "active"], ["Upcoming deadlines", "upcoming_deadlines"], ["Interviews scheduled", "interviews_scheduled"], ["Offers received", "offers_received"], ["Rejected", "rejected"]];
  return <section className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-3"><BriefcaseBusiness size={28} className="text-violet-600"/><div><h2 className="text-2xl font-bold">Application Tracker</h2><p className="text-sm text-slate-500">Manage saved roles, interviews and follow-ups.</p></div></div><button className={primary} disabled={busy} onClick={() => setEditor({ row: null })}><Plus size={17}/> Add application</button></div>
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">{cards.map(([label, key]) => <div key={key} className="rounded-2xl border border-slate-200 bg-white p-4"><p className="text-xs font-semibold text-slate-500">{label}</p><p className="mt-2 text-2xl font-bold text-violet-700">{dashboard?.[key] ?? "—"}</p></div>)}</div>
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-center justify-between gap-2"><h3 className="flex items-center gap-2 font-bold"><Bell size={18} className="text-amber-600"/> Reminders</h3><span className="text-xs text-slate-500">Next 7 days and overdue</span></div>
      {dashboard && <p className="mt-2 text-xs text-slate-500">{dashboard.pending_applications} pending · {dashboard.overdue_deadlines} overdue deadlines · {dashboard.completed} completed</p>}
      {!dashboard ? <p className="mt-3 text-sm text-slate-500">Loading reminders…</p> : dashboard.reminders.length === 0 ? <p className="mt-3 text-sm text-slate-500">No reminders. Add deadlines or follow-up dates to your applications.</p> : <div className="mt-3 max-h-72 space-y-2 overflow-auto">{dashboard.reminders.map(r => <div key={`${r.application_id}-${r.kind}`} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 p-3 text-sm"><div><p className="font-medium">{r.company} · {r.job_title}</p><p className="text-xs text-slate-600">{reminderLabel[r.kind]}</p></div><span className={`text-xs font-semibold ${r.overdue ? "text-red-700" : "text-slate-600"}`}>{r.overdue ? "Overdue · " : ""}{r.due_date || "No date set"}</span></div>)}</div>}
      <p className="mt-3 text-xs text-slate-500">Reminders are displayed in this dashboard; no emails or background notifications are sent.</p>
    </section>
    {error && <p role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    {editor && <TrackerEditor key={editor.row?.application_id || "new"} row={editor.row} busy={busy} onClose={() => setEditor(null)} onSave={payload => mutate(editor.row ? `${base}/applications/${editor.row.application_id}` : `${base}/applications`, jsonRequest(editor.row ? "PATCH" : "POST", payload))}/>}
    <form className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" onSubmit={e => { e.preventDefault(); setApplied({ ...filters }); }}>
      <div className="grid gap-3 sm:grid-cols-3">
        <Label title="Search company or title"><input className={field} placeholder="Company or role" value={filters.search} onChange={e => setFilters(old => ({ ...old, search: e.target.value }))}/></Label>
        <Label title="Status"><select className={field} value={filters.status} onChange={e => setFilters(old => ({ ...old, status: e.target.value }))}><option value="">All statuses</option><Options values={statuses}/></select></Label>
        <Label title="Activity"><select className={field} value={filters.activity} onChange={e => setFilters(old => ({ ...old, activity: e.target.value }))}><Options values={{ all: "All applications", active: "Active only", completed: "Completed only" }}/></select></Label>
      </div>
      <details><summary className="cursor-pointer text-xs font-semibold text-violet-700">Date filters</summary><div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">{[["deadline_from", "Deadline from"], ["deadline_to", "Deadline to"], ["applied_from", "Applied from"], ["applied_to", "Applied to"]].map(([key, label]) => <Label key={key} title={label}><input type="date" className={field} value={filters[key]} onChange={e => setFilters(old => ({ ...old, [key]: e.target.value }))}/></Label>)}</div></details>
      <div className="flex flex-wrap gap-2"><button type="submit" className={primary}><Search size={16}/> Apply filters</button><button type="button" className={secondary} onClick={() => { setFilters(emptyFilters); setApplied({ ...emptyFilters }); }}>Clear</button><button type="button" className={secondary} onClick={() => setRevision(old => old + 1)}>Refresh</button></div>
    </form>
    <div className="space-y-3">{!data ? <p role="status" className="text-sm text-slate-500">Loading applications…</p> : data.rows.length === 0 ? <p className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">No matching applications. Add a role manually or save one from Recommendations.</p> : data.rows.map(row => <ApplicationCard key={row.application_id} row={row} busy={busy} onEdit={row => setEditor({ row })} onDelete={row => { if (window.confirm(`Remove ${row.job_title} from your tracker, including saved materials?`)) mutate(`${base}/applications/${row.application_id}`, { method: "DELETE" }); }}/>)}</div>
  </section>;
}
