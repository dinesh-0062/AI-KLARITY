import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../lib/api";

const MAX_MB = 5;
const ALLOWED_EXT = [".pdf", ".docx"];

export default function Resume() {
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [error, setError] = useState("");
  const [drag, setDrag] = useState(false);
  const [loading, setLoading] = useState(false);
  const [resumes, setResumes] = useState([]);
  const [listLoading, setListLoading] = useState(true);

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
      <p className="text-secondary mb-4">Upload your resume to get feedback, an ATS score and improvement tips.</p>

      <div className="card-soft mb-4">
        <div
          className={`dropzone ${drag ? "drag" : ""}`}
          onClick={() => !loading && inputRef.current.click()}
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}
        >
          <i className="bi bi-cloud-arrow-up fs-1 text-secondary" />
          <p className="mb-1 fw-semibold">{file ? file.name : "Drag and drop your resume here"}</p>
          <p className="text-secondary small mb-0">
            {file ? `${(file.size / 1024).toFixed(0)} KB` : `or click to browse (PDF or DOCX, max ${MAX_MB} MB)`}
          </p>
          <input ref={inputRef} type="file" accept=".pdf,.docx" hidden
            onChange={(e) => pick(e.target.files[0])} />
        </div>

        {error && <div className="alert alert-danger py-2 mt-3 mb-0">{error}</div>}

        <button className="btn btn-brand btn-lg mt-3" disabled={!file || loading} onClick={analyze}>
          {loading ? (
            <><span className="spinner-border spinner-border-sm me-2" /> Analyzing (10-20 sec)...</>
          ) : "Analyze resume"}
        </button>
      </div>

      <h2 className="h5 fw-bold mb-3">Previous uploads</h2>
      <div className="card-soft">
        {listLoading && <div className="text-secondary">Loading...</div>}
        {!listLoading && resumes.length === 0 && (
          <div className="text-secondary">No resumes yet. Upload your first one above.</div>
        )}
        {resumes.map((r, i) => (
          <div key={r.id} className={`d-flex align-items-center gap-3 py-2 ${i ? "border-top" : ""}`}>
            <i className="bi bi-file-earmark-text fs-4 text-secondary" />
            <div className="flex-grow-1">
              <Link to={`/resume/analysis/${r.id}`} className="auth-link">{r.filename}</Link>
              <div><small className="text-secondary">{fmt(r.uploaded_at)}</small></div>
            </div>
            {r.ats_score != null && <span className="badge text-bg-light border">Score {r.ats_score}</span>}
            <button className="btn btn-sm btn-outline-danger" onClick={() => remove(r.id)} aria-label="Delete">
              <i className="bi bi-trash" />
            </button>
          </div>
        ))}
      </div>
    </>
  );
}
