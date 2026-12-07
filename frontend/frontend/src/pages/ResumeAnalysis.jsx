import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import ScoreRing from "../components/ScoreRing";
import api from "../lib/api";

const SCORES = [
  ["Role match", "role_match_score"],
  ["Skills coverage", "skills_coverage_score"],
  ["ATS friendliness", "ats_friendliness_score"],
  ["Impact", "impact_score"],
  ["Clarity", "clarity_score"],
];

function ListCard({ title, icon, items }) {
  return <section className="card-soft h-100">
    <h2 className="h6 fw-bold mb-3"><i className={`bi ${icon} text-primary me-2`} />{title}</h2>
    {items?.length ? <ul className="ps-3 mb-0">{items.map((item, index) => <li key={index} className="mb-2">{item}</li>)}</ul> : <p className="text-secondary mb-0">No items detected.</p>}
  </section>;
}

export default function ResumeAnalysis() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const load = useCallback(() => {
    setLoading(true);
    setError("");
    api.get(`/api/v1/resumes/${id}/analysis`)
      .then((response) => setData(response.data))
      .catch((err) => setError(err.response?.data?.detail || "Could not load this analysis."))
      .finally(() => setLoading(false));
  }, [id]);
  useEffect(() => {
    let active = true;
    api.get(`/api/v1/resumes/${id}/analysis`)
      .then((response) => { if (active) setData(response.data); })
      .catch((err) => { if (active) setError(err.response?.data?.detail || "Could not load this analysis."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [id]);

  if (loading) return <div className="card-soft placeholder-glow" aria-label="Loading analysis">
    <span className="placeholder col-5 mb-3" /><span className="placeholder col-8" />
  </div>;
  if (error) return <><div className="alert alert-danger">{error}<button className="btn btn-link" onClick={load}>Retry</button></div><Link to="/resume" className="auth-link">Back to resumes</Link></>;
  if (!data) return <div className="card-soft text-secondary">No analysis found. Upload a resume to create one.</div>;

  const sections = data.parsed_resume || {};
  return <>
    <Link to="/resume" className="auth-link small"><i className="bi bi-arrow-left me-1" />Back to resumes</Link>
    <h1 className="h3 fw-bold mt-2 mb-1">Resume analysis</h1>
    <p className="text-secondary mb-4">{data.filename} · Target role: <strong>{data.target_role}</strong></p>
    <div className="card-soft d-flex align-items-center gap-4 flex-wrap mb-3">
      <ScoreRing value={data.overall_score} suffix="" />
      <div><div className="fw-bold fs-5">Overall score: {data.overall_score}/100</div>
        <div className="text-secondary">Role-specific estimates based on the resume text and target role.</div>
        {data.score_improvement != null && <span className={`badge mt-2 ${data.score_improvement >= 0 ? "text-bg-success" : "text-bg-warning"}`}>{data.score_improvement >= 0 ? "+" : ""}{data.score_improvement} points vs previous upload for this role</span>}
      </div>
      <Link to={`/market?role=${encodeURIComponent(data.target_role)}`} className="btn btn-outline-primary ms-md-auto">View job market</Link>
    </div>

    <div className="row g-3 mb-3">{SCORES.map(([label, key]) => <div className="col-6 col-lg" key={key}><div className="card-soft h-100"><div className="text-secondary small">{label}</div><div className="h4 fw-bold mb-0">{data[key]}/100</div><div className="progress mt-2" role="progressbar" aria-label={`${label} score`} aria-valuenow={data[key]} aria-valuemin="0" aria-valuemax="100"><div className="progress-bar" style={{ width: `${data[key]}%` }} /></div></div></div>)}</div>

    <div className="row g-3 mb-3">
      <div className="col-md-6"><ListCard title="Top fixes" icon="bi-list-ol" items={data.top_fixes} /></div>
      <div className="col-md-6"><section className="card-soft h-100"><h2 className="h6 fw-bold mb-3">Role skills to address</h2>
        {data.missing_skills?.length ? <ol className="mb-0">{data.missing_skills.map((item) => <li key={item.skill} className="mb-2">{item.skill} <span className="badge text-bg-light">Priority {item.importance}/5</span></li>)}</ol> : <p className="text-secondary mb-0">No gaps in the sample skill map were found.</p>}
      </section></div>
    </div>

    <div className="row g-3 mb-3">
      <div className="col-md-6"><ListCard title="Strengths" icon="bi-check-circle" items={data.strengths} /></div>
      <div className="col-md-6"><ListCard title="Review these areas" icon="bi-exclamation-circle" items={data.weaknesses} /></div>
    </div>
    <div className="mb-3"><ListCard title="Potential red flags to verify" icon="bi-flag" items={data.red_flags} /></div>

    <section className="card-soft mb-3"><h2 className="h6 fw-bold">Suggested section rewrites</h2>
      {data.section_feedback?.length ? data.section_feedback.map((item, index) => <article key={`${item.section}-${index}`} className="border-top py-3">
        <h3 className="h6 mb-2">{item.section}</h3><p className="small text-secondary mb-1"><strong>Before:</strong> {item.before}</p>
        <p className="small mb-1"><strong>Suggested rewrite:</strong> {item.suggested_rewrite}</p><p className="small text-secondary mb-0">{item.note}</p>
      </article>) : <p className="text-secondary mb-0">No rewrite suggestions for these sections.</p>}
      <p className="small text-secondary mb-0">Suggestions are not claims about your experience. Verify every detail and replace placeholders only with facts you can support.</p>
    </section>

    <section className="card-soft mb-3"><h2 className="h6 fw-bold">Resume sections detected</h2><div className="row g-3">
      {[["Summary", sections.summary ? [sections.summary] : []], ["Skills", sections.skills], ["Experience", sections.experience], ["Projects", sections.projects], ["Education", sections.education], ["Certifications", sections.certifications]].map(([name, items]) => <div className="col-md-6" key={name}><strong>{name}</strong>{items?.length ? <ul className="small mb-0">{items.map((item, i) => <li key={i}>{item}</li>)}</ul> : <div className="small text-secondary">None detected</div>}</div>)}
    </div></section>
    <p className="small text-secondary">AI-KLARITY mock analysis is an estimate, not a hiring prediction. Review the extracted text and every suggestion.</p>
  </>;
}
