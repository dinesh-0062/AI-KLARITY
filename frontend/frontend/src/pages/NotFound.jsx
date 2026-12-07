import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="text-center py-5">
      <div className="display-1 fw-bold text-secondary">404</div>
      <p className="text-secondary">This page doesn't exist.</p>
      <Link to="/dashboard" className="btn btn-brand">Go to dashboard</Link>
    </div>
  );
}