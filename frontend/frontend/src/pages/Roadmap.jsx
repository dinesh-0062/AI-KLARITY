import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../lib/api";

export default function Roadmap() {
  const [roadmaps, setRoadmaps] = useState([]);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");

  const refresh = async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/api/v1/roadmaps");
      setRoadmaps(data);
    } catch {
      setError("Could not load your roadmap. Retry to try again.");
    } finally { setLoading(false); }
  };

  useEffect(() => {
    let active = true;
    api.get("/api/v1/roadmaps")
      .then(({ data }) => { if (active) setRoadmaps(data); })
      .catch(() => { if (active) setError("Could not load your roadmap. Retry to try again."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const setComplete = async (roadmap, day, completed) => {
    setWorking(true);
    setError("");
    try {
      const { data } = await api.patch(`/api/v1/roadmaps/${roadmap.id}/days/${day.day_number}`, { completed });
      setRoadmaps((current) => current.map((item) => item.id === data.id ? data : item));
    } catch {
      setError("Could not save this checklist change. Retry without losing your plan.");
    } finally { setWorking(false); }
  };

  const rebalance = async (roadmap) => {
    setWorking(true);
    setError("");
    try {
      const { data } = await api.post(`/api/v1/roadmaps/${roadmap.id}/rebalance`);
      setRoadmaps((current) => current.map((item) => item.id === data.id ? data : item));
    } catch {
      setError("Could not reschedule missed days. Retry when the connection is available.");
    } finally { setWorking(false); }
  };

  if (loading) return <div className="card-soft placeholder-glow" aria-label="Loading roadmap"><span className="placeholder col-6 mb-3"/><span className="placeholder col-9"/></div>;
  if (error && !roadmaps.length) return <div className="alert alert-danger">{error}<button className="btn btn-link" onClick={refresh}>Retry</button></div>;
  if (!roadmaps.length) return <section className="card-soft"><h1 className="h3 fw-bold">No roadmap yet</h1><p className="text-secondary">Choose your role, schedule and resume to create a personalized preparation plan.</p><Link className="btn btn-brand" to="/onboarding">Build a roadmap</Link></section>;

  const roadmap = roadmaps[0];
  const now = new Date();
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  const missed = roadmap.days.filter((day) => !day.completed && day.scheduled_for < today).length;
  return <>
    <div className="d-flex flex-wrap justify-content-between gap-3 mb-3"><div><h1 className="h3 fw-bold mb-1">Preparation roadmap</h1><p className="text-secondary mb-0">{roadmap.target_role} · {roadmap.duration_days} days · {roadmap.daily_study_minutes} minutes per day</p></div><Link to="/today" className="btn btn-brand align-self-start">Open Today</Link></div>
    {error && <div className="alert alert-danger">{error}</div>}
    <section className="card-soft mb-3"><div className="d-flex justify-content-between"><strong>{roadmap.completed_days}/{roadmap.duration_days} days complete</strong><span>{roadmap.progress_percent}%</span></div><div className="progress mt-2" role="progressbar" aria-label="Roadmap progress" aria-valuenow={roadmap.progress_percent} aria-valuemin="0" aria-valuemax="100"><div className="progress-bar" style={{ width: `${roadmap.progress_percent}%` }} /></div>
      {missed > 0 && <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mt-3"><span>{missed} missed day{missed === 1 ? "" : "s"} need rescheduling.</span><button className="btn btn-sm btn-outline-primary" disabled={working} onClick={() => rebalance(roadmap)}>{working ? "Rescheduling…" : "Rebalance missed days"}</button></div>}
    </section>
    <div className="d-grid gap-2">{roadmap.days.map((day) => <details className="card-soft" key={day.id}>
      <summary className="d-flex align-items-center gap-3"><input type="checkbox" aria-label={`Mark day ${day.day_number} complete`} checked={day.completed} disabled={working} onChange={(event) => setComplete(roadmap, day, event.target.checked)} onClick={(event) => event.stopPropagation()} />
        <span className="badge text-bg-light border">Day {day.day_number}</span><span className="flex-grow-1 fw-semibold">{day.goal}</span><small className="text-secondary">{day.scheduled_for}</small></summary>
      <div className="border-top mt-3 pt-3"><p>{day.practice_task}</p><h3 className="h6">Topics</h3><ul>{day.topics.map((item) => <li key={item}>{item}</li>)}</ul><h3 className="h6">Learning resources</h3><ul>{day.resources.map((item) => <li key={item}>{item}</li>)}</ul><h3 className="h6">Mini quiz</h3><ul>{day.mini_quiz.map((item, index) => <li key={index}>{item}</li>)}</ul><h3 className="h6">Practice questions</h3><ul>{day.interview_questions.map((item, index) => <li key={index}>{item}</li>)}</ul></div>
    </details>)}</div>
  </>;
}
