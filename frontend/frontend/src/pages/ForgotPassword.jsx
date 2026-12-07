import { useState } from "react";
import { Link } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import { useAuth } from "../context/auth-context";
import { getAuthError } from "../lib/authErrors";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function ForgotPassword() {
  const { resetPassword } = useAuth();
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [sent, setSent] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!EMAIL_RE.test(email.trim())) {
      setError("Enter a valid email address.");
      return;
    }
    setSubmitting(true);
    try {
      await resetPassword(email.trim());
      setSent(true);
    } catch (err) {
      // user-not-found par bhi success dikhate hain, taaki koi email check na kar sake
      if (err?.code === "auth/user-not-found") setSent(true);
      else setError(getAuthError(err) || "");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      title="Reset your password"
      subtitle="Enter your email and we'll send you a reset link."
      footer={
        <Link to="/login" className="auth-link">
          <i className="bi bi-arrow-left me-1" /> Back to login
        </Link>
      }
    >
      {sent ? (
        <div className="alert alert-success" role="alert">
          If an account exists for <strong>{email}</strong>, a password reset link has been
          sent. Please check your inbox (and spam folder).
        </div>
      ) : (
        <form onSubmit={handleSubmit} noValidate>
          {error && <div className="alert alert-danger py-2">{error}</div>}
          <div className="mb-3">
            <label htmlFor="email" className="form-label fw-medium">Email</label>
            <input
              id="email"
              type="email"
              className="form-control form-control-lg"
              placeholder="you@example.com"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={submitting}
            />
          </div>
          <button type="submit" className="btn btn-brand btn-lg w-100" disabled={submitting}>
            {submitting ? (
              <>
                <span className="spinner-border spinner-border-sm me-2" role="status" />
                Sending...
              </>
            ) : (
              "Send reset link"
            )}
          </button>
        </form>
      )}
    </AuthLayout>
  );
}
