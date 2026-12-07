import { useState } from "react";

export default function PasswordInput({
  id, name, label, value, onChange, error,
  autoComplete, placeholder, disabled, labelExtra,
}) {
  const [show, setShow] = useState(false);

  return (
    <div className="mb-3">
      <div className="d-flex justify-content-between align-items-center">
        <label htmlFor={id} className="form-label fw-medium">{label}</label>
        {labelExtra}
      </div>
      <div className="input-group has-validation">
        <input
          id={id}
          name={name}
          type={show ? "text" : "password"}
          className={`form-control form-control-lg ${error ? "is-invalid" : ""}`}
          value={value}
          onChange={onChange}
          autoComplete={autoComplete}
          placeholder={placeholder}
          disabled={disabled}
        />
        <button
          type="button"
          className="btn btn-outline-secondary"
          onClick={() => setShow((s) => !s)}
          aria-label={show ? "Hide password" : "Show password"}
          tabIndex={-1}
        >
          <i className={`bi ${show ? "bi-eye-slash" : "bi-eye"}`} />
        </button>
        {error && <div className="invalid-feedback">{error}</div>}
      </div>
    </div>
  );
}