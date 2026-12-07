export default function StatCard({ icon, label, value }) {
  return (
    <div className="card-soft d-flex align-items-center gap-3 h-100">
      <div className="stat-icon"><i className={`bi ${icon}`} /></div>
      <div>
        <div className="text-secondary small">{label}</div>
        <div className="fs-4 fw-bold">{value}</div>
      </div>
    </div>
  );
}