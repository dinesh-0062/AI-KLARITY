import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../lib/api";

const MAX_MB = 5;
const ALLOWED_EXT = [".pdf", ".docx"];
const ROLE_SUGGESTIONS = ["Software Developer", "Finance Analyst", "HR Specialist", "Marketing Manager", "UX Designer", "Sales Representative", "Registered Nurse", "Operations Manager"];

export default function Resume() {
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [error, setError] = useState("");
  const [drag, setDrag] = useState(false);
  const [loading, setLoading] = useState(false);
  const [resumes, setResumes] = useState([]);
  const [listLoading, setListLoading] = useState(true);
  const [targetRole, setTargetRole] = useState("");

  const loadResumes = () => {
    setListLoading(true);
    setError("");
    let active = true;
    api.get("/api/v1/resumes")
      .then(({ data }) => { if (active) setResumes(data); })
      .catch(() => { if (active) setError("Could not load your previous uploads."); })
      .finally(() => { if (active) setListLoading(false); });
    return () => { active = false; };
  };

  useEffect(() => {
    let active = true;
    api.get("/api/v1/resumes")
      .then(({ data }) => { if (active) setResumes(data); })
      .catch(() => { if (active) setError("Could not load your previous uploads."); })
      .finally(() => { if (active) setListLoading(false); });
    return () => { active = false; };
  }, []);

  const pick = (f) => {
    setError("");
    if (!f) return;
    const ok = ALLOWED_EXT.some((ext) => f.name.toLowerCase().endsWith(ext));
    if (!ok) return setError("Only PDF or DOCX files are allowed.");
    if (f.size > MAX_MB * 1024 * 1024) return setError(`File must be under ${MAX_MB} MB.`);
    setFile(f);
  };

  const analyze = async () => {
    setLoading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("target_role", targetRole);
      const { data } = await api.post("/api/v1/resumes", form);
      navigate(`/resume/analysis/${data.resume_id}`);
    } catch (err) {
      setError(err.response?.data?.detail || "Upload failed. Please try again.");
      setLoading(false);
    }
  };

  const remove = async (id) => {
    if (!window.confirm("Delete this resume and its analysis?")) return;
    try {
      await api.delete(`/api/v1/resumes/${id}`);
      setResumes((r) => r.filter((x) => x.id !== id));
    } catch {
      setError("Could not delete. Please try again.");
    }
  };

  const fmt = (iso) =>
    new Date(iso).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });

  return (
    <>
      <h1 className="h3 fw-bold mb-1">Resume</h1>
      <p className="text-secondary mb-4">Choose a target role, then upload a PDF or DOCX (up to 5 MB) for a role-specific review.</p>

      <div className="card-soft mb-4">
        <label htmlFor="target-role" className="form-label fw-medium">Target role</label>
        <input id="target-role" className="form-control mb-3" list="resume-role-suggestions" maxLength={160}
          value={targetRole} onChange={(event) => setTargetRole(event.target.value)} placeholder="e.g. Finance Analyst" />
        <datalist id="resume-role-suggestions">{ROLE_SUGGESTIONS.map((role) => <option value={role} key={role} />)}</datalist>
        <div
          className={`dropzone ${drag ? "drag" : ""}`}
          onClick={() => !loading && inputRef.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}
        >
          <i className="bi bi-cloud-arrow-up fs-1 text-secondary" />
          <p className="mb-1 fw-semibold">{file ? file.name : "Drag and drop your resume here"}</p>
          <p className="text-secondary small mb-0">
            {file ? `${(file.size / 1024).toFixed(0)} KB` : `or click to browse (PDF or DOCX, max ${MAX_MB} MB)`}
          </p>
          <input ref={inputRef} type="file" accept=".pdf,.docx" hidden aria-label="Choose resume file"
            onChange={(e) => pick(e.target.files[0])} />
        </div>

        {error && <div className="alert alert-danger py-2 mt-3 mb-0">{error}</div>}

        <button className="btn btn-brand btn-lg mt-3" disabled={!file || !targetRole.trim() || loading} onClick={analyze}>
          {loading ? (
            <><span className="spinner-border spinner-border-sm me-2" /> Analyzing (10-20 sec)...</>
          ) : "Analyze resume"}
        </button>
      </div>

      <h2 className="h5 fw-bold mb-3">Previous uploads</h2>
      <div className="card-soft">
        {listLoading && <div className="placeholder-glow"><span className="placeholder col-6" /></div>}
        {!listLoading && error && <div className="alert alert-warning mb-0">{error}<button className="btn btn-link" onClick={loadResumes}>Retry</button></div>}
        {!listLoading && resumes.length === 0 && (
          <div className="text-secondary">No resumes yet. Upload your first one above.</div>
        )}
        {resumes.map((r, i) => (
          <div key={r.id} className={`d-flex align-items-center gap-3 py-2 ${i ? "border-top" : ""}`}>
            <i className="bi bi-file-earmark-text fs-4 text-secondary" />
            <div className="flex-grow-1">
              <Link to={`/resume/analysis/${r.id}`} className="auth-link">{r.filename}</Link>
              <div><small className="text-secondary">{fmt(r.uploaded_at)}</small></div>
              <div><small className="text-secondary">{r.target_role}</small></div>
            </div>
            {r.overall_score != null && <span className="badge text-bg-light border">Score {r.overall_score}/100</span>}
            {r.score_improvement != null && <span className={`badge ${r.score_improvement >= 0 ? "text-bg-success" : "text-bg-warning"}`}>{r.score_improvement >= 0 ? "+" : ""}{r.score_improvement} vs prior</span>}
            <button className="btn btn-sm btn-outline-danger" onClick={() => remove(r.id)} aria-label="Delete">
              <i className="bi bi-trash" />
            </button>
          </div>
        ))}
      </div>
    </>
  );
}
