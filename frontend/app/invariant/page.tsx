import type { Metadata } from 'next';
import Link from 'next/link';
import { ArrowUpRight } from 'lucide-react';
import { Cta } from '@/components/site/cta';
import { EditorialHero } from '@/components/site/editorial-hero';

export const metadata: Metadata = {
  title: 'INVARIANT — Invaria',
  description: 'See how INVARIANT uses source evidence to assess potential business risks.',
};

const rules = [
  ['BFL001', 'Sensitive business mutation', 'Flags request-controlled writes to sensitive values or states when relevant server-side controls are missing or unclear.'],
  ['BOLA001', 'Object access boundary', 'Flags a request-controlled object reference reaching a private data operation when the scope constraint is unclear.'],
  ['INJ001', 'Executable data path', 'Flags request-derived data reaching a supported executable operation.'],
  ['SEC001', 'Credential-like source literal', 'Flags a credential-like value committed in source for human review.'],
];

const steps = [
  ['Map the source', 'Resolve supported routes, input, functions, lookups, and writes.'],
  ['Apply the rules', 'Check each candidate against its rule-specific evidence requirements.'],
  ['Gate the candidate', 'Surface candidates whose source evidence meets the required threshold.'],
  ['Show the reasoning', 'Give reviewers the operation, source references, assumptions, and coverage.'],
];

export default function InvariantPage() {
  return (
    <main id="main-content" className="marketing-page">
      <EditorialHero
        title="How INVARIANT checks the evidence."
        description="INVARIANT is Invaria’s rule engine. It connects supported code paths to possible business risks and shows the source evidence behind each candidate."
        image="/images/evidence-detail.webp"
        imageAlt="A close view of a highlighted evidence path across a source graph."
      >
        <Link href="/workspace?lens=technical" className="button editorial-primary">
          Explore technical evidence <ArrowUpRight size={18} />
        </Link>
      </EditorialHero>

      <section className="editorial-container editorial-steps" aria-labelledby="evidence-path">
        <h2 id="evidence-path">When a finding reaches review.</h2>
        <ol>
          {steps.map(([title, description]) => <li key={title}><h3>{title}</h3><p>{description}</p></li>)}
        </ol>
      </section>

      <section className="dark-section rule-editorial" aria-labelledby="rule-title">
        <div className="editorial-container">
          <h2 id="rule-title">Current rule families.</h2>
          <dl>
            {rules.map(([rule, title, description]) => (
              <div key={rule}>
                <dt><code>{rule}</code><h3>{title}</h3></dt>
                <dd>{description}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section className="editorial-container editorial-steps">
        <h2>What reviewers still need to check.</h2>
        <p>Findings describe potential risks in supported source paths. Multi-step operations, race conditions, and cross-service behavior require runtime or manual investigation. Optional AI commentary explains product context, while source evidence determines whether a candidate reaches review.</p>
      </section>
      <div className="editorial-container"><Cta title="Inspect evidence from a real scan." /></div>
    </main>
  );
}
