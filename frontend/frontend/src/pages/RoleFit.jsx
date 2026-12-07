import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import ScoreRing from "../components/ScoreRing";
import { ROLES, RESOURCES, MOCK_USER_SKILLS } from "../data/mock";

export default function RoleFit() {
  const [roleId, setRoleId] = useState(ROLES[0].id);
  const role = ROLES.find((r) => r.id === roleId);

  const result = useMemo(() => {
    const have = new Set(MOCK_USER_SKILLS.map((s) => s.toLowerCase()));
    const matched = role.required.filter((s) => have.has(s.toLowerCase()));
    const missing = role.required.filter((s) => !have.has(s.toLowerCase()));
    const bonus = role.optional.filter((s) => have.has(s.toLowerCase())).length;
    // required skills ka 85% weight, optional ka 15%
    const percent = Math.round(
      (matched.length / role.required.length) * 85 + (bonus / role.optional.length) * 15
    );
    const toLearn = [...missing, ...role.optional.filter((s) => !have.has(s.toLowerCase()))];
    return { matched, missing, percent, toLearn };
  }, [role]);

  return (
    <>
      <h1 className="h3 fw-bold mb-1">Role fit</h1>
      <p className="text-secondary mb-4">See how your resume matches a target role and what to learn next.</p>

      <div className="card-soft mb-3">
        <label htmlFor="role" className="form-label fw-medium">Target role</label>
        <select
          id="role"
          className="form-select form-select-lg"
          value={roleId}
          onChange={(e) => setRoleId(e.target.value)}
        >
          {ROLES.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        </select>
      </div>

      <div className="row g-3 mb-3">
        <div className="col-md-4">
          <div className="card-soft h-100 d-flex flex-column align-items-center justify-content-center text-center">
            <ScoreRing value={result.percent} />
            <div className="fw-bold mt-3">{result.percent}% match</div>
            <small className="text-secondary">{role.name}</small>
          </div>
        </div>
        <div className="col-md-8">
          <div className="card-soft h-100">
            <h2 className="h6 fw-bold mb-2">
              <i className="bi bi-check-circle-fill text-success me-2" />Skills you have
            </h2>
            <div className="mb-3">
              {result.matched.length ? result.matched.map((s) => (
                <span key={s} className="badge text-bg-success me-2 mb-2">{s}</span>
              )) : <span className="text-secondary">None matched yet.</span>}
            </div>
            <h2 className="h6 fw-bold mb-2">
              <i className="bi bi-x-circle-fill text-danger me-2" />Missing skills
            </h2>
            <div>
              {result.missing.length ? result.missing.map((s) => (
                <span key={s} className="badge text-bg-danger me-2 mb-2">{s}</span>
              )) : <span className="text-success">You have every required skill. 🎉</span>}
            </div>
          </div>
        </div>
      </div>

      <div className="card-soft mb-3">
        <h2 className="h6 fw-bold mb-3"><i className="bi bi-mortarboard-fill text-primary me-2" />Learning resources</h2>
        {result.toLearn.filter((s) => RESOURCES[s]).length === 0 && (
          <p className="text-secondary mb-0">Nothing to learn for this role right now.</p>
        )}
        {result.toLearn.filter((s) => RESOURCES[s]).map((s, i) => {
          const r = RESOURCES[s];
          return (
            <div key={s} className={`d-flex align-items-center gap-3 py-2 ${i ? "border-top" : ""}`}>
              <span className="badge text-bg-light border">{s}</span>
              <a href={r.url} target="_blank" rel="noreferrer" className="auth-link flex-grow-1">{r.title}</a>
              <small className="text-secondary">{r.type}</small>
            </div>
          );
        })}
      </div>

      <Link to="/interview" className="btn btn-brand">
        <i className="bi bi-mic me-2" />Practice interview for this role
      </Link>
    </>
  );
}