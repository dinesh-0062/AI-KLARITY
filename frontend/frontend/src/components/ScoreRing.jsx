export default function ScoreRing({ value, suffix = "%" }) {
  return (
    <div className="score-ring" style={{ "--p": value }}>
      <div>{value}{suffix}</div>
    </div>
  );
}