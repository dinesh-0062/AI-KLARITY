import { useEffect, useRef, useState } from "react";

function analyzeTranscript(text, seconds, pauses, averagePauseMs, volumeSamples) {
  const words = text.trim().split(/\s+/).filter(Boolean);
  const fillers = (text.toLowerCase().match(/\b(?:um+|uh+|erm+|like|you know)\b/g) || []).length;
  const rate = seconds > 0 ? Math.round(words.length * 60 / seconds) : 0;
  const averageVolume = volumeSamples.length ? volumeSamples.reduce((sum, sample) => sum + sample, 0) / volumeSamples.length : 0;
  const variance = volumeSamples.length ? volumeSamples.reduce((sum, sample) => sum + (sample - averageVolume) ** 2, 0) / volumeSamples.length : 0;
  let volumeConsistency = null;
  if (volumeSamples.length > 3) {
    const relativeVariation = Math.sqrt(variance) / Math.max(0.01, averageVolume);
    volumeConsistency = Math.max(0, Math.min(100, Math.round(100 / (1 + relativeVariation))));
  }
  const clarity = Math.max(0, Math.min(10, 7 - Math.min(4, fillers) + (words.length > 8 ? 2 : 0)));
  const confidence = Math.max(0, Math.min(10, 7 - Math.min(4, fillers) - (pauses > Math.max(2, seconds / 8) ? 2 : 0) + (rate >= 90 && rate <= 180 ? 1 : 0)));
  return { metrics: { words_per_minute: rate, filler_count: fillers, pause_count: pauses, average_pause_ms: averagePauseMs, volume_consistency: volumeConsistency, clarity_estimate: clarity, confidence_estimate: confidence, duration_seconds: Math.max(1, Math.round(seconds)) }, volumeConsistency };
}

