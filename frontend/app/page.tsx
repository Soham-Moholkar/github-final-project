import Image from 'next/image';
import Link from 'next/link';
import { ArrowUpRight } from 'lucide-react';
import { Cta } from '@/components/site/cta';
import { LandingHero } from '@/components/site/landing-hero';

const capabilities = [
  ['2', 'Review views'],
  ['2,000', 'Source files per scan'],
  ['10', 'Optional context documents'],
  ['2', 'Report formats'],
];

const workflow = [
  ['Map the operation', 'Follow supported routes from request inputs to lookups and mutations.'],
  ['Check the evidence', 'INVARIANT checks whether the route, operation, and controls support the candidate.'],
  ['Review the impact', 'Use the business view to understand the consequence and the technical view to inspect the source.'],
];

const audiences = [
  ['SaaS teams', 'Review roles, ownership, and tenant boundaries in the routes that access customer data.'],
  ['Commerce and marketplaces', 'Trace changes to prices, inventory, order status, payments, and refunds.'],
  ['Regulated products', 'Give engineering, product, and security reviewers the same record of the evidence.'],
];

export default function LandingPage() {
  return (
    <main id="main-content" className="marketing-page landing-page">
      <LandingHero />

      <section id="finding-example" className="landing-evidence dark-section" aria-labelledby="finding-title">
        <div className="editorial-container landing-evidence-layout">
          <div className="landing-evidence-copy" data-reveal>
            <p className="editorial-label">Example from a bundled fixture</p>
            <h2 id="finding-title">Where a refund amount comes from.</h2>
            <p>A request value reaches a payment update. Invaria flags that path so a reviewer can check which server-side rules control the amount.</p>
            <div className="evidence-readout">
              <span className="readout-rule">BFL001</span>
              <code>PATCH /payments/:id/refund</code>
              <code className="readout-source">routes.ts:4 <mark>req.body.amount</mark></code>
            </div>
            <Link href="/invariant" className="editorial-text-link">Explore INVARIANT <ArrowUpRight size={16} /></Link>
          </div>
          <Image
            src="/images/evidence-detail.webp"
            alt="A highlighted evidence path on a code graph, shown close up on a monitor."
            className="landing-detail-image"
            data-reveal
            width={1448}
            height={1086}
            sizes="(max-width: 800px) 100vw, 58vw"
          />
        </div>
      </section>

      <dl className="editorial-container scan-specs" aria-label="Scan capabilities">
        {capabilities.map(([value, label]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>

      <div className="editorial-container demo-teaser" data-reveal>
        <div><span>Repository walkthrough / TaskForge</span><strong>See an actual scan candidate and the code that changes its review.</strong></div>
        <Link href="/product#taskforge-example" className="editorial-text-link">See the TaskForge example <ArrowUpRight size={16} /></Link>
      </div>

      <section id="workflow" className="editorial-container landing-workflow" aria-labelledby="workflow-title">
        <div data-reveal>
          <h2 id="workflow-title">From a scan to a decision.</h2>
          <p>Business context explains what could be affected. Source evidence gives reviewers a place to start.</p>
          <Link href="/product" className="editorial-text-link">See the product <ArrowUpRight size={16} /></Link>
        </div>
        <ol>
          {workflow.map(([title, description]) => (
            <li key={title} data-reveal>
              <h3>{title}</h3>
              <p>{description}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="audience-editorial" aria-labelledby="audience-title">
        <div className="editorial-container audience-editorial-layout">
          <Image
            src="/images/review-team.webp"
            alt="Two engineers reviewing a highlighted source path on a monitor."
            data-reveal
            width={1448}
            height={1086}
            sizes="(max-width: 800px) 100vw, 50vw"
          />
          <div data-reveal>
            <h2 id="audience-title">Review the rules your product depends on.</h2>
            <dl>
              {audiences.map(([title, description]) => (
                <div key={title}><dt>{title}</dt><dd>{description}</dd></div>
              ))}
            </dl>
            <Link href="/customers" className="editorial-text-link">Find your use case <ArrowUpRight size={16} /></Link>
          </div>
        </div>
      </section>

      <div className="editorial-container">
        <Cta title="Review your first repository." />
      </div>
    </main>
  );
}
