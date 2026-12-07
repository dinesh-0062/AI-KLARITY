import { useEffect, useRef, useState } from "react";
import ScoreRing from "../components/ScoreRing";
import { ROLES, QUESTIONS } from "../data/mock";

// MOCK scoring: sirf answer ki length se. Real LLM feedback backend se aayega.
function mockEvaluate(answer) {
  const words = answer.trim().split(/\s+/).filter(Boolean).length;
  const score = Math.min(10, 3 + Math.floor(words / 10));
  const feedback =
    score >= 8 ? "Detailed and well explained."
    : score >= 6 ? "Good answer. Add a concrete example to strengthen it."
    : "Too brief. Explain the concept step by step with an example.";
  return { score, feedback };
}

export default function Interview() {
  const [stage, setStage] = useState("setup"); // setup | session | report
  const [roleId, setRoleId] = useState(ROLES[0].id);
  const [count, setCount] = useState(5);
  const [questions, setQuestions] = useState([]);
  const [index, setIndex] = useState(0);
  const [answer, setAnswer] = useState("");
  const [turns, setTurns] = useState([]);
  const endRef = useRef(null);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [turns, index]);

  const start = () => {
    setQuestions(QUESTIONS[roleId].slice(0, count));
    setIndex(0);
    setTurns([]);
    setAnswer("");
    setStage("session");
  };

  const submit = () => {
    if (!answer.trim()) return;
    const { score, feedback } = mockEvaluate(answer);
    const next = [...turns, { q: questions[index], a: answer.trim(), score, feedback }];
    setTurns(next);
    setAnswer("");
    if (index + 1 >= questions.length) setStage("report");
    else setIndex(index + 1);
  };

  const restart = () => setStage("setup");

  if (stage === "setup") {
    return (
      <>
        <h1 className="h3 fw-bold mb-1">Mock interview</h1>
        <p className="text-secondary mb-4">Practice questions tailored to your target role.</p>
        <div className="card-soft" style={{ maxWidth: 520 }}>
          <label htmlFor="role" className="form-label fw-medium">Role</label>
          <select id="role" className="form-select form-select-lg mb-3" value={roleId}
            onChange={(e) => setRoleId(e.target.value)}>
            {ROLES.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
          </select>

          <label htmlFor="count" className="form-label fw-medium">Number of questions</label>
          <select id="count" className="form-select form-select-lg mb-4" value={count}
            onChange={(e) => setCount(Number(e.target.value))}>
            {[3, 5].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>

          <button className="btn btn-brand btn-lg w-100" onClick={start}>
            <i className="bi bi-play-fill me-1" /> Start interview
          </button>
        </div>
      </>
    );
  }

  if (stage === "session") {
    return (
      <>
        <div className="d-flex justify-content-between align-items-center mb-3">
          <h1 className="h4 fw-bold mb-0">{ROLES.find((r) => r.id === roleId).name} interview</h1>
          <span className="badge text-bg-light border">Question {index + 1} of {questions.length}</span>
        </div>

        <div className="progress mb-3" style={{ height: 6 }}>
          <div className="progress-bar" style={{ width: `${(index / questions.length) * 100}%`, background: "var(--brand)" }} />
        </div>

        <div className="card-soft">
          <div className="chat-box mb-3">
            {turns.map((t, i) => (
              <div key={i}>
                <div className="bubble ai">{t.q}</div>
                <div className="bubble me">{t.a}</div>
              </div>
            ))}
            <div className="bubble ai"><strong>Q{index + 1}.</strong> {questions[index]}</div>
            <div ref={endRef} />
          </div>

          <textarea
            className="form-control mb-3"
            rows={4}
            placeholder="Type your answer here..."
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
          />
          <div className="d-flex justify-content-between">
            <button className="btn btn-outline-secondary" onClick={restart}>End interview</button>
            <button className="btn btn-brand" onClick={submit} disabled={!answer.trim()}>
              {index + 1 >= questions.length ? "Finish" : "Submit answer"}
            </button>
          </div>
        </div>
      </>
    );
  }

  const avg = Math.round((turns.reduce((s, t) => s + t.score, 0) / turns.length) * 10) / 10;

  return (
    <>
      <h1 className="h3 fw-bold mb-1">Interview report</h1>
      <p className="text-secondary mb-4">{ROLES.find((r) => r.id === roleId).name}</p>

      <div className="card-soft d-flex align-items-center gap-4 flex-wrap mb-3">
        <ScoreRing value={Math.round(avg * 10)} />
        <div>
          <div className="fw-bold fs-5">Overall: {avg}/10</div>
          <div className="text-secondary">
            {avg >= 8 ? "Excellent performance." : avg >= 6 ? "Good, with room to improve." : "Keep practicing, focus on detail."}
          </div>
        </div>
        <button className="btn btn-brand ms-md-auto" onClick={restart}>Practice again</button>
      </div>

      {turns.map((t, i) => (
        <div key={i} className="card-soft mb-3">
          <div className="d-flex justify-content-between gap-3">
            <div className="fw-semibold">Q{i + 1}. {t.q}</div>
            <span className="badge text-bg-light border align-self-start">{t.score}/10</span>
          </div>
          <p className="my-2 text-secondary">{t.a}</p>
          <div className="small"><i className="bi bi-chat-square-text text-primary me-1" />{t.feedback}</div>
        </div>
      ))}
      <p className="text-secondary small">Note: scoring here is a placeholder. Real AI feedback comes once the backend is connected.</p>
    </>
  );
}