import { useState } from "react";
import { api } from "./api";

type Check = { metric: string; status: string; reason: string; evidence: unknown };
type Result = { case_id: string; status: string; checks: Check[]; latency_ms: number | null; cost_usd: number | null };
type RecordedRun = { case_id: string; answer: string; documents: { document_id: string; text: string; rank: number }[]; citations: { document_id: string; quote: string }[] };
type Report = {
  comparison: { cases: number; regressions: number; transitions: { case_id: string; baseline: string; candidate: string; regressed: boolean }[] };
  decision: { status: string; reason?: string; pass_rate?: number };
  baseline: Result[];
  candidate: Result[];
};

function parseJsonl(text: string) {
  return text.split(/\r?\n/).filter((line) => line.trim()).map((line, index) => {
    try { return JSON.parse(line) as unknown; }
    catch { throw new Error(`Invalid JSON on line ${index + 1}`); }
  });
}

export function KnowledgeLab() {
  const [files, setFiles] = useState<{ cases?: File; baseline?: File; candidate?: File }>({});
  const [report, setReport] = useState<Report | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [recorded, setRecorded] = useState<{ baseline: RecordedRun[]; candidate: RecordedRun[] } | null>(null);
  async function compare() {
    if (!files.cases || !files.baseline || !files.candidate) return;
    setBusy(true); setError(""); setReport(null);
    try {
      const [cases, baseline, candidate] = await Promise.all([files.cases.text(), files.baseline.text(), files.candidate.text()]);
      const baselineRuns = parseJsonl(baseline) as RecordedRun[];
      const candidateRuns = parseJsonl(candidate) as RecordedRun[];
      const result = await api<Report>("/v1/knowledge/compare", { cases: parseJsonl(cases), baseline: baselineRuns, candidate: candidateRuns });
      setRecorded({ baseline: baselineRuns, candidate: candidateRuns });
      setReport(result); setSelected(result.comparison.transitions.find((row) => row.regressed)?.case_id ?? result.comparison.transitions[0]?.case_id ?? null);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not compare these files"); }
    finally { setBusy(false); }
  }
  const baseline = report?.baseline.find((row) => row.case_id === selected);
  const candidate = report?.candidate.find((row) => row.case_id === selected);
  return <div className="knowledge-lab">
    <section className="editor">
      <h2>Compare knowledge assistant versions</h2>
      <p>Upload the same cases and one recorded run per case for each version. AI Eval checks retrieval, citations, abstention, and policy failures.</p>
      {(["cases", "baseline", "candidate"] as const).map((name) => <div key={name}>
        <label htmlFor={`knowledge-${name}`}>{name === "cases" ? "1. Test cases" : name === "baseline" ? "2. Baseline runs" : "3. Candidate runs"} <span>JSONL</span></label>
        <input id={`knowledge-${name}`} type="file" accept=".jsonl,.txt" onChange={(event) => setFiles((current) => ({ ...current, [name]: event.target.files?.[0] }))} />
      </div>)}
      <button className="primary" disabled={busy || !files.cases || !files.baseline || !files.candidate} onClick={() => void compare()}>{busy ? "Comparing…" : "Compare versions"}</button>
      <p className="field-note">Runs stay on this local server. No model calls are made by this comparison.</p>
      {error && <p role="alert" className="error">{error}</p>}
    </section>
    <section className="editor" aria-live="polite">
      {!report ? <><h2>What you’ll see</h2><p>A release decision, each case that regressed, and the checks that explain why.</p></> : <>
        <h2>Decision: {report.decision.status}</h2>
        <p>{report.comparison.cases} cases · {report.comparison.regressions} regressions · candidate pass rate {report.decision.pass_rate === undefined ? "unknown" : `${Math.round(report.decision.pass_rate * 100)}%`}</p>
        {report.decision.reason && <p>{report.decision.reason}</p>}
        <div className="knowledge-cases">{report.comparison.transitions.map((row) => <button key={row.case_id} className={row.case_id === selected ? "active" : ""} onClick={() => setSelected(row.case_id)}>{row.regressed ? "↓ " : "· "}{row.case_id} <small>{row.baseline} → {row.candidate}</small></button>)}</div>
        {selected && <div className="knowledge-detail"><h3>{selected}</h3><div className="knowledge-results">{[["Baseline", baseline, recorded?.baseline.find((run) => run.case_id === selected)], ["Candidate", candidate, recorded?.candidate.find((run) => run.case_id === selected)]].map(([label, result, run]) => <div key={label as string}><h4>{label as string}: {(result as Result)?.status}</h4><p><strong>Answer</strong><br />{(run as RecordedRun)?.answer || "No answer"}</p><h4>Retrieved evidence</h4>{(run as RecordedRun)?.documents.map((doc) => <p key={doc.document_id}><strong>{doc.document_id}</strong> · rank {doc.rank}<br />{doc.text}</p>)}<h4>Citations</h4>{(run as RecordedRun)?.citations.map((citation, index) => <p key={`${citation.document_id}-${index}`}>{citation.document_id}: “{citation.quote}”</p>)}<h4>Checks</h4>{(result as Result)?.checks.map((check, index) => <p key={`${check.metric}-${index}`} className={check.status === "fail" ? "knowledge-fail" : ""}><strong>{check.metric}</strong> · {check.status}<br />{check.reason}</p>)}</div>)}</div></div>}
      </>}
    </section>
  </div>;
}
