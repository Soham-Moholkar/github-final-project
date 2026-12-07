'use client';

import { useCallback, useEffect, useState } from 'react';
import { ArrowDownToLine, Clock3, GitCompareArrows, Search, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { EvidenceCinema, type EvidenceTrace, type SourceEvidence } from './evidence-cinema';
import { FindingHistory } from './finding-history';

type Entity = { id: string; kind: string; label: string; file?: string; line?: number };
type ScanSummary = { id: string; repository: string; source: string; status: string; created_at: string; commit?: string };
type SavedFinding = { id: string; rule_id: string; title: string; route?: string; severity: string; evidence: SourceEvidence[]; trace?: EvidenceTrace | null };
type Row = { key: string; classification: string; reason: string; baseline?: SavedFinding | null; candidate?: SavedFinding | null; baseline_candidates?: SavedFinding[]; candidate_candidates?: SavedFinding[]; control_observations?: Record<string, {text: string; query: string; file?: string; line?: number}[]> };
type Comparison = { kind: 'comparison'; targets?: {baseline: string; candidate: string}; analysis_versions?: Record<'baseline' | 'candidate', {algorithm_version?: string; studio_schema_version?: number; packages?: Record<string,string>}>; baseline_scan_id: string; candidate_scan_id: string; baseline_commit?: string; candidate_commit?: string; analysis_compatible: boolean; counts: Record<string, number>; rows: Row[]; limitations: string[]; coverage: { baseline: Record<string, number>; candidate: Record<string, number> } };
type Investigation = { kind: 'investigation'; question: string; intent: string; summary: string; conclusion: string; entity?: Entity; entity_choices: Entity[]; steps: string[]; observations: { classification: string; text: string; evidence_ids: string[] }[]; evidence: SourceEvidence[]; findings?: SavedFinding[]; unresolved_conditions: string[]; incomplete?: boolean; model_explanation: { status: string; explanation?: string; evidence_ids?: string[]; message?: string }; comparison?: Comparison; graph?: { nodes: Entity[]; edges: {source: string; target: string; kind: string}[] }; paths: {node_ids: string[]; edges: {source: string; target: string; kind: string}[]}[] };
type Job = { id: string; kind: string; status: string; scan_id: string; created_at?: string; question?: string; error?: string; result?: Investigation | Comparison };
const STARTERS = [
  { intent: 'authorization', label: 'Who can access this?', question: 'Can another user or tenant access these records?' },
  { intent: 'sensitive_writes', label: 'Follow the money', question: 'Which endpoints can change sensitive payment values?' },
  { intent: 'path', label: 'Trace the request', question: 'How does this request reach the database?' },
  { intent: 'changes', label: 'Explain the fix', question: 'What changed after the fix?' },
];
async function api<T>(path: string, init?: RequestInit, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api${path}`, { ...init, signal, headers: { 'Content-Type': 'application/json' } });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || 'Studio request failed.');
  return data as T;
}
function ComparisonView({ comparison }: { comparison: Comparison }) {
  return <div className="studio-comparison"><h3>Security Time Travel</h3><p>Baseline: {comparison.targets?.baseline || comparison.baseline_scan_id} ({comparison.baseline_commit || 'commit unavailable'}) → Candidate: {comparison.targets?.candidate || comparison.candidate_scan_id} ({comparison.candidate_commit || 'commit unavailable'})</p>
    <p className="studio-caveat">{comparison.analysis_compatible ? 'Compatible analysis versions.' : 'Analysis metadata differs or is unavailable. Results remain uncertain.'} Reviewer confirmations stay on their original scans.</p>
    <div className="studio-counts">{Object.entries(comparison.counts).map(([key, count]) => <span key={key}><strong>{count}</strong>{key.replaceAll('_', ' ')}</span>)}</div>
    <details><summary>Coverage differences</summary><div className="comparison-columns">{(['baseline', 'candidate'] as const).map(side => <div key={side}><h4>{side}</h4>{Object.entries(comparison.coverage[side]).map(([name, value]) => <p key={name}>{name.replaceAll('_', ' ')}: {value}</p>)}</div>)}</div></details>
    <details><summary>Analysis versions</summary><div className="comparison-columns">{(['baseline','candidate'] as const).map(side => <div key={side}><h4>{side}</h4><p>INVARIANT {comparison.analysis_versions?.[side]?.algorithm_version || 'not recorded'}; Studio schema {comparison.analysis_versions?.[side]?.studio_schema_version || 'not recorded'}</p>{Object.entries(comparison.analysis_versions?.[side]?.packages || {}).map(([name,version]) => <p key={name}>{name}: {version}</p>)}</div>)}</div></details>
    {comparison.rows.length ? comparison.rows.map(row => <article className="comparison-row" key={row.key}><span className={`studio-badge result-${row.classification}`}>{row.classification.replaceAll('_', ' ')}</span><p>{row.reason}</p>
      <div className="comparison-columns">{(['baseline', 'candidate'] as const).map(side => { const finding = row[side]; const alternatives = row[side === 'baseline' ? 'baseline_candidates' : 'candidate_candidates']; return <div key={side}><h4>{side}</h4>{finding ? <><strong>{finding.rule_id}: {finding.title}</strong><p>{finding.route || 'Source finding'} · {finding.severity}</p>{finding.evidence.map(item => <div className="studio-source" key={item.id}><small>{item.file}:{item.line}</small><pre>{item.snippet}</pre></div>)}</> : <p>{alternatives?.length ? `${alternatives.length} ambiguous candidates; no automatic pairing.` : 'No corresponding candidate in this saved scan.'}</p>}{row.control_observations?.[side]?.map((control,index) => <p className="studio-caveat" key={index}>{control.query} at {control.file}:{control.line}: {control.text} Location/structure only.</p>)}</div>; })}</div>
    </article>) : <p>No candidates were available to compare. Zero findings do not establish security.</p>}
    {comparison.limitations.map(text => <p className="studio-caveat" key={text}>{text}</p>)}
  </div>;
}

export function InvestigationStudio({ scan, scans }: { scan: ScanSummary & {graph?: {nodes: Entity[]}; findings?: SavedFinding[]}; scans: ScanSummary[] }) {
  const [question, setQuestion] = useState(STARTERS[0].question);
  const [intent, setIntent] = useState('authorization');
  const [entity, setEntity] = useState('');
  const [baseline, setBaseline] = useState('');
  const [useModel, setUseModel] = useState(false);
  const [job, setJob] = useState<Job | null>(null);
  const [history, setHistory] = useState<Job[]>([]);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [playFinding, setPlayFinding] = useState<SavedFinding | null>(null);
  const entities = scan.graph?.nodes.filter(node => ['Route', 'Model', 'Source'].includes(node.kind)) || [];
  const busy = submitting || job?.status === 'queued' || job?.status === 'running';
  const loadHistory = useCallback(async (signal?: AbortSignal) => {
    try { setHistory(await api<Job[]>(`/scans/${scan.id}/studio-jobs`, undefined, signal)); }
    catch (failure) { if (!signal?.aborted) setError((failure as Error).message); }
  }, [scan.id]);
  useEffect(() => { const controller = new AbortController(); void loadHistory(controller.signal); return () => controller.abort(); }, [loadHistory]);
  useEffect(() => {
    if (!job || !['queued', 'running'].includes(job.status)) return;
    const controller = new AbortController(); let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try {
        const fresh = await api<Job>(`/${job.kind === 'comparison' ? 'comparisons' : 'investigations'}/${job.id}`, undefined, controller.signal);
        if (controller.signal.aborted) return;
        setJob(fresh);
        if (['queued', 'running'].includes(fresh.status)) timer = setTimeout(poll, 1000);

      } catch (failure) { if (!controller.signal.aborted) { setError((failure as Error).message); timer = setTimeout(poll, 3000); } }
    };
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [job?.id, job?.kind, job?.status, loadHistory]);
  useEffect(() => {
    if (!job || !['completed', 'failed'].includes(job.status)) return;
    const controller = new AbortController();
    void loadHistory(controller.signal);
    return () => controller.abort();
  }, [job?.id, job?.status, loadHistory]);
  async function submit(comparison = false, selectedEntity = entity) {
    setSubmitting(true); setError(''); setPlayFinding(null);
    try {
      const body = comparison ? {baseline_scan_id: baseline, candidate_scan_id: scan.id} : {scan_id: scan.id, question, intent: intent || undefined, entity_id: selectedEntity || undefined, baseline_scan_id: baseline || undefined, use_model: useModel};
      const accepted = await api<Job>(comparison ? '/comparisons' : '/investigations', {method: 'POST', body: JSON.stringify(body)});
      setJob(accepted); void loadHistory();
    } catch (failure) { setError((failure as Error).message); } finally { setSubmitting(false); }
  }
  async function openSaved(saved: Job) {
    setError(''); setPlayFinding(null);
    try { setJob(await api<Job>(`/${saved.kind === 'comparison' ? 'comparisons' : 'investigations'}/${saved.id}`)); } catch (failure) {setError((failure as Error).message);}
  }
  async function download(format: string) {
    if (!job) return;
    try {
      const response = await fetch(`/api/${job.kind === 'comparison' ? 'comparisons' : 'investigations'}/${job.id}/export?format=${format}`);
      if (!response.ok) throw new Error('Result could not be exported.');
      const url = URL.createObjectURL(await response.blob()); const anchor = document.createElement('a'); anchor.href = url; anchor.download = `invaria-${job.kind}-${job.id}.${format === 'json' ? 'json' : 'md'}`; anchor.click(); URL.revokeObjectURL(url);
    } catch (failure) {setError((failure as Error).message);}
  }
  const result = job?.result;
  const investigation = result?.kind === 'investigation' ? result : null;
  return <section className="investigation-studio" aria-label="Investigation Studio">
    <header className="studio-hero"><span className="studio-kicker">INVESTIGATION STUDIO</span><h2>Ask. Follow the evidence. See what changed.</h2><p>Investigate a saved scan without executing its code. Every answer separates observations, candidates and unknowns.</p></header>
    <div className="studio-starters">{STARTERS.map(item => <button type="button" key={item.intent} onClick={() => {setQuestion(item.question); setIntent(item.intent);}} aria-pressed={intent === item.intent}>{item.label}</button>)}</div>
    <form className="studio-form" onSubmit={event => {event.preventDefault(); void submit();}}>
      <label>Security question<textarea value={question} maxLength={1000} onChange={event => {setQuestion(event.target.value); setIntent('');}} required /></label>
      <div className="studio-form-grid"><label>Investigation type<select value={intent} onChange={event => setIntent(event.target.value)}><option value="">Detect from question</option>{STARTERS.map(item => <option key={item.intent} value={item.intent}>{item.label}</option>)}</select></label>
        <label>Route or resource<select value={entity} onChange={event => setEntity(event.target.value)}><option value="">Resolve from question / ask me</option>{entities.map(node => <option key={node.id} value={node.id}>{node.kind}: {node.label}</option>)}</select></label>
        <label>Baseline scan<select value={baseline} onChange={event => setBaseline(event.target.value)}><option value="">Choose a baseline for comparison</option>{scans.filter(item => item.id !== scan.id && item.status === 'completed').map(item => <option key={item.id} value={item.id}>{item.repository} · {new Date(item.created_at).toLocaleString()} · {item.id.slice(0,8)}</option>)}</select></label>
      </div>
      <div className="studio-actions"><label className="studio-checkbox"><input type="checkbox" checked={useModel} onChange={event => setUseModel(event.target.checked)} /> Optional local Gemma explanation</label><Button disabled={busy || !question.trim() || scan.status !== 'completed'} type="submit"><Search size={15} /> Investigate</Button><Button disabled={busy || !baseline || scan.status !== 'completed'} variant="outline" type="button" onClick={() => void submit(true)}><GitCompareArrows size={15} /> Compare scans</Button></div>
    </form>
    {error && <p className="studio-error" role="alert">{error}</p>}
    {busy && <p role="status">{job?.status || 'Submitting'} — queued with the local analysis worker.</p>}
    {job?.status === 'failed' && <p role="alert">{job.error || 'Work was interrupted. Submit a new request.'}</p>}
    {job?.status === 'completed' && result && <section className="studio-result" aria-label="Studio result"><div className="studio-section-heading"><h3>{investigation ? 'Investigation result' : 'Saved scan comparison'}</h3><div><Button size="sm" variant="outline" onClick={() => void download('json')}><ArrowDownToLine size={13} /> JSON</Button><Button size="sm" variant="outline" onClick={() => void download('markdown')}>Markdown</Button></div></div>
      {investigation && <><span className={`studio-badge result-${investigation.conclusion}`}>{investigation.conclusion.replaceAll('_',' ')}</span><h4>{investigation.question}</h4><p>{investigation.summary}</p>{investigation.incomplete && <p role="status">Traversal coverage is incomplete.</p>}
        {investigation.entity_choices.length > 0 && <div className="studio-choices"><h4>Select what you mean</h4>{investigation.entity_choices.map(choice => <Button key={choice.id} variant="outline" disabled={busy} onClick={() => {setEntity(choice.id); void submit(false, choice.id);}}>{choice.kind}: {choice.label}</Button>)}</div>}
        {investigation.steps.length > 0 && <ol className="studio-investigation-steps">{investigation.steps.map((text, index) => <li key={index}>{text}</li>)}</ol>}
        {investigation.observations.map((item, index) => <article className="studio-observation" key={index}><span className="studio-kicker">{item.classification.replaceAll('_',' ')}</span><p>{item.text}</p>{item.evidence_ids.length > 0 && <small>Evidence: {item.evidence_ids.join(', ')}</small>}</article>)}
        {investigation.findings?.map(finding => <button className="studio-finding" key={finding.id} type="button" onClick={() => setPlayFinding(finding)}><span>{finding.rule_id} · {finding.route || 'Source finding'}</span><strong>{finding.title}</strong><span><PlayIcon /> Play evidence path</span></button>)}
        {investigation.paths.length > 0 && <details><summary>Extracted structural paths</summary>{investigation.paths.map((path, index) => <div key={index}><p>{path.node_ids.map(id => investigation.graph?.nodes.find(node => node.id === id)?.label || id).join(' → ')}</p><p className="studio-caveat">Structure only; this is not an observed execution.</p></div>)}</details>}
        {playFinding && <EvidenceCinema key={playFinding.id} trace={playFinding.trace} evidence={playFinding.evidence} />}
        {!investigation.findings?.length && investigation.paths.length > 0 && <EvidenceCinema key={job.id} evidence={investigation.evidence} trace={{schema_version: 1, incomplete: Boolean(investigation.incomplete), interpretation: 'Saved extracted graph structure. No runtime execution or security guarantee is established.', paths: investigation.paths.map(path => ({edges: path.edges, steps: path.node_ids.map((id, index) => {const node = investigation.graph?.nodes.find(item => item.id === id); return {node_id: id, label: node?.label || id, kind: node?.kind || 'Structure', file: node?.file, line: node?.line, evidence_ids: [], relationship: index ? path.edges[index-1].kind : 'ENTRY', classification: 'extracted-structure'};})}))}} />}
        {investigation.model_explanation.status !== 'not-requested' && <aside className="studio-model"><h4><Sparkles size={15} /> Local model commentary</h4><p>{investigation.model_explanation.explanation || investigation.model_explanation.message}</p><small>{investigation.model_explanation.status}. Advisory; it cannot change the deterministic conclusion.</small></aside>}
        <details><summary>Unresolved conditions</summary>{investigation.unresolved_conditions.map((text,index) => <p key={index}>{text}</p>)}</details>
        {investigation.comparison && <ComparisonView comparison={investigation.comparison} />}
      </>}
      {result.kind === 'comparison' && <ComparisonView comparison={result} />}
    </section>}
    {scan.status === 'completed' && <FindingHistory key={scan.id} scanId={scan.id} source={scan.source} />}
    {history.length > 0 && <details className="studio-history"><summary><Clock3 size={15} /> Saved Studio work for this scan</summary>{history.map(saved => <button key={saved.id} type="button" onClick={() => void openSaved(saved)} disabled={busy}><span>{saved.kind} · {saved.status}</span><strong>{saved.question || 'Scan comparison'}</strong><small>{saved.created_at ? new Date(saved.created_at).toLocaleString() : saved.id}</small></button>)}</details>}
  </section>;
}
function PlayIcon() { return <span aria-hidden="true">▷</span>; }
