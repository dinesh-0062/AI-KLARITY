import { useState } from "react";
import { Link } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import PasswordInput from "../components/PasswordInput";
import GoogleButton from "../components/GoogleButton";
import { useAuth } from "../context/auth-context";
import { getAuthError } from "../lib/authErrors";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Login() {
  const { login, loginWithGoogle, syncError } = useAuth();
  const [form, setForm] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const busy = submitting || googleLoading;

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((p) => ({ ...p, [name]: value }));
    if (errors[name]) setErrors((p) => ({ ...p, [name]: "" }));
  };

  const validate = () => {
    const v = {};
    if (!form.email.trim()) v.email = "Email is required.";
    else if (!EMAIL_RE.test(form.email.trim())) v.email = "Enter a valid email address.";
    if (!form.password) v.password = "Password is required.";
    return v;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError("");
    const v = validate();
    setErrors(v);
    if (Object.keys(v).length) return;

    setSubmitting(true);
    try {
      await login(form.email.trim(), form.password);
      // success par PublicRoute khud /dashboard pe bhej dega
    } catch (err) {
      setFormError(getAuthError(err) || "");
    } finally {
      setSubmitting(false);
    }
  };

  const handleGoogle = async () => {
    setFormError("");
    setGoogleLoading(true);
    try {
      await loginWithGoogle();
    } catch (err) {
      setFormError(getAuthError(err) || "");
    } finally {
      setGoogleLoading(false);
    }
  };

  const shownError = formError || syncError;

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Log in to continue your interview preparation."
      footer={
        <span className="text-secondary">
          Don't have an account? <Link to="/signup" className="auth-link">Sign up</Link>
        </span>
      }
    >
      {shownError && (
        <div className="alert alert-danger py-2" role="alert">{shownError}</div>
      )}

      <GoogleButton
        label="Continue with Google"
        onClick={handleGoogle}
        loading={googleLoading}
        disabled={busy}
      />

      <div className="auth-divider">or log in with email</div>

      <form onSubmit={handleSubmit} noValidate>
        <div className="mb-3">
          <label htmlFor="email" className="form-label fw-medium">Email</label>
          <input
            id="email"
            name="email"
            type="email"
            className={`form-control form-control-lg ${errors.email ? "is-invalid" : ""}`}
            placeholder="you@example.com"
            autoComplete="email"
            value={form.email}
            onChange={handleChange}
            disabled={busy}
          />
          {errors.email && <div className="invalid-feedback">{errors.email}</div>}
        </div>

        <PasswordInput
          id="password"
          name="password"
          label="Password"
          placeholder="Enter your password"
          autoComplete="current-password"
          value={form.password}
          onChange={handleChange}
          error={errors.password}
          disabled={busy}
          labelExtra={
            <Link to="/forgot-password" className="auth-link small">Forgot password?</Link>
          }
        />

        <button type="submit" className="btn btn-brand btn-lg w-100 mt-2" disabled={busy}>
          {submitting ? (
            <>
              <span className="spinner-border spinner-border-sm me-2" role="status" />
              Logging in...
            </>
          ) : (
            "Log in"
          )}
        </button>
      </form>
    </AuthLayout>
  );
}
