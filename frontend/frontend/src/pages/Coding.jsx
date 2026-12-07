import { useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import api from "../lib/api";
import { useAuth } from "../context/auth-context";

const LANGUAGES = { python: "Python", javascript: "JavaScript", java: "Java", cpp: "C++", sql: "SQL" };
const IT_ROLE = /software|developer|programmer|devops|data engineer|data analyst|data scientist|analytics engineer|qa engineer|qa tester|qa automation|quality assurance|test automation|machine learning|web developer|it support/i;

export default function Coding() {
  const { user } = useAuth();
  const [problems, setProblems] = useState([]); const [problem, setProblem] = useState(null); const [problemId, setProblemId] = useState("");
  const [language, setLanguage] = useState("python"); const [source, setSource] = useState(""); const [answer, setAnswer] = useState("");
  const [hint, setHint] = useState(null); const [hintLevel, setHintLevel] = useState(0); const [solution, setSolution] = useState(null);
  const [result, setResult] = useState(null); const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const eligible = IT_ROLE.test(user?.target_role || "");

  useEffect(() => {
    let active = true;
    api.get("/api/v1/coding/problems").then(({ data }) => { if (active) { setProblems(data); if (data.length) setProblemId(String(data[0].id)); } }).catch((e) => { if (active) setError(e.response?.status === 403 ? "Coding practice is available for IT and software related target roles." : e.response?.data?.detail || "Could not load coding problems."); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!problemId) return undefined;
    let active = true;
    api.get(`/api/v1/coding/problems/${problemId}`).then(({ data }) => { if (active) { setProblem(data); setLanguage(data.supported_languages[0] || "python"); setHint(null); setHintLevel(0); setSolution(null); setResult(null); setError(""); setSource(data.kind === "sql" ? "SELECT d.name AS department, COUNT(e.id) AS employee_count\nFROM departments d LEFT JOIN employees e ON e.department_id = d.id\nGROUP BY d.id, d.name ORDER BY d.name;" : ""); setAnswer(""); } }).catch((e) => { if (active) setError(e.response?.data?.detail || "Could not load this problem."); });
    return () => { active = false; };
  }, [problemId]);

  const act = async (fn) => { setBusy(true); setError(""); try { await fn(); } catch (e) { setError(e.response?.data?.detail || "The request failed. Your saved submissions remain available."); } finally { setBusy(false); } };
  const getHint = () => act(async () => { const next = Math.min(3, hintLevel + 1); const { data } = await api.get(`/api/v1/coding/problems/${problem.id}/hints/${next}`); setHint(data.hint); setHintLevel(next); });
  const execute = (kind) => act(async () => { const endpoint = kind === "run" ? "run" : "submit"; const { data } = await api.post(`/api/v1/coding/problems/${problem.id}/${endpoint}`, { language, source }); setResult(data); setSolution(null); });
  const submitAnswer = () => act(async () => { const { data } = await api.post(`/api/v1/coding/problems/${problem.id}/answer`, { answer }); setResult(data); });
  const revealSolution = () => act(async () => { const { data } = await api.get(`/api/v1/coding/problems/${problem.id}/solution`); setSolution(data); });

  if (!eligible) return <><h1 className="h3 fw-bold">Coding round</h1><div className="alert alert-info">Coding practice appears for IT and software related target roles. Update your target role in your profile to access this section.</div></>;
  const isWritten = problem?.kind === "written";
  return <>
    <h1 className="h3 fw-bold mb-1">Coding round</h1>
    <p className="text-secondary">Problems run in a separate network-disabled sandbox with CPU, memory, and output limits. Mock review is heuristic and requires no AI API key.</p>
    {error && <div className="alert alert-danger" role="alert">{error}</div>}
    {problems.length === 0 && !error && <div className="card-soft text-secondary">Loading problems…</div>}
    {problems.length > 0 && <div className="row g-3">
      <div className="col-lg-4"><section className="card-soft"><label className="form-label" htmlFor="coding-problem">Problem bank</label><select id="coding-problem" className="form-select mb-3" value={problemId} onChange={(e) => setProblemId(e.target.value)}>{problems.map((item) => <option value={item.id} key={item.id}>{item.title} · {item.topic} · {item.difficulty}</option>)}</select>{problem && <><h2 className="h5">{problem.title}</h2><div className="small text-secondary mb-2">{problem.topic} · {problem.difficulty}</div><p>{problem.statement}</p><p className="small"><strong>Constraints:</strong> {problem.constraints}</p>{problem.public_tests.map((test, i) => <div className="border rounded p-2 mb-2 small" key={i}><div><strong>Example {i + 1} input</strong><pre className="mb-1">{test.input}</pre><strong>Output</strong><pre className="mb-0">{test.expected_output}</pre></div></div>)}{hint && <div className="alert alert-info mt-3"><strong>Hint {hintLevel}/3:</strong> {hint}</div>}<button type="button" className="btn btn-sm btn-outline-primary" onClick={getHint} disabled={busy || hintLevel >= 3}>{hintLevel >= 3 ? "All hints shown" : `Show hint ${hintLevel + 1}`}</button></>}</section></div>
      <div className="col-lg-8"><section className="card-soft">
        {problem && (isWritten ? <><label className="form-label" htmlFor="design-answer">Your short answer</label><textarea id="design-answer" className="form-control mb-3" rows={9} maxLength={12000} value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Explain your approach, trade-offs, failure behavior, and tests."/><button type="button" className="btn btn-brand" disabled={busy || !answer.trim()} onClick={submitAnswer}>{busy ? "Saving…" : "Save answer and review"}</button></> : <>
          <div className="d-flex justify-content-between align-items-center mb-2"><label className="form-label mb-0" htmlFor="coding-language">Language</label><select id="coding-language" className="form-select" style={{ maxWidth: 180 }} value={language} onChange={(e) => setLanguage(e.target.value)}>{problem.supported_languages.map((item) => <option key={item} value={item}>{LANGUAGES[item]}</option>)}</select></div>
          <label className="form-label" htmlFor="code-source">Code editor</label><div id="code-source" className="border rounded overflow-hidden mb-3"><Editor height="480px" language={language} theme="vs-dark" value={source} onChange={(value) => setSource(value || "")} options={{ ariaLabel: "Coding solution editor", automaticLayout: true, minimap: { enabled: false }, fontSize: 14, scrollBeyondLastLine: false, wordWrap: "on" }} /></div>
          <div className="d-flex gap-2 flex-wrap"><button type="button" className="btn btn-outline-primary" disabled={busy || !source.trim()} onClick={() => execute("run")}>Run sample tests</button><button type="button" className="btn btn-brand" disabled={busy || !source.trim()} onClick={() => execute("submit")}>Submit hidden tests</button></div>
        </>)}
      </section>
      {result && <section className="card-soft mt-3"><h2 className="h5">{result.status === "accepted" ? "All tests passed" : result.status === "reviewed" ? "Practice review" : `Result: ${result.status.replaceAll("_", " ")}`}</h2><p>{result.passed_count}/{result.total_count} {isWritten ? "rubric concepts matched" : "tests passed"} · runtime {result.runtime_ms == null ? "not available" : `${result.runtime_ms} ms`} · memory {result.memory_mb == null ? "not available" : `${result.memory_mb} MB`}</p>{result.execution_message && <pre className="small text-danger text-wrap">{result.execution_message}</pre>}{result.results?.map((test) => <div className="border rounded p-2 mb-2" key={test.test_index}><strong>Test {test.test_index}{test.hidden ? " (hidden)" : ""}: {test.passed ? "Passed" : "Failed"}</strong>{test.error_type && <div className="small text-danger">{test.error_type.replaceAll("_", " ")}</div>}{!test.hidden && <div className="small"><div>Expected: <code>{test.expected_output}</code></div><div>Actual: <code>{test.actual_output}</code></div></div>}</div>)}<h3 className="h6 mt-3">Mock review</h3><p><strong>Correctness:</strong> {result.review_correctness}</p><p><strong>Complexity:</strong> {result.review_complexity}</p><p><strong>Style:</strong> {result.review_style}</p><p><strong>Edge cases:</strong> {result.review_edge_cases}</p><p><strong>Approach:</strong> {result.review_approach}</p></section>}
      {result && <div className="mt-3"><button type="button" className="btn btn-link" onClick={revealSolution} disabled={busy}>View solution after attempt</button>{solution && <div className="card-soft mt-2"><h2 className="h5">Solution and optimal approach</h2><pre className="text-wrap">{solution.solution}</pre><p className="mb-0">Time: {solution.complexity_time} · Space: {solution.complexity_space}</p></div>}</div>}</div>
    </div>}
  </>;
}
