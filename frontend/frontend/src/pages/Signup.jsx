import { useState } from "react";
import { Link } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import PasswordInput from "../components/PasswordInput";
import GoogleButton from "../components/GoogleButton";
import { useAuth } from "../context/auth-context";
import { getAuthError } from "../lib/authErrors";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const STRENGTH = [
  { label: "Too weak", cls: "bg-danger" },
  { label: "Weak", cls: "bg-danger" },
  { label: "Fair", cls: "bg-warning" },
  { label: "Good", cls: "bg-info" },
  { label: "Strong", cls: "bg-success" },
];

function getStrength(pw) {
  if (!pw) return 0;
  let s = 0;
  if (pw.length >= 8) s++;
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) s++;
  if (/\d/.test(pw)) s++;
  if (/[^A-Za-z0-9]/.test(pw)) s++;
  return s;
}

function PasswordStrength({ password }) {
  if (!password) return null;
  const score = getStrength(password);
  const { label, cls } = STRENGTH[score];
  return (
    <div className="mb-3 mt-n2">
      <div className="strength-bars mb-1">
        {[1, 2, 3, 4].map((i) => (
          <span key={i} className={i <= score ? cls : ""} />
        ))}
      </div>
      <small className="text-secondary">Password strength: {label}</small>
    </div>
  );
}

export default function Signup() {
  const { signup, loginWithGoogle, syncError } = useAuth();
  const [form, setForm] = useState({
    name: "", email: "", password: "", confirm: "", terms: false,
  });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const busy = submitting || googleLoading;

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm((p) => ({ ...p, [name]: type === "checkbox" ? checked : value }));
    if (errors[name]) setErrors((p) => ({ ...p, [name]: "" }));
  };

  const validate = () => {
    const v = {};
    if (form.name.trim().length < 2) v.name = "Please enter your full name.";
    if (!form.email.trim()) v.email = "Email is required.";
    else if (!EMAIL_RE.test(form.email.trim())) v.email = "Enter a valid email address.";
    if (form.password.length < 8) v.password = "Password must be at least 8 characters.";
    else if (!/[A-Za-z]/.test(form.password) || !/\d/.test(form.password))
      v.password = "Use both letters and numbers.";
    if (form.confirm !== form.password) v.confirm = "Passwords do not match.";
    if (!form.terms) v.terms = "You must accept the terms to continue.";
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
      await signup({
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password,
      });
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
      title="Create your account"
      subtitle="Start analyzing your resume and practicing interviews."
      footer={
        <span className="text-secondary">
          Already have an account? <Link to="/login" className="auth-link">Log in</Link>
        </span>
      }
    >
      {shownError && (
        <div className="alert alert-danger py-2" role="alert">{shownError}</div>
      )}

      <GoogleButton
        label="Sign up with Google"
        onClick={handleGoogle}
        loading={googleLoading}
        disabled={busy}
      />

      <div className="auth-divider">or sign up with email</div>

      <form onSubmit={handleSubmit} noValidate>
        <div className="mb-3">
          <label htmlFor="name" className="form-label fw-medium">Full name</label>
          <input
            id="name"
            name="name"
            type="text"
            className={`form-control form-control-lg ${errors.name ? "is-invalid" : ""}`}
            placeholder="Dinesh Jangra"
            autoComplete="name"
            value={form.name}
            onChange={handleChange}
            disabled={busy}
          />
          {errors.name && <div className="invalid-feedback">{errors.name}</div>}
        </div>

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
          placeholder="At least 8 characters"
          autoComplete="new-password"
          value={form.password}
          onChange={handleChange}
          error={errors.password}
          disabled={busy}
        />
        <PasswordStrength password={form.password} />

        <PasswordInput
          id="confirm"
          name="confirm"
          label="Confirm password"
          placeholder="Re-enter your password"
          autoComplete="new-password"
          value={form.confirm}
          onChange={handleChange}
          error={errors.confirm}
          disabled={busy}
        />

        <div className="form-check mb-3">
          <input
            id="terms"
            name="terms"
            type="checkbox"
            className={`form-check-input ${errors.terms ? "is-invalid" : ""}`}
            checked={form.terms}
            onChange={handleChange}
            disabled={busy}
          />
          <label htmlFor="terms" className="form-check-label small">
            I agree to the <a href="#" className="auth-link">Terms of Service</a> and{" "}
            <a href="#" className="auth-link">Privacy Policy</a>
          </label>
          {errors.terms && <div className="invalid-feedback">{errors.terms}</div>}
        </div>

        <button type="submit" className="btn btn-brand btn-lg w-100" disabled={busy}>
          {submitting ? (
            <>
              <span className="spinner-border spinner-border-sm me-2" role="status" />
              Creating account...
            </>
          ) : (
            "Create account"
          )}
        </button>
      </form>
    </AuthLayout>
  );
}
