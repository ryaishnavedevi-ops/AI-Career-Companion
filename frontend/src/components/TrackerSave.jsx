import { useState } from "react";
import { Bookmark } from "lucide-react";

export default function TrackerSave({ candidateId, jobId, materials, disabled = false }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);

  async function save() {
    if (busy || !candidateId || !jobId || localStorage.getItem("candidate_id") !== candidateId) return;
    setBusy(true);
    setMessage("");
    setFailed(false);
    try {
      const base = `/api/tracker/${encodeURIComponent(candidateId)}/applications`;
      const response = await fetch(base, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_id: String(jobId) }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Could not save this internship.");
      if (materials) {
        if (data.materials_saved_at && !window.confirm("Replace the previously saved resume and cover letter for this application?")) {
          setMessage("Previous materials kept.");
          return;
        }
        const attachment = await fetch(`${base}/${data.application_id}/materials`, {
          method: "PUT", headers: { "Content-Type": "application/json" },
          body: JSON.stringify(materials),
        });
        if (!attachment.ok) {
          const error = await attachment.json().catch(() => ({}));
          throw new Error(typeof error.detail === "string" ? error.detail : "Role saved, but materials could not be attached.");
        }
      }
      setMessage(materials ? "Materials saved to Application Tracker." : "Internship saved to Application Tracker.");
    } catch (err) {
      setFailed(true);
      setMessage(err.message || "Save failed.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="flex flex-wrap items-center gap-2">
    <button type="button" onClick={save} disabled={busy || disabled || !candidateId || !jobId}
      className="inline-flex items-center gap-2 rounded-xl border border-violet-200 bg-violet-50 px-4 py-2.5 text-sm font-semibold text-violet-700 hover:bg-violet-100 disabled:opacity-50">
      <Bookmark size={16} /> {busy ? "Saving…" : materials ? "Save reviewed materials" : "Save to tracker"}
    </button>
    {message && <span role={failed ? "alert" : "status"} className={`text-xs ${failed ? "text-red-700" : "text-emerald-700"}`}>{message}</span>}
  </div>;
}
