'use client';

import { useEffect, useState } from 'react';

type TemplateCatalog = {
  path: string;
  templates: { id: string; title: string; description: string; manifest: unknown }[];
};

export function InvariantTemplates() {
  const [open, setOpen] = useState(false);
  const [catalog, setCatalog] = useState<TemplateCatalog>();
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open || catalog) return;
    const controller = new AbortController();
    fetch('/api/invariant-templates', { signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error('Templates could not be loaded.');
        setCatalog(await response.json() as TemplateCatalog);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError('Templates could not be loaded. Close and reopen to retry.');
      });
    return () => controller.abort();
  }, [open, catalog]);

  return (
    <details className="studio-history invariant-templates" onToggle={event => {
      setOpen(event.currentTarget.open);
      if (event.currentTarget.open) setError('');
    }}>
      <summary>Business-rule templates</summary>
      {error ? <p role="alert">{error}</p> : !catalog ? <p role="status">Loading templates…</p> : (
        <>
          <p>Adapt the route, fields, and control names before saving to <code>{catalog.path}</code>. If a manifest exists, add the new invariant to its list.</p>
          <div className="studio-form-grid">
            {catalog.templates.map(template => (
              <article key={template.id}>
                <h3>{template.title}</h3>
                <p>{template.description}</p>
                <a
                  aria-label={`Download ${template.title} template`}
                  href={`data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(template.manifest, null, 2) + '\n')}`}
                  download="invariants.json"
                >
                  Download JSON
                </a>
              </article>
            ))}
          </div>
        </>
      )}
    </details>
  );
}
