import { useState } from "react";
import { Link, Navigate, NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/auth-context";

const NAV = [
  { to: "/today", icon: "bi-sun", label: "Today" },
  { to: "/roadmap", icon: "bi-calendar2-week", label: "Roadmap" },
  { to: "/dashboard", icon: "bi-grid", label: "Dashboard" },
  { to: "/resume", icon: "bi-file-earmark-text", label: "Resume" },
  { to: "/market", icon: "bi-graph-up-arrow", label: "Job market" },
  { to: "/role-fit", icon: "bi-bullseye", label: "Role Fit" },
  { to: "/interview", icon: "bi-mic", label: "Interview" },
  { to: "/coding", icon: "bi-code-slash", label: "Coding round", itOnly: true },
  { to: "/profile", icon: "bi-person", label: "Profile" },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const isITRole = /software|developer|programmer|devops|data engineer|data analyst|data scientist|analytics engineer|qa engineer|qa tester|qa automation|quality assurance|test automation|machine learning|web developer|it support/i.test(user?.target_role || "");
  const close = () => setOpen(false);

  if (user?.onboarding_completed === false && location.pathname !== "/onboarding") {
    return <Navigate to="/onboarding" replace />;
  }

  return (
    <div className="app-shell">
      {open && <div className="sidebar-backdrop" onClick={close} />}

      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand"><i className="bi bi-stars" /> AI-KLARITY</div>

        <nav className="flex-grow-1">
          {NAV.filter((item) => !item.itOnly || isITRole).map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              onClick={close}
              className={({ isActive }) => `nav-link-item ${isActive ? "active" : ""}`}
            >
              <i className={`bi ${n.icon}`} /> {n.label}
            </NavLink>
          ))}
        </nav>

        <button className="btn btn-outline-secondary w-100" onClick={logout}>
          <i className="bi bi-box-arrow-right me-2" /> Log out
        </button>
      </aside>

      <div className="app-main">
        <header className="topbar">
          <button className="btn d-lg-none" onClick={() => setOpen(true)} aria-label="Open menu">
            <i className="bi bi-list fs-4" />
          </button>
          <div className="ms-auto d-flex align-items-center gap-2">
            <div className="text-end d-none d-sm-block">
              <div className="fw-semibold small">{user?.name || "User"}</div>
              <div className="text-secondary" style={{ fontSize: 12 }}>{user?.email}</div>
            </div>
            <div className="stat-icon" style={{ width: 38, height: 38, borderRadius: "50%" }}>
              {(user?.name || user?.email || "U")[0].toUpperCase()}
            </div>
          </div>
        </header>

        <main className="page">
          <div className="card-soft mb-3 d-flex align-items-center justify-content-between gap-3" aria-label="Next best action">
            <div><div className="small text-secondary">Next best action</div><div className="fw-semibold">{user?.onboarding_completed === false ? "Finish setup to build your preparation plan." : "Continue your next scheduled preparation task."}</div></div>
            <Link className="btn btn-sm btn-outline-primary flex-shrink-0" to={user?.onboarding_completed === false ? "/onboarding" : "/today"}>{user?.onboarding_completed === false ? "Continue setup" : "Open Today"}</Link>
          </div>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
