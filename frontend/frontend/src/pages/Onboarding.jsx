import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../lib/api";
import { useAuth } from "../context/auth-context";

const FIELDS = ["Technology", "Finance", "Marketing", "Human Resources", "Design", "Sales", "Healthcare", "Operations", "Other"];
const LEVELS = ["Entry level", "Intermediate", "Senior"];
const DAYS = [7, 14, 21, 30];

export default function Onboarding() {
  const navigate = useNavigate();
  const { refreshProfile, user } = useAuth();
  const [step, setStep] = useState(1);
  const [field, setField] = useState(user?.field || "");
  const [role, setRole] = useState(user?.target_role || "");
  const [level, setLevel] = useState(user?.experience_level || "Entry level");
  const [duration, setDuration] = useState(14);
  const [minutes, setMinutes] = useState(user?.daily_study_minutes || 60);
  const [file, setFile] = useState(null);
  const [resumes, setResumes] = useState([]);
  const [selectedResume, setSelectedResume] = useState(null);
  const [resumeReady, setResumeReady] = useState(false);
  const [market, setMarket] = useState(null);
  const [roadmapId, setRoadmapId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api.get("/api/v1/resumes")
      .then(({ data }) => { if (active) setResumes(data); })
      .catch(() => { if (active) setError("Could not check for existing resume versions."); });
    return () => { active = false; };
  }, []);

  const uploadResume = async () => {
    if (!file) { setError("Choose a PDF or DOCX resume first."); return; }
    if (file.size > 5 * 1024 * 1024) { setError("Resume must be 5 MB or smaller."); return; }
    if (!/\.(pdf|docx)$/i.test(file.name)) { setError("Only PDF or DOCX resumes are accepted."); return; }
    setLoading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("target_role", role);
      form.append("file", file);
      await api.post("/api/v1/resumes", form);
      setResumeReady(true);
      const { data } = await api.get("/api/v1/resumes");
      setResumes(data);
    } catch (err) {
      setError(err.response?.data?.detail || "Resume upload failed. You can retry without losing your choices.");
    } finally {
      setLoading(false);
    }
  };

  const continueFromResume = () => {
    if (!resumeReady && !selectedResume) { setError("Upload a resume or choose an existing version for this target role."); return; }
    setError("");
    setStep(3);
  };

  const showMarket = async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/api/v1/market", { params: { role, region: "Global" } });
      setMarket(data);
      setStep(4);
    } catch (err) {
      setError(err.response?.data?.detail || "Market insight could not load. Retry to continue setup.");
    } finally {
      setLoading(false);
    }
  };

  const createRoadmap = async () => {
    setLoading(true);
    setError("");
    try {
      let currentRoadmapId = roadmapId;
      if (!currentRoadmapId) {
        const { data } = await api.post("/api/v1/roadmaps", {
          target_role: role, field, experience_level: level,
          duration_days: Number(duration), daily_study_minutes: Number(minutes),
        });
        currentRoadmapId = data.id;
        setRoadmapId(currentRoadmapId);
      }
      await api.put("/api/v1/profile", {
        field, target_role: role, experience_level: level,
        preferred_language: "English", daily_study_minutes: Number(minutes), onboarding_completed: true,
      });
      await refreshProfile();
      setStep(5);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not finish setup. Your choices are saved on this page; retry when ready.");
    } finally {
      setLoading(false);
    }
  };

  const progress = Math.round((step / 5) * 100);
  return <>
    <div className="d-flex align-items-start justify-content-between gap-3 mb-3"><div><h1 className="h3 fw-bold mb-1">Build your preparation plan</h1><p className="text-secondary mb-0">Step {step} of 5 · Your choices stay on this page if an action fails.</p></div>{step < 5 && <Link to="/resume" className="small">Resume page</Link>}</div>
    <div className="progress mb-4" role="progressbar" aria-label="Onboarding progress" aria-valuenow={progress} aria-valuemin="0" aria-valuemax="100"><div className="progress-bar" style={{ width: `${progress}%` }} /></div>
    {error && <div className="alert alert-danger" role="alert">{error}</div>}

    {step === 1 && <section className="card-soft"><h2 className="h5 fw-bold">1. Choose your field and target role</h2>
      <label className="form-label" htmlFor="onboarding-field">Field</label><input id="onboarding-field" className="form-control mb-3" list="field-options" value={field} onChange={(event) => setField(event.target.value)} placeholder="Choose or enter a field" />
      <datalist id="field-options">{FIELDS.map((item) => <option key={item} value={item} />)}</datalist>
      <label className="form-label" htmlFor="onboarding-role">Target role</label><input id="onboarding-role" className="form-control mb-3" maxLength={160} value={role} onChange={(event) => setRole(event.target.value)} placeholder="e.g. Finance Analyst" />
      <label className="form-label" htmlFor="onboarding-level">Current experience level</label><select id="onboarding-level" className="form-select mb-3" value={level} onChange={(event) => setLevel(event.target.value)}>{LEVELS.map((item) => <option key={item}>{item}</option>)}</select>
      <button className="btn btn-brand" disabled={field.trim().length < 2 || role.trim().length < 2} onClick={() => { setError(""); setStep(2); }}>Continue to resume</button>
    </section>}

    {step === 2 && <section className="card-soft"><h2 className="h5 fw-bold">2. Add a resume for {role}</h2><p className="text-secondary">PDF or DOCX, maximum 5 MB. The server verifies the file content.</p>
      <label className="form-label" htmlFor="onboarding-file">Resume file</label><input id="onboarding-file" className="form-control mb-2" type="file" accept=".pdf,.docx" onChange={(event) => { setFile(event.target.files?.[0] || null); setResumeReady(false); setSelectedResume(null); }} />
      {file && <button className="btn btn-outline-primary mb-3" disabled={loading} onClick={uploadResume}>{loading ? "Analyzing resume…" : "Upload and analyze"}</button>}
      {resumeReady && <div className="alert alert-success py-2">Resume analyzed for {role}.</div>}
      {resumes.filter((item) => item.target_role?.toLowerCase() === role.trim().toLowerCase()).length > 0 && <div className="border-top pt-3 mt-2"><h3 className="h6">Or choose an existing version for this role</h3>
        {resumes.filter((item) => item.target_role?.toLowerCase() === role.trim().toLowerCase()).map((item) => <label key={item.id} className="d-flex align-items-center gap-2 py-2"><input type="radio" name="existing-resume" checked={selectedResume === item.id} onChange={() => { setSelectedResume(item.id); setResumeReady(false); }} />{item.filename} · score {item.overall_score ?? "—"}</label>)}
      </div>}
      <div className="d-flex gap-2 mt-3"><button className="btn btn-outline-secondary" onClick={() => setStep(1)}>Back</button><button className="btn btn-brand" onClick={continueFromResume}>Continue to schedule</button></div>
    </section>}

    {step === 3 && <section className="card-soft"><h2 className="h5 fw-bold">3. Set your schedule</h2><label htmlFor="plan-days" className="form-label">Preparation duration (days)</label><select id="plan-days" className="form-select mb-3" value={duration} onChange={(event) => setDuration(Number(event.target.value))}>{DAYS.map((item) => <option key={item} value={item}>{item} days</option>)}</select>
      <label htmlFor="daily-time" className="form-label">Daily study time</label><select id="daily-time" className="form-select mb-3" value={minutes} onChange={(event) => setMinutes(Number(event.target.value))}><option value={30}>30 minutes</option><option value={60}>1 hour</option><option value={90}>1.5 hours</option><option value={120}>2 hours</option></select>
      <div className="d-flex gap-2"><button className="btn btn-outline-secondary" onClick={() => setStep(2)}>Back</button><button className="btn btn-brand" disabled={loading} onClick={showMarket}>{loading ? "Loading insight…" : "Continue to market insight"}</button></div>
    </section>}

    {step === 4 && market && <section className="card-soft"><h2 className="h5 fw-bold">4. Job market snapshot: {role}</h2>
      <div className="alert alert-warning"><strong>Estimated sample data.</strong> This is illustrative, not live job-market data. Source: {market.source}. Last updated: {new Date(market.last_updated).toLocaleString()}.</div>
      <p><strong>Approximate openings:</strong> {market.open_positions.toLocaleString()} · <strong>Trend:</strong> {market.trend}</p>
      <p><strong>Prioritized skills:</strong> {market.most_requested_skills.map((item) => item.skill).join(", ") || "No sample skills available"}</p>
      <p className="text-secondary">The roadmap will prioritize skill gaps found in your resume and these sample demand topics. {market.companies_note}</p>
      <div className="d-flex gap-2"><button className="btn btn-outline-secondary" onClick={() => setStep(3)}>Back</button><button className="btn btn-brand" disabled={loading} onClick={createRoadmap}>{loading ? "Building plan…" : "Create my roadmap"}</button></div>
    </section>}

    {step === 5 && <section className="card-soft"><div className="stat-icon mb-3"><i className="bi bi-check2-circle" /></div><h2 className="h4 fw-bold">Your roadmap is ready</h2><p className="text-secondary">A {duration}-day {role} plan is scheduled for {minutes} minutes each day. Today’s page shows the next task.</p><button className="btn btn-brand" onClick={() => navigate("/today", { replace: true })}>Open Today</button></section>}
  </>;
}
