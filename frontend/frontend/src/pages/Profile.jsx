import { useAuth } from "../context/auth-context";

export default function Profile() {
  const { user, logout } = useAuth();

  return (
    <>
      <h1 className="h3 fw-bold mb-4">Profile</h1>

      <div className="card-soft mb-3" style={{ maxWidth: 560 }}>
        <div className="d-flex align-items-center gap-3 mb-4">
          <div className="stat-icon" style={{ width: 64, height: 64, borderRadius: "50%", fontSize: "1.6rem" }}>
            {(user?.name || user?.email || "U")[0].toUpperCase()}
          </div>
          <div>
            <div className="fw-bold fs-5">{user?.name || "User"}</div>
            <div className="text-secondary">{user?.email}</div>
          </div>
        </div>

        <div className="mb-3">
          <label className="form-label fw-medium">Full name</label>
          <input className="form-control" value={user?.name || ""} disabled />
        </div>
        <div className="mb-3">
          <label className="form-label fw-medium">Email</label>
          <input className="form-control" value={user?.email || ""} disabled />
        </div>
        <div className="mb-3">
          <label className="form-label fw-medium">Field</label>
          <input className="form-control" value={user?.field || "Not set"} disabled />
        </div>
        <div className="mb-3">
          <label className="form-label fw-medium">Target role</label>
          <input className="form-control" value={user?.target_role || "Not set"} disabled />
        </div>
        <div className="mb-3">
          <label className="form-label fw-medium">Experience level</label>
          <input className="form-control" value={user?.experience_level || "Not set"} disabled />
        </div>
        <div className="mb-3">
          <label className="form-label fw-medium">Daily study time</label>
          <input className="form-control" value={user?.daily_study_minutes ? `${user.daily_study_minutes} minutes` : "Not set"} disabled />
        </div>
        <small className="text-secondary">Update preparation details through onboarding.</small>
      </div>

      <button className="btn btn-outline-danger" onClick={logout}>
        <i className="bi bi-box-arrow-right me-2" />Log out
      </button>
    </>
  );
}
