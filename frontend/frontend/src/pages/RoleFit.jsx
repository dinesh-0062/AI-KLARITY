import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../lib/api";

export default function RoleFit() {
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const retry = () => {
    setLoading(true);
    setError("");
    api.get("/api/v1/resumes")
      .then(({ data }) => setResumes(data))
      .catch(() => setError("Could not load your resume analyses."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    let active = true;
    api.get("/api/v1/resumes")
      .then(({ data }) => { if (active) setResumes(data); })
      .catch(() => { if (active) setError("Could not load your resume analyses."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  return <>
    <h1 className="h3 fw-bold mb-1">Role fit</h1>
    <p className="text-secondary mb-4">Role-fit scores below come from your uploaded resume and the target role you selected.</p>
    <div className="d-flex gap-2 mb-3"><Link to="/resume" className="btn btn-brand">Upload or analyze resume</Link><Link to="/market" className="btn btn-outline-primary">Explore job market</Link></div>
    {loading && <div className="card-soft placeholder-glow" aria-label="Loading role analyses"><span className="placeholder col-6" /></div>}
    {!loading && error && <div className="alert alert-danger">{error}<button className="btn btn-link" onClick={retry}>Retry</button></div>}
    {!loading && !error && !resumes.length && <div className="card-soft text-secondary">No role analyses yet. Upload a resume and select the role you want to prepare for.</div>}
    {!loading && !error && resumes.map((resume) => <Link key={resume.id} to={`/resume/analysis/${resume.id}`} className="card-soft d-flex flex-wrap align-items-center gap-3 text-decoration-none text-reset mb-2">
      <div className="flex-grow-1"><div className="fw-semibold">{resume.target_role}</div><div className="small text-secondary">{resume.filename}</div></div>
      <span className="badge text-bg-light border">{resume.overall_score ?? "—"}/100</span>
      {resume.score_improvement != null && <span className={`badge ${resume.score_improvement >= 0 ? "text-bg-success" : "text-bg-warning"}`}>{resume.score_improvement >= 0 ? "+" : ""}{resume.score_improvement} vs prior</span>}
    </Link>)}
  </>;
}
