'use client';

import { useEffect, useState } from 'react';

const labels = {
  introduced: 'New',
  recurring: 'Recurring',
  persistent: 'Still reported',
  changed: 'Evidence changed',
  no_longer_reported: 'No longer reported',
  unknown: 'Unknown',
};

type Classification = keyof typeof labels;
type Entry = {
  scan_id: string;
  repository: string;
  commit: string | null;
  created_at: string;
  reported: number;
  comparison: {
    baseline_scan_id: string;
    analysis_compatible: boolean;
    incomplete: boolean;
    counts: Record<Classification, number>;
    changes: { key: string; classification: Classification; title: string; rule_id: string; route?: string }[];
    changes_truncated: boolean;
  } | null;
};
type History = { entries: Entry[]; history_truncated: boolean };

export function FindingHistory({ scanId, source }: { scanId: string; source: string }) {
  const [open, setOpen] = useState(false);
  const [history, setHistory] = useState<History>();
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open || history) return;
    const controller = new AbortController();
    fetch(`/api/scans/${encodeURIComponent(scanId)}/finding-history`, { signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error('Finding history could not be loaded.');
        setHistory(await response.json() as History);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError('Finding history could not be loaded. Close and reopen to retry.');
      });
    return () => controller.abort();
  }, [open, history, scanId]);

  return (
    <details className="studio-history finding-timeline" onToggle={event => {
      setOpen(event.currentTarget.open);
      if (event.currentTarget.open) setError('');
    }}>
      <summary>Finding history</summary>
      {error ? <p role="alert">{error}</p> : !history ? <p role="status">Loading finding history…</p> : (
        <>
          <p className="studio-caveat">
            Compares saved scans in scan order. A finding that is no longer reported may still need verification.
          </p>
          {history.entries.length < 2 && (
            <p>{source === 'github' ? 'Scan another commit of this repository to compare findings.' : 'Scan another fixture variant in this family to compare findings.'}</p>
          )}
          <ol>
            {history.entries.map(entry => (
              <li key={entry.scan_id} className="comparison-row">
                <div className="studio-section-heading">
                  <h3>{source === 'github' ? entry.commit?.slice(0, 12) || 'Commit unavailable' : entry.repository}</h3>
                  {entry.scan_id !== scanId && (
                    <a href={`/workspace?scan=${encodeURIComponent(entry.scan_id)}&lens=technical&tab=studio`}>Open scan</a>
                  )}
                </div>
                <p><time dateTime={entry.created_at}>{new Date(entry.created_at).toLocaleString()}</time> · {entry.reported} reported</p>
                {entry.comparison && (
                  <>
                    <div className="studio-counts">
                      {(Object.keys(labels) as Classification[]).map(status => (
                        <span key={status}><strong>{entry.comparison?.counts[status]}</strong>{labels[status]}</span>
                      ))}
                    </div>
                    {(!entry.comparison.analysis_compatible || entry.comparison.incomplete) && (
                      <p className="studio-caveat">Analysis versions or coverage limit what this comparison can establish.</p>
                    )}
                    {entry.comparison.changes.length > 0 && (
                      <ul>
                        {entry.comparison.changes.map(change => (
                          <li key={change.key}>
                            <strong>{labels[change.classification]}</strong> · {change.title}
                            {change.route && <> · <code>{change.route}</code></>}
                          </li>
                        ))}
                      </ul>
                    )}
                    {entry.comparison.changes_truncated && <p className="studio-caveat">Use Compare scans to see all finding changes.</p>}
                  </>
                )}
              </li>
            ))}
          </ol>
          {history.history_truncated && <p className="studio-caveat">Showing the most recent available comparisons for this scan.</p>}
        </>
      )}
    </details>
  );
}
