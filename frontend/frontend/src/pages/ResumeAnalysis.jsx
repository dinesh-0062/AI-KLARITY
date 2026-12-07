import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import ScoreRing from "../components/ScoreRing";
import api from "../lib/api";

function ListCard({ title, icon, color, items }) {
  return (
    <div className="card-soft h-100">
      <h2 className="h6 fw-bold mb-3">
        <i className={`bi ${icon} text-${color} me-2`} />{title}
      </h2>
      {items.length === 0 ? (
        <p className="text-secondary mb-0">Nothing to show.</p>
      ) : (
        <ul className="ps-3 mb-0">
          {items.map((t, i) => <li key={i} className="mb-2">{t}</li>)}
        </ul>
      )}
    </div>
  );
}

export default function ResumeAnalysis() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get(`/api/v1/resumes/${id}/analysis`)
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Could not load this analysis."));
  }, [id]);

  if (error) {
    return (
      <>
        <div className="alert alert-danger">{error}</div>
        <Link to="/resume" className="auth-link">Back to resumes</Link>
      </>
    );
  }
  if (!data) return <div className="spinner-border text-primary" role="status" />;

  const verdict =
    data.ats_score >= 85 ? "Excellent. Your resume is in great shape."
    : data.ats_score >= 70 ? "Good start. Fix the points below to push it higher."
    : "Needs work. Focus on the improvements below.";

  return (
    <>
      <Link to="/resume" className="auth-link small">
        <i className="bi bi-arrow-left me-1" /> Back to resumes
      </Link>
      <h1 className="h3 fw-bold mt-2 mb-1">Resume analysis</h1>
      <p className="text-secondary mb-4">{data.filename}</p>

      <div className="card-soft d-flex align-items-center gap-4 flex-wrap mb-3">
        <ScoreRing value={data.ats_score} suffix="" />
        <div>
          <div className="fw-bold fs-5">ATS score: {data.ats_score}/100</div>
          <div className="text-secondary">{verdict}</div>
        </div>
        <Link to="/role-fit" className="btn btn-brand ms-md-auto">Check role fit</Link>
      </div>

      <div className="card-soft mb-3">
        <h2 className="h6 fw-bold mb-3">Skills detected</h2>
        {data.skills.length === 0 && <span className="text-secondary">No skills detected.</span>}
        {data.skills.map((s) => (
          <span key={s} className="badge text-bg-light border me-2 mb-2 fw-medium">{s}</span>
        ))}
      </div>

      <div className="row g-3">
        <div className="col-md-6"><ListCard title="Strengths" icon="bi-check-circle-fill" color="success" items={data.strengths} /></div>
        <div className="col-md-6"><ListCard title="Needs improvement" icon="bi-exclamation-circle-fill" color="warning" items={data.weaknesses} /></div>
        <div className="col-12"><ListCard title="Suggestions" icon="bi-lightbulb-fill" color="primary" items={data.suggestions} /></div>
      </div>
    </>
  );
}