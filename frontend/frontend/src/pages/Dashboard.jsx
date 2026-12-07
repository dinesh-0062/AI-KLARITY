import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import StatCard from "../components/StatCard";
import { MOCK_ACTIVITY } from "../data/mock";

const ACTIONS = [
  { to: "/resume", icon: "bi-upload", title: "Upload resume", text: "Get instant feedback and an ATS score." },
  { to: "/role-fit", icon: "bi-bullseye", title: "Check role fit", text: "See how well you match a target role." },
  { to: "/interview", icon: "bi-mic", title: "Start mock interview", text: "Practice role-specific questions." },
];

export default function Dashboard() {
  const { user } = useAuth();
  const firstName = (user?.name || "there").split(" ")[0];

  return (
    <>
      <h1 className="h3 fw-bold mb-1">Welcome back, {firstName} 👋</h1>
      <p className="text-secondary mb-4">Here's your preparation progress.</p>

      <div className="row g-3 mb-4">
        <div className="col-6 col-lg-3"><StatCard icon="bi-file-earmark-text" label="Resume score" value="72/100" /></div>
        <div className="col-6 col-lg-3"><StatCard icon="bi-bullseye" label="Best role fit" value="68%" /></div>
        <div className="col-6 col-lg-3"><StatCard icon="bi-mic" label="Interviews" value="3" /></div>
        <div className="col-6 col-lg-3"><StatCard icon="bi-graph-up" label="Avg. interview" value="7.4/10" /></div>
      </div>

      <h2 className="h5 fw-bold mb-3">Quick actions</h2>
      <div className="row g-3 mb-4">
        {ACTIONS.map((a) => (
          <div className="col-md-4" key={a.to}>
            <Link to={a.to} className="card-soft d-block text-decoration-none text-reset h-100">
              <div className="stat-icon mb-3"><i className={`bi ${a.icon}`} /></div>
              <div className="fw-semibold">{a.title}</div>
              <div className="text-secondary small">{a.text}</div>
            </Link>
          </div>
        ))}
      </div>

      <h2 className="h5 fw-bold mb-3">Recent activity</h2>
      <div className="card-soft">
        {MOCK_ACTIVITY.map((a, i) => (
          <div key={i} className={`d-flex align-items-center gap-3 py-2 ${i ? "border-top" : ""}`}>
            <i className={`bi ${a.icon} text-secondary`} />
            <div className="flex-grow-1">{a.text}</div>
            <small className="text-secondary">{a.time}</small>
          </div>
        ))}
      </div>
      <p className="text-secondary small mt-3">Note: numbers above are sample data until the backend is connected.</p>
    </>
  );
}