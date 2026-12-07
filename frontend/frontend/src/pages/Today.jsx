import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../lib/api";
import ScoreRing from "../components/ScoreRing";

function DetailList({ title, values }) {
  return <section className="mb-3"><h3 className="h6 fw-bold">{title}</h3>{values?.length ? <ul>{values.map((value, index) => <li key={`${title}-${index}`}>{value}</li>)}</ul> : <p className="small text-secondary">Nothing scheduled here yet.</p>}</section>;
}

export default function Today() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const load = useCallback(() => {
    setLoading(true);
    setError("");
    api.get("/api/v1/roadmaps/today")
      .then(({ data: response }) => setData(response))
      .catch(() => setError("Could not load today's task. Retry to refresh your plan."))
      .finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    let active = true;
    api.get("/api/v1/roadmaps/today")
      .then(({ data: response }) => { if (active) setData(response); })
      .catch(() => { if (active) setError("Could not load today's task. Retry to refresh your plan."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const complete = async () => {
    if (!data?.roadmap_id || !data.day) return;
    setWorking(true);
    try {
      await api.patch(`/api/v1/roadmaps/${data.roadmap_id}/days/${data.day.day_number}`, { completed: true });
      load();
    } catch {
      setError("Could not save your checklist update. Your task is still here; retry when ready.");
    } finally { setWorking(false); }
  };

  if (loading) return <div className="card-soft placeholder-glow" aria-label="Loading today's plan"><span className="placeholder col-5 mb-3"/><span className="placeholder col-8"/></div>;
  if (error && !data) return <div className="alert alert-danger" role="alert">{error}<button className="btn btn-link" onClick={load}>Retry</button></div>;
  if (!data?.roadmap_id) return <section className="card-soft"><h1 className="h3 fw-bold">Your preparation starts here</h1><p className="text-secondary">Complete the guided setup to get a role-specific daily plan.</p><Link className="btn btn-brand" to="/onboarding">Start onboarding</Link></section>;

  const day = data.day;
  return <>
    <div className="d-flex flex-wrap align-items-start justify-content-between gap-3 mb-3"><div><h1 className="h3 fw-bold mb-1">Today</h1><p className="text-secondary mb-0">Your next action for {data.target_role}</p></div><Link to="/roadmap" className="btn btn-outline-primary">View full roadmap</Link></div>
    {error && <div className="alert alert-danger" role="alert">{error}<button className="btn btn-link" onClick={data.day ? complete : load}>Retry</button></div>}
    <section className="card-soft mb-3"><div className="d-flex justify-content-between align-items-center gap-3"><div><div className="small text-secondary">Overall progress</div><div className="h5 fw-bold">{data.completed_days} of {data.total_days} days complete</div></div><div role="img" aria-label={`${data.progress_percent}% of roadmap complete`}><ScoreRing value={data.progress_percent} /></div><div className="text-end"><div className="small text-secondary">Streak</div><div className="h5 fw-bold">{data.streak} {data.streak === 1 ? "day" : "days"}</div></div></div>
    </section>
    {!day ? <section className="card-soft"><h2 className="h5 fw-bold">Roadmap complete</h2><p className="text-secondary">{data.next_action}</p><Link to="/roadmap" className="btn btn-brand">Review roadmap</Link></section> : <section className="card-soft">
      <div className="d-flex flex-wrap justify-content-between gap-3 mb-3"><div><span className="badge text-bg-light border mb-2">Plan day {day.day_number} · {new Date(`${day.scheduled_for}T00:00:00`).toLocaleDateString()}</span><h2 className="h4 fw-bold">{day.goal}</h2></div><span className="badge text-bg-primary align-self-start">Next action</span></div>
      <p>{day.practice_task}</p>
      <DetailList title="Topics" values={day.topics} />
      <DetailList title="Learning resources" values={day.resources} />
      <DetailList title="Mini quiz" values={day.mini_quiz} />
      <DetailList title="Practice questions" values={day.interview_questions} />
      <button className="btn btn-brand" disabled={working} onClick={complete}>{working ? "Saving…" : "Mark today's task complete"}</button>
    </section>}
  </>;
}