export default function VoiceAnswer({ question, value, onChange, busy, onSubmit }) {
  const [captureMode, setCaptureMode] = useState("push");
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState("");
  const [retainAudio, setRetainAudio] = useState(false);
  const [retentionDays, setRetentionDays] = useState(7);
  const [capture, setCapture] = useState(null);
  const recognitionRef = useRef(null); const recorderRef = useRef(null); const streamRef = useRef(null);
  const contextRef = useRef(null); const rafRef = useRef(null); const chunksRef = useRef([]); const startedRef = useRef(0);
  const pauseRef = useRef({ count: 0, total: 0, last: 0 }); const volumeRef = useRef([]); const activeRef = useRef(false);
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;

  const release = () => {
    activeRef.current = false;
    try { recognitionRef.current?.stop(); } catch { /* already stopped */ }
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    streamRef.current?.getTracks().forEach((track) => track.stop()); streamRef.current = null;
    contextRef.current?.close(); contextRef.current = null;
  };

  const stop = () => {
    if (!activeRef.current) return;
    setRecording(false); release();
    if (recorderRef.current?.state === "recording") recorderRef.current.stop();
  };

  const start = async () => {
    setError(""); setCapture(null); chunksRef.current = []; volumeRef.current = []; pauseRef.current = { count: 0, total: 0, last: 0 };
    if (!Speech || !navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setError("Voice capture is not supported in this browser. Type your answer below instead."); return;
    }
    activeRef.current = true; setRecording(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); streamRef.current = stream;
      if (!activeRef.current) { stream.getTracks().forEach((track) => track.stop()); return; }
      const mimeType = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find((type) => MediaRecorder.isTypeSupported(type));
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined); recorderRef.current = recorder;
      recorder.onstart = () => { startedRef.current = Date.now(); };
      recorder.ondataavailable = (event) => { if (event.data.size) chunksRef.current.push(event.data); };
      recorder.onstop = () => {
        const seconds = (Date.now() - startedRef.current) / 1000;
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        const analyzed = analyzeTranscript(valueRef.current, seconds, pauseRef.current.count, pauseRef.current.count ? Math.round(pauseRef.current.total / pauseRef.current.count) : 0, volumeRef.current);
        setCapture({ ...analyzed, blob });
      };
      const audioContext = new AudioContext(); contextRef.current = audioContext;
      const analyser = audioContext.createAnalyser(); analyser.fftSize = 512;
      audioContext.createMediaStreamSource(stream).connect(analyser);
      const samples = new Uint8Array(analyser.fftSize);
      const measure = () => { analyser.getByteTimeDomainData(samples); const rms = Math.sqrt(samples.reduce((sum, x) => sum + ((x - 128) / 128) ** 2, 0) / samples.length); volumeRef.current.push(rms); if (activeRef.current) rafRef.current = requestAnimationFrame(measure); };
      const recognition = new Speech(); recognitionRef.current = recognition; recognition.continuous = true; recognition.interimResults = true; recognition.lang = navigator.language || "en-US";
      let transcript = ""; let interim = "";
      recognition.onerror = (event) => { if (event.error === "not-allowed" || event.error === "service-not-allowed") { setError("Microphone permission was denied. You can type your answer below."); stop(); } };
      recognition.onend = () => { if (activeRef.current && captureMode === "handsfree") { try { recognition.start(); } catch { /* browser is already restarting */ } } };
      valueRef.current = "";
      // Keep the transcript reference current for the MediaRecorder stop callback.
      const originalChange = onChange;
      const syncChange = (text) => { valueRef.current = text; originalChange(text); };
      recognition.onresult = (event) => {
        const now = Date.now();
        if (pauseRef.current.last && now - pauseRef.current.last > 700) { pauseRef.current.count += 1; pauseRef.current.total += now - pauseRef.current.last; }
        pauseRef.current.last = now; interim = "";
        for (let i = event.resultIndex; i < event.results.length; i += 1) { if (event.results[i].isFinal) transcript += `${event.results[i][0].transcript} `; else interim += event.results[i][0].transcript; }
        syncChange(`${transcript}${interim}`.trim());
      };
      recorder.start(); measure(); recognition.start();
    } catch {
      setError("Microphone access failed. Allow microphone access or type your answer below."); setRecording(false); release();
    }
  };

  const valueRef = useRef(value);
  useEffect(() => { valueRef.current = value; }, [value]);
  const speakQuestion = () => {
    if (!window.speechSynthesis) { setError("Speech playback is unavailable. Read the question shown above."); return; }
    window.speechSynthesis.cancel(); window.speechSynthesis.speak(new SpeechSynthesisUtterance(question));
  };
  const submit = () => onSubmit(capture ? { metrics: capture.metrics, blob: retainAudio ? capture.blob : null, retainAudio, retentionDays: retainAudio ? retentionDays : null } : null);

  return <div className="card-soft mt-3">
    <div className="d-flex gap-2 flex-wrap mb-3">
      <button type="button" className="btn btn-outline-primary" onClick={speakQuestion}>Read question aloud</button>
      <label className="form-label mb-0 align-self-center" htmlFor="capture-mode">Capture mode</label>
      <select id="capture-mode" className="form-select" style={{ maxWidth: 180 }} value={captureMode} onChange={(e) => setCaptureMode(e.target.value)} disabled={recording}>
        <option value="push">Push to talk</option><option value="handsfree">Hands-free</option>
      </select>
      {captureMode === "push" ? <button type="button" className={`btn ${recording ? "btn-danger" : "btn-brand"}`} onPointerDown={(e) => { e.preventDefault(); if (!recording) start(); }} onPointerUp={stop} onPointerCancel={stop} onPointerLeave={stop} onKeyDown={(e) => { if ((e.key === " " || e.key === "Enter") && !recording) { e.preventDefault(); start(); } }} onKeyUp={(e) => { if (e.key === " " || e.key === "Enter") stop(); }} onBlur={stop} onContextMenu={(e) => e.preventDefault()}>{recording ? "Release to stop" : "Hold to speak"}</button> : <button type="button" className={`btn ${recording ? "btn-danger" : "btn-brand"}`} onClick={recording ? stop : start}>{recording ? "Stop recording" : "Start hands-free"}</button>}
    </div>
    {recording && <p className="text-danger" aria-live="polite">● Listening. Your audio is processed in this browser and is not saved unless you opt in below.</p>}
    {error && <div className="alert alert-warning" role="status">{error}</div>}
    <label className="form-label" htmlFor="voice-transcript">Live transcript / answer</label>
    <textarea id="voice-transcript" className="form-control mb-3" rows={5} maxLength={12000} value={value} onChange={(e) => onChange(e.target.value)} placeholder="Your transcript appears here. You can edit it or type an answer." />
    {capture && <div className="alert alert-info">Delivery analysis is an estimate: {capture.metrics.words_per_minute} words/min, {capture.metrics.filler_count} fillers, {capture.metrics.pause_count} pauses. Tone and confidence are not directly measured.</div>}
    <div className="form-check mb-2"><input id="retain-audio" className="form-check-input" type="checkbox" checked={retainAudio} onChange={(e) => setRetainAudio(e.target.checked)} /><label className="form-check-label" htmlFor="retain-audio">I consent to retain this audio recording</label></div>
    {retainAudio && <div className="mb-3"><label className="form-label" htmlFor="retention-days">Delete audio after</label><select id="retention-days" className="form-select" style={{ maxWidth: 180 }} value={retentionDays} onChange={(e) => setRetentionDays(Number(e.target.value))}><option value={1}>1 day</option><option value={7}>7 days</option><option value={30}>30 days</option></select><small className="text-secondary">You can delete it sooner from the report.</small></div>}
    <button type="button" className="btn btn-brand" disabled={busy || !value.trim() || recording} onClick={submit}>{busy ? "Saving…" : "Submit voice answer"}</button>
  </div>;
}
