import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import api from "../lib/api";

const SUGGESTED_ROLES = ["Software Developer", "Finance Analyst", "HR Specialist", "Marketing Manager", "UX Designer", "Sales Representative", "Registered Nurse", "Operations Manager"];

export default function Market() {
  const [params] = useSearchParams();
  const [role, setRole] = useState(params.get("role") || "");
  const [region, setRegion] = useState("Global");
  const [insight, setInsight] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const loadInsight = async () => {
    if (!role.trim()) { setError("Enter a target role to view market insights."); return; }
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/api/v1/market", { params: { role: role.trim(), region } });
      setInsight(data);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not load market insight. Please retry.");
    } finally {
      setLoading(false);
    }
  };

  const salary = insight?.salary_min != null && insight?.salary_max != null
    ? `${new Intl.NumberFormat(undefined, { style: "currency", currency: insight.salary_currency, maximumFractionDigits: 0 }).format(insight.salary_min)} – ${new Intl.NumberFormat(undefined, { style: "currency", currency: insight.salary_currency, maximumFractionDigits: 0 }).format(insight.salary_max)}`
    : "Not available";

  return <>
    <h1 className="h3 fw-bold mb-1">Job market insight</h1>
    <p className="text-secondary mb-4">Compare role demand and skills. Sample figures are clearly labeled as estimates.</p>
    <form className="card-soft mb-3" onSubmit={(event) => { event.preventDefault(); loadInsight(); }}>
      <div className="row g-3 align-items-end">
        <div className="col-md-6"><label htmlFor="market-role" className="form-label">Target role</label>
          <input id="market-role" className="form-control" list="market-role-list" maxLength={160} value={role} onChange={(event) => setRole(event.target.value)} placeholder="e.g. Marketing Manager" />
          <datalist id="market-role-list">{SUGGESTED_ROLES.map((item) => <option value={item} key={item} />)}</datalist>
        </div>
        <div className="col-md-3"><label htmlFor="market-region" className="form-label">Region</label><input id="market-region" className="form-control" maxLength={100} value={region} onChange={(event) => setRegion(event.target.value)} /></div>
        <div className="col-md-3"><button className="btn btn-brand w-100" disabled={loading || !role.trim()} type="submit">{loading ? "Loading…" : "View insight"}</button></div>
      </div>
    </form>
    {error && <div className="alert alert-danger" role="alert">{error}{role.trim() && <button className="btn btn-link" onClick={loadInsight} type="button">Retry</button>}</div>}
    {loading && <div className="card-soft placeholder-glow" aria-label="Loading market insight"><span className="placeholder col-4 mb-3"/><span className="placeholder col-8"/></div>}
    {!loading && !insight && !error && <div className="card-soft text-secondary">Choose a role and region to see an estimate, its source and when the cached result was generated.</div>}
    {!loading && insight && <>
      <div className="alert alert-warning"><strong>{insight.estimated ? "Estimated sample data" : "Provider data"}.</strong> {insight.estimated ? "These figures are illustrative, are not live job counts, and should not be used as a hiring forecast." : "Provider results may be incomplete; check the source and timestamp."}</div>
      <div className="card-soft mb-3"><div className="d-flex flex-wrap align-items-start justify-content-between gap-2"><div><h2 className="h5 fw-bold mb-1">{insight.role}</h2><div className="text-secondary">{insight.region}</div></div><span className={`badge ${insight.estimated ? "text-bg-warning" : "text-bg-success"}`}>{insight.estimated ? "Estimated" : "Provider data"}</span></div>
        <div className="small text-secondary mt-3">Source: {insight.source}<br/>Last updated: {new Date(insight.last_updated).toLocaleString()}</div>
      </div>
      <div className="row g-3 mb-3">
        <div className="col-6 col-lg-3"><div className="card-soft h-100"><div className="text-secondary small">Approximate openings</div><div className="h4 fw-bold">{insight.open_positions.toLocaleString()}</div><div className="small">{insight.trend} trend</div></div></div>
        <div className="col-6 col-lg-3"><div className="card-soft h-100"><div className="text-secondary small">Salary range</div><div className="fw-bold">{salary}</div><div className="small text-secondary">Illustrative range</div></div></div>
        <div className="col-6 col-lg-3"><div className="card-soft h-100"><div className="text-secondary small">Entry level share</div><div className="h4 fw-bold">{insight.entry_share == null ? "—" : `${insight.entry_share}%`}</div></div></div>
        <div className="col-6 col-lg-3"><div className="card-soft h-100"><div className="text-secondary small">Senior share</div><div className="h4 fw-bold">{insight.senior_share == null ? "—" : `${insight.senior_share}%`}</div></div></div>
      </div>
      <div className="row g-3">
        <div className="col-md-6"><section className="card-soft h-100"><h2 className="h6 fw-bold">Skills often requested in this sample</h2>{insight.most_requested_skills.length ? <ol>{insight.most_requested_skills.map((item) => <li key={item.skill}>{item.skill}</li>)}</ol> : <p className="text-secondary mb-0">No skill data is available.</p>}</section></div>
        <div className="col-md-6"><section className="card-soft h-100"><h2 className="h6 fw-bold">Hiring locations</h2>{insight.top_locations.length ? <ol>{insight.top_locations.map((item) => <li key={item}>{item}</li>)}</ol> : <p className="text-secondary mb-0">No location data is available.</p>}</section></div>
        <div className="col-12"><section className="card-soft"><h2 className="h6 fw-bold">Companies</h2>{insight.top_companies.length ? <ul>{insight.top_companies.map((name) => <li key={name}>{name}</li>)}</ul> : <p className="text-secondary mb-0">{insight.companies_note}</p>}</section></div>
      </div>
    </>}
  </>;
}
