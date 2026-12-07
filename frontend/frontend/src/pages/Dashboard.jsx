import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/auth-context";
import StatCard from "../components/StatCard";
import api from "../lib/api";

const ACTIONS = [
  { to: "/resume", icon: "bi-upload", title: "Upload resume", text: "Get role specific feedback and an ATS review." },
  { to: "/role-fit", icon: "bi-bullseye", title: "Check role fit", text: "Review a target role against your resume." },
  { to: "/interview", icon: "bi-mic", title: "Start mock interview", text: "Practice role specific questions." },
];

function Metric({ label, value }) {
  return <div className="card-soft h-100"><div className="text-secondary small">{label}</div><div className="h4 fw-bold mb-0">{value ?? "—"}</div></div>;
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const firstName = (user?.name || "there").split(" ")[0];
  const load = useCallback(() => {
    setLoading(true);
    setError("");
    api.get("/api/v1/analytics")
      .then((response) => setData(response.data))
      .catch((err) => setError(err.response?.data?.detail || "Could not load your progress."))
      .finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    let active = true;
    api.get("/api/v1/analytics")
      .then((response) => { if (active) setData(response.data); })
      .catch((err) => { if (active) setError(err.response?.data?.detail || "Could not load your progress."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  return <>
    <h1 className="h3 fw-bold mb-1">Welcome back, {firstName} 👋</h1>
    <p className="text-secondary mb-4">Your progress from saved practice activity.</p>
    {loading ? <div className="card-soft mb-4" role="status">Loading your progress…</div> : null}
    {error ? <div className="alert alert-danger" role="alert">{error} <button className="btn btn-link" onClick={load}>Retry</button></div> : null}
    {!loading && !error && data && <>
      {!data.has_activity && <div className="alert alert-info" role="status">No practice data yet. Start with your resume to build a progress summary.</div>}
      <div className="row g-3 mb-4">
        <div className="col-6 col-lg-3"><StatCard icon="bi-speedometer2" label="Readiness estimate" value={data.readiness_score == null ? "—" : `${data.readiness_score}/100`} /></div>
        <div className="col-6 col-lg-3"><StatCard icon="bi-file-earmark-text" label="Latest resume" value={data.resume.latest_score == null ? "—" : `${data.resume.latest_score}/100`} /></div>
        <div className="col-6 col-lg-3"><StatCard icon="bi-mic" label="Interview sessions" value={data.interview.sessions} /></div>
        <div className="col-6 col-lg-3"><StatCard icon="bi-lightning" label="Practice streak" value={`${data.streak_days} days`} /></div>
      </div>
      {data.readiness_basis && <p className="small text-secondary">{data.readiness_basis}</p>}
      <section className="mb-4" aria-labelledby="weekly-title"><h2 id="weekly-title" className="h5 fw-bold mb-3">This week</h2><div className="row g-3">
        <div className="col-4"><Metric label="Resume analyses" value={data.weekly_summary.resume_analyses} /></div>
        <div className="col-4"><Metric label="Interview answers" value={data.weekly_summary.interview_answers} /></div>
        <div className="col-4"><Metric label="Coding submissions" value={data.weekly_summary.coding_submissions} /></div>
      </div></section>
      <section className="card-soft mb-4" aria-labelledby="skills-title"><h2 id="skills-title" className="h5 fw-bold">Coding practice by topic</h2>
        {data.coding.topic_attempts.length ? <ul className="mb-0">{data.coding.topic_attempts.map((item) => <li key={item.topic}>{item.topic}: {item.attempts} attempts</li>)}</ul> : <p className="text-secondary mb-0">No coding topics attempted yet.</p>}
      </section>
      <section className="card-soft mb-4" aria-labelledby="voice-title"><h2 id="voice-title" className="h5 fw-bold">Voice practice</h2>
        {data.voice.samples ? <p className="mb-0">Average {data.voice.average_fillers} fillers and {data.voice.average_words_per_minute} words per minute across {data.voice.samples} saved metric samples. These are practice estimates.</p> : <p className="text-secondary mb-0">No voice metrics saved.</p>}
      </section>
      <div className="card-soft mb-4"><strong>Suggested next step:</strong> {data.next_action}</div>
    </>}

    <h2 className="h5 fw-bold mb-3">Quick actions</h2>
    <div className="row g-3 mb-4">
      {ACTIONS.map((a) => <div className="col-md-4" key={a.to}><Link to={a.to} className="card-soft d-block text-decoration-none text-reset h-100">
        <div className="stat-icon mb-3"><i className={`bi ${a.icon}`} /></div><div className="fw-semibold">{a.title}</div><div className="text-secondary small">{a.text}</div>
      </Link></div>)}
    </div>
  </>;
}
