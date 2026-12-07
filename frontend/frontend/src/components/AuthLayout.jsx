const FEATURES = [
  { icon: "bi-file-earmark-text", title: "Resume analysis", text: "Get instant feedback on what's missing in your resume." },
  { icon: "bi-bullseye", title: "Role fit score", text: "See how well you match your target role, in percent." },
  { icon: "bi-mic", title: "Virtual interviews", text: "Practice role-specific mock interviews with AI." },
];

export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <div className="container-fluid g-0">
      <div className="row g-0 min-vh-100">
        <aside className="col-lg-6 d-none d-lg-flex auth-brand">
          <div className="d-flex align-items-center gap-2 fs-4 fw-bold">
            <i className="bi bi-stars" /> AI-KLARITY
          </div>

          <div>
            <h2 className="display-6 mb-4">
              Prepare smarter.<br />Get hired faster.
            </h2>
            {FEATURES.map((f) => (
              <div className="auth-feature" key={f.title}>
                <i className={`bi ${f.icon}`} />
                <div>
                  <strong>{f.title}</strong>
                  <p>{f.text}</p>
                </div>
              </div>
            ))}
          </div>

          <small className="opacity-75">© {new Date().getFullYear()} AI-KLARITY</small>
        </aside>

        <main className="col-12 col-lg-6 d-flex align-items-center justify-content-center p-4">
          <div className="auth-card w-100">
            <div className="auth-logo d-lg-none mb-4">
              <i className="bi bi-stars" /> AI-KLARITY
            </div>
            <h1 className="h3 fw-bold mb-1">{title}</h1>
            <p className="text-secondary mb-4">{subtitle}</p>
            {children}
            {footer && <div className="text-center mt-4">{footer}</div>}
          </div>
        </main>
      </div>
    </div>
  );
}