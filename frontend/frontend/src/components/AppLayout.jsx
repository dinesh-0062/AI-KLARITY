import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const NAV = [
  { to: "/dashboard", icon: "bi-grid", label: "Dashboard" },
  { to: "/resume", icon: "bi-file-earmark-text", label: "Resume" },
  { to: "/role-fit", icon: "bi-bullseye", label: "Role Fit" },
  { to: "/interview", icon: "bi-mic", label: "Interview" },
  { to: "/profile", icon: "bi-person", label: "Profile" },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);

  return (
    <div className="app-shell">
      {open && <div className="sidebar-backdrop" onClick={close} />}

      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand"><i className="bi bi-stars" /> AI-KLARITY</div>

        <nav className="flex-grow-1">
          {NAV.map((n) => (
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
          <Outlet />
        </main>
      </div>
    </div>
  );
}