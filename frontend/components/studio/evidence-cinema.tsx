'use client';

import { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, ArrowRight, Pause, Play } from 'lucide-react';
import { Button } from '@/components/ui/button';

export type SourceEvidence = { id: string; file: string; line: number; end_line: number; snippet: string; kind: string };
export type TraceStep = { node_id: string; label: string; kind: string; file?: string; line?: number; evidence_ids: string[]; relationship: string; classification: string };
export type EvidenceTrace = { schema_version: number; incomplete: boolean; interpretation: string; observed_controls?: string[]; paths: { steps: TraceStep[]; edges: { source: string; target: string; kind: string }[] }[] };

export function EvidenceCinema({ trace, evidence, title = 'Attack Path Cinema' }: { trace?: EvidenceTrace | null; evidence: SourceEvidence[]; title?: string }) {
  const [path, setPath] = useState(0);
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(2000);
  const [reducedMotion, setReducedMotion] = useState(false);
  const evidenceById = useMemo(() => new Map(evidence.map(item => [item.id, item])), [evidence]);
  const paths = trace?.paths || [];
  const recorded = paths.length > 0;
  const steps: TraceStep[] = recorded ? paths[path]?.steps || [] : evidence.map(item => ({ node_id: item.id, label: item.kind, kind: 'Evidence', file: item.file, line: item.line, evidence_ids: [item.id], relationship: 'SAVED EXCERPT', classification: 'evidence-only' }));
  const current = steps[step];
  useEffect(() => {
    const query = window.matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => { setReducedMotion(query.matches); if (query.matches) setPlaying(false); };
    update(); query.addEventListener('change', update);
    return () => query.removeEventListener('change', update);
  }, []);
  useEffect(() => {
    if (!playing || reducedMotion) return;
    const timer = window.setInterval(() => {
      setStep(value => value < steps.length - 1 ? value + 1 : value);
    }, speed);
    return () => window.clearInterval(timer);
  }, [playing, speed, steps.length, reducedMotion]);
  useEffect(() => { if (step >= steps.length - 1) setPlaying(false); }, [step, steps.length]);
  const snippets = current?.evidence_ids.map(id => evidenceById.get(id)).filter((item): item is SourceEvidence => Boolean(item)) || [];
  const move = (amount: number) => { setPlaying(false); setStep(value => Math.max(0, Math.min(steps.length - 1, value + amount))); };
  if (!steps.length) return <section className="studio-empty"><h3>{title}</h3><p>No saved evidence or supported path is available. Path reconstruction unavailable.</p></section>;
  return <section className="evidence-cinema" aria-label={title}>
    <div className="studio-section-heading"><div><span className="studio-kicker">STATIC EVIDENCE PLAYBACK</span><h3>{title}</h3></div><span className="studio-badge">{recorded ? 'Extracted structure' : 'Evidence slideshow'}</span></div>
    <p className="studio-caveat">{recorded ? trace?.interpretation : 'Path reconstruction unavailable for this report. These saved excerpts do not establish a connected execution path.'}</p>
    {trace?.incomplete && <p role="status">Path coverage is incomplete; disconnected or unrecorded steps are not filled in.</p>}
    {paths.length > 1 && <label>Supported path <select value={path} onChange={event => { setPath(Number(event.target.value)); setStep(0); setPlaying(false); }}>{paths.map((_, index) => <option key={index} value={index}>Path {index + 1}</option>)}</select></label>}
    <ol className="cinema-track" aria-label="Evidence path steps">{steps.map((item, index) => <li key={`${item.node_id}-${index}`}><button type="button" aria-current={step === index ? 'step' : undefined} onClick={() => { setStep(index); setPlaying(false); }}><small>{index + 1}. {item.kind}</small><strong>{item.label}</strong></button>{index < steps.length - 1 && <ArrowRight size={14} aria-hidden="true" />}</li>)}</ol>
    <div className="cinema-controls">
      <Button size="sm" variant="outline" disabled={step === 0} onClick={() => move(-1)} aria-label="Previous evidence step"><ArrowLeft size={14} /> Previous</Button>
      <Button size="sm" disabled={reducedMotion || steps.length < 2} onClick={() => { if (!playing && step === steps.length - 1) setStep(0); setPlaying(value => !value); }}>{playing ? <Pause size={14} /> : <Play size={14} />}{playing ? 'Pause' : 'Play evidence path'}</Button>
      <Button size="sm" variant="outline" disabled={step >= steps.length - 1} onClick={() => move(1)} aria-label="Next evidence step">Next <ArrowRight size={14} /></Button>
      <label>Speed <select value={speed} onChange={event => setSpeed(Number(event.target.value))}><option value={3500}>Slow</option><option value={2000}>Normal</option><option value={1000}>Fast</option></select></label>
      <span>{step + 1} / {steps.length}</span>
    </div>
    {reducedMotion && <p className="studio-caveat">Reduced motion is enabled. Use the step buttons or keyboard to navigate.</p>}
    {current && <article className="cinema-frame" aria-live={playing ? 'off' : 'polite'}>
      <span className="studio-kicker">{current.relationship} / {current.classification.replaceAll('-', ' ')}</span>
      <h4>{current.label}</h4>
      <p>{current.file ? `${current.file}${current.line ? `:${current.line}` : ''}` : 'A structural resource node; no source excerpt is attached to this step.'}</p>
      {snippets.length ? snippets.map(item => <div className="studio-source" key={item.id}><small>{item.file}:{item.line}-{item.end_line} · {item.id}</small><pre>{item.snippet}</pre></div>) : <p className="studio-caveat">Location/structure only. No excerpt is claimed for this step.</p>}
      <p className="studio-caveat">The highlighted node is a static association. Branch execution and exploitability are unproven.</p>
    </article>}
    {trace?.observed_controls?.length ? <p>Observed control calls: {trace.observed_controls.join(', ')}. Enforcement remains unverified.</p> : null}
  </section>;
}
