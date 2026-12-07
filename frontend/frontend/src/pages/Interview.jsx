import { useEffect, useState } from "react";
import api from "../lib/api";
import VoiceAnswer from "../components/VoiceAnswer";

const initial = { role: "", level: "Intermediate", interview_type: "mixed", duration_minutes: 15, difficulty: "medium", persona: "neutral", mode: "text" };
const label = (x) => x.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());

export default function Interview() {
  const [form, setForm] = useState(initial); const [sessions, setSessions] = useState([]);
  const [session, setSession] = useState(null); const [report, setReport] = useState(null);
  const [answer, setAnswer] = useState(""); const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const activeTurn = session?.turns?.find((t) => t.status === "active");
  const load = async () => { try { const { data } = await api.get("/api/v1/interviews"); setSessions(data); } catch { setError("Could not load your interviews. Retry the page."); } };
  useEffect(() => { let active = true; api.get("/api/v1/interviews").then(({ data }) => { if (active) setSessions(data); }).catch(() => { if (active) setError("Could not load your interviews. Retry the page."); }); return () => { active = false; }; }, []);
  const run = async (fn) => { setBusy(true); setError(""); try { await fn(); } catch (e) { setError(e.response?.data?.detail || "Request failed. Your saved progress is unchanged; retry."); } finally { setBusy(false); } };
  const start = () => run(async () => { const { data } = await api.post("/api/v1/interviews", form); setSession(data); setReport(null); setAnswer(""); });
  const submit = (capture = null) => run(async () => {
    const { data } = await api.post(`/api/v1/interviews/${session.id}/answers`, { turn_id: activeTurn.id, answer });
    setSession(data.session); setAnswer("");
    if (capture?.metrics) {
      const payload = new FormData(); payload.append("metrics", JSON.stringify(capture.metrics)); payload.append("retain_audio", String(capture.retainAudio));
      if (capture.retainAudio) { payload.append("retention_days", String(capture.retentionDays)); if (capture.blob) payload.append("audio", capture.blob, "interview-audio.webm"); }
      await api.post(`/api/v1/interviews/${session.id}/turns/${activeTurn.id}/voice`, payload);
    }
    if (data.report) { const latest = await api.get(`/api/v1/interviews/${session.id}/report`); setReport(latest.data); }
  });
  const open = (s) => run(async () => { const { data } = await api.get(`/api/v1/interviews/${s.id}`); setSession(data); setReport(null); if (data.status === "completed") { const res = await api.get(`/api/v1/interviews/${s.id}/report`); setReport(res.data); } });
  const pause = () => run(async () => { await api.post(`/api/v1/interviews/${session.id}/pause`); setSession(null); await load(); });
  const resume = (s) => run(async () => { const { data } = await api.post(`/api/v1/interviews/${s.id}/resume`); setSession(data); });
  const retry = (turn) => run(async () => { const { data } = await api.post(`/api/v1/interviews/${session.id}/turns/${turn.id}/retry`); setSession(data); setReport(null); setAnswer(""); });
  const deleteAudio = (turn) => run(async () => { await api.delete(`/api/v1/interviews/${session.id}/turns/${turn.id}/voice/audio`); const { data } = await api.get(`/api/v1/interviews/${session.id}/report`); setReport(data); });
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  if (report) return <><h1 className="h3 fw-bold">Interview report</h1><p className="text-secondary">{report.role} · deterministic mock rubric</p><div className="card-soft mb-3"><div className="display-6 fw-bold">{report.overall_rating}/10</div><p>{report.overall_explanation}</p><p className="mb-0">{report.comparison}</p></div><div className="row g-3 mb-3">{[["Strengths",report.strengths],["Practice next",report.weaknesses],["7-day plan",report.improvement_plan]].map(([title,items])=><div className="col-lg-4" key={title}><section className="card-soft h-100"><h2 className="h5">{title}</h2><ul>{items.map((x,i)=><li key={i}>{x}</li>)}</ul></section></div>)}</div>{report.turns.filter(t=>t.is_scored&&t.answer).map(t=><section className="card-soft mb-3" key={t.id}><div className="d-flex justify-content-between"><strong>{t.question}</strong><span>{t.overall_score}/10</span></div><p className="text-secondary">{t.answer}</p><p>{t.score_explanation}</p><p>Content feedback: {t.feedback}</p>{t.better_answer&&<p><strong>Template:</strong> {t.better_answer}</p>}{t.voice_metrics&&<div className="border rounded p-3 mt-3"><strong>Delivery analysis (estimated)</strong><p className="mb-1">{t.voice_metrics.words_per_minute} words/min · {t.voice_metrics.filler_count} fillers · {t.voice_metrics.pause_count} pauses (average {t.voice_metrics.average_pause_ms} ms) · volume consistency {t.voice_metrics.volume_consistency == null ? "unavailable" : `${t.voice_metrics.volume_consistency}%`}</p><p className="mb-1">Clarity estimate {t.voice_metrics.clarity_estimate}/10 · confidence cue estimate {t.voice_metrics.confidence_estimate}/10. Tone feedback is an estimate based on transcript and timing; it is not a direct assessment.</p>{t.voice_metrics.audio_consent&&<div className="small mb-2">Audio retention consent recorded; {t.voice_metrics.audio_deleted_at ? "audio deleted" : t.voice_metrics.audio_expires_at ? `scheduled expiry ${new Date(t.voice_metrics.audio_expires_at).toLocaleDateString()}` : "no retained audio clip is stored"}.</div>}{t.voice_metrics.audio_consent&&!t.voice_metrics.audio_deleted_at&&t.voice_metrics.audio_expires_at&&<button type="button" className="btn btn-sm btn-outline-danger" onClick={()=>deleteAudio(t)} disabled={busy}>Delete retained audio now</button>}</div>}<button className="btn btn-outline-primary mt-3" onClick={()=>retry(t)} disabled={busy}>Retry this question</button></section>)}<button className="btn btn-brand" onClick={()=>{setSession(null);setReport(null);setForm(initial);load();}}>New interview</button></>;
  if (session) {
    return (
      <>
        <div className="d-flex justify-content-between align-items-center mb-3">
          <div><h1 className="h3 fw-bold mb-1">{session.role} interview</h1><span className="badge text-bg-warning">{session.mode === "voice" ? "Voice practice · estimated delivery analysis" : "Text practice · mock scoring"}</span></div>
          <button className="btn btn-outline-secondary" onClick={pause} disabled={busy}>Pause and save</button>
        </div>
        <div className="card-soft mb-3">
          <div className="d-flex justify-content-between"><span className="badge text-bg-light">{label(activeTurn?.stage || "complete")}</span><span>{session.main_questions_asked}/{session.main_question_count} main questions</span></div>
          <h2 className="h4 mt-3">{activeTurn?.question || "Interview complete"}</h2>
          {activeTurn?.status === "active" && (session.mode === "voice" ? (
            <VoiceAnswer key={activeTurn.id} question={activeTurn.question} value={answer} onChange={setAnswer} busy={busy} onSubmit={submit} />
          ) : (
            <>
              <label className="form-label" htmlFor="interview-answer">Your answer</label>
              <textarea id="interview-answer" className="form-control mb-3" rows="5" maxLength="12000" value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Use a real example. Avoid sharing private personal information." />
              <button className="btn btn-brand" disabled={busy || (activeTurn.is_scored && !answer.trim())} onClick={() => submit()}>{busy ? "Saving…" : "Submit answer"}</button>
            </>
          ))}
        </div>
        {session.turns.filter((turn) => turn.status === "answered" && turn.is_scored).map((turn) => (
          <div className="card-soft mb-2" key={turn.id}>
            <strong>{turn.overall_score}/10 · {turn.feedback}</strong>
            <p className="small text-secondary mb-0">{turn.score_explanation}</p>
            {turn.voice_metrics && <p className="small mb-0">Delivery estimate: {turn.voice_metrics.words_per_minute} words/min · {turn.voice_metrics.filler_count} fillers · {turn.voice_metrics.pause_count} pauses · clarity {turn.voice_metrics.clarity_estimate}/10 · confidence cue estimate {turn.voice_metrics.confidence_estimate}/10</p>}
          </div>
        ))}
      </>
    );
  }
  return <><h1 className="h3 fw-bold mb-1">Interview practice</h1><p className="text-secondary">Choose text or voice and review a saved rubric report.</p><div className="alert alert-info">AI_MODE=mock: questions come from a built-in sample and scores use simple text heuristics. Voice delivery measures are browser-derived estimates, not clinical or objective assessments. Content and delivery scores are shown separately.</div>{error&&<div role="alert" className="alert alert-danger">{error}</div>}<form className="card-soft mb-4" onSubmit={e=>{e.preventDefault();start();}}><label className="form-label" htmlFor="role">Target role</label><input id="role" className="form-control mb-3" maxLength="160" minLength="2" required value={form.role} onChange={set("role")} placeholder="e.g. Product Manager"/><div className="row g-3"><div className="col-md-4"><label className="form-label" htmlFor="mode">Interview mode</label><select id="mode" className="form-select" value={form.mode} onChange={set("mode")}><option value="text">Text</option><option value="voice">Voice</option></select></div>{[["level","Level",["Entry","Intermediate","Senior"]],["interview_type","Interview type",["mixed","hr","behavioral","technical","case_study","domain_specific","system_design"]],["difficulty","Difficulty",["easy","medium","hard"]],["persona","Interviewer style",["friendly","neutral","strict"]],["duration_minutes","Duration",[10,15,20,30,40]]].map(([key,title,opts])=><div className="col-md-4" key={key}><label className="form-label" htmlFor={key}>{title}</label><select id={key} className="form-select" value={form[key]} onChange={set(key)}>{opts.map(o=><option value={o} key={o}>{typeof o==="number"?`${o} minutes`:label(o)}</option>)}</select></div>)}</div><button className="btn btn-brand mt-4" disabled={busy}>{busy?"Starting…":"Start interview"}</button></form><h2 className="h5">Saved sessions</h2>{busy&&!sessions.length&&<p>Loading…</p>}{!sessions.length&&!busy&&!error&&<div className="card-soft text-secondary">No interviews yet. Choose a role above to start.</div>}{sessions.map(s=><div className="card-soft mb-2 d-flex justify-content-between align-items-center" key={s.id}><span><strong>{s.role}</strong> · {s.mode} · {s.status} · {s.created_at?.slice(0,10)}</span>{s.status==="paused"?<button className="btn btn-outline-primary" disabled={busy} onClick={()=>resume(s)}>Resume</button>:<button className="btn btn-outline-primary" disabled={busy} onClick={()=>open(s)}>{s.status==="completed"?"View report":"Open"}</button>}</div>)}</>;
}
