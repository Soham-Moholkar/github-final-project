import type { Metadata } from 'next';
import Link from 'next/link';
import { ArrowUpRight } from 'lucide-react';
import { Cta } from '@/components/site/cta';
import { EditorialHero } from '@/components/site/editorial-hero';
import { TaskforgeExample } from '@/components/site/taskforge-example';

export const metadata: Metadata = {
  title: 'Product — Invaria',
  description: 'Explore the business-risk and technical-evidence views in the Invaria workspace.',
};

const views = [
  {
    title: 'Start with business risk',
    text: 'See the product operation behind each candidate. Optional local Gemma uses code and attached context to explain the possible consequence for a reviewer.',
  },
  {
    title: 'Trace the source',
    text: 'Inspect routes, request inputs, sensitive operations, and data access in the technical evidence view. Review the evidence gate, assumptions, and coverage before reaching a decision.',
  },
  {
    title: 'Record the review',
    text: 'Confirm or dismiss a finding with a note. Compare saved scans as the code changes, then export the report in JSON or Markdown.',
  },
];

export default function ProductPage() {
  return (
    <main id="main-content" className="marketing-page">
      <EditorialHero
        title="One scan, two ways to review."
        description="See the business consequence of a possible finding, then verify the source behind it in the same workspace."
        image="/images/evidence-detail.webp"
        imageAlt="A highlighted source path branches across a code graph on a monitor."
      >
        <Link href="#live-workspace" className="button editorial-primary">
          Try the workspace <ArrowUpRight size={18} />
        </Link>
      </EditorialHero>

      <section className="editorial-container editorial-steps" aria-labelledby="review-workflow">
        <h2 id="review-workflow">How a review works.</h2>
        <ol>
          {views.map(({ title, text }) => (
            <li key={title}>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <TaskforgeExample />

      <section id="live-workspace" className="live-section dark-section">
        <div className="editorial-container">
          <div className="section-heading">
            <h2>Try a repository scan.</h2>
            <p>TaskForge is prefilled as the public GitHub source. Run a new analysis or review the completed scan when one is saved locally.</p>
            <Link href="/workspace?lens=business" className="editorial-text-link">
              Open the full workspace <ArrowUpRight size={16} />
            </Link>
          </div>
          <div className="live-frame">
            <iframe src="/workspace?embed=1&lens=business" title="Live Invaria analysis workspace" loading="lazy" />
          </div>
        </div>
      </section>
      <div className="editorial-container"><Cta title="Start a review." /></div>
    </main>
  );
}
