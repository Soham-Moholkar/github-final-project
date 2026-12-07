'use client';

import Link from 'next/link';
import { useState } from 'react';
import { ArrowUpRight, Check, Plus } from 'lucide-react';
import { Cta } from '@/components/site/cta';

const plans = [
  {
    name: 'Free',
    description: 'Run scans and review evidence on your workstation.',
    href: '/workspace?lens=business',
    action: 'Open workspace',
    features: [
      'Public GitHub repository scans',
      'Business-risk and technical-evidence views',
      'INVARIANT findings and coverage',
      'Finding history and local review assignments',
      'JSON and Markdown exports',
    ],
  },
  {
    name: 'Pro',
    description: 'Share security reviews across a team.',
    href: '#comparison',
    action: 'Compare planned features',
    features: ['Shared team workspaces', 'Shared repository history', 'Team review assignments', 'Team reporting'],
  },
  {
    name: 'Enterprise',
    description: 'Manage access and deployment across an organization.',
    href: '#pricing-faq',
    action: 'About enterprise plans',
    features: ['Organization access controls', 'Single sign-on', 'Managed deployment', 'Dedicated support'],
  },
];

const comparison = [
  ['Business risk and technical evidence', 'Included', 'Planned', 'Planned'],
  ['Local AI overview and review', 'Included¹', 'Planned', 'Planned'],
  ['JSON and Markdown exports', 'Included', 'Planned', 'Planned'],
  ['Finding history and assignments', 'Local', 'Shared · planned', 'Shared · planned'],
  ['Shared workspaces', '—', 'Planned', 'Planned'],
  ['SSO and organization controls', '—', '—', 'Planned'],
  ['Managed deployment', '—', '—', 'Planned'],
];

const faqs = [
  ['Can I use Invaria today?', 'Yes. The free local preview includes repository scans, business-risk and technical-evidence views, supported static checks, saved reviews, and exports.'],
  ['What changes with annual billing?', 'The selector previews monthly and annual billing. Paid prices and discounts will be announced when team plans are available.'],
  ['Where does model inference run?', 'Invaria uses your configured Ollama service for optional model inference. It fetches public repository files from GitHub and stores uploaded documents as separate business context.'],
  ['When are Pro and Enterprise available?', 'Both are planned. The current preview is designed for a single operator.'],
  ['How much source does a scan cover?', 'The analysis covers supported JavaScript, TypeScript, and Express patterns. Each report records coverage and assumptions for human review.'],
];

export default function PricingPage() {
  const [annual, setAnnual] = useState(false);
  const interval = annual ? 'Annual' : 'Monthly';

  return (
    <main id="main-content" className="marketing-page">
      <section className="editorial-container pricing-hero">
        <h1>Plans and availability.</h1>
        <p>The local preview is free. Team and organization plans are in development.</p>
        <fieldset className="billing-toggle">
          <legend className="sr-only">Billing period</legend>
          <button type="button" aria-pressed={!annual} onClick={() => setAnnual(false)}>Monthly</button>
          <button type="button" aria-pressed={annual} onClick={() => setAnnual(true)}>Annually</button>
        </fieldset>
        <p className="billing-note" aria-live="polite">{interval} pricing for paid plans is to be announced.</p>
      </section>

      <section className="editorial-container pricing-grid" aria-label="Plans">
        {plans.map(({ name, description, href, action, features }) => {
          const free = name === 'Free';
          return (
            <article key={name} className={free ? 'price-card featured' : 'price-card'}>
              <h2>{name}</h2>
              <p>{description}</p>
              <div className={free ? 'price' : 'price price-word'}>
                {free ? <>$0 <small>/{annual ? 'year' : 'month'}</small></> : 'Planned'}
              </div>
              <Link href={href} className={free ? 'button button-primary' : 'button button-secondary'}>
                {action} <ArrowUpRight size={16} />
              </Link>
              <ul>{features.map(feature => <li key={feature}><Check size={15} aria-hidden="true" />{feature}</li>)}</ul>
            </article>
          );
        })}
      </section>

      <section id="comparison" className="editorial-container comparison-section">
        <h2>Compare plans.</h2>
        <div className="comparison-scroll">
          <table>
            <caption>Current and planned capabilities</caption>
            <thead>
              <tr><th scope="col">Capability</th><th scope="col">Free</th><th scope="col">Pro</th><th scope="col">Enterprise</th></tr>
            </thead>
            <tbody>
              {comparison.map(([feature, ...availability]) => (
                <tr key={feature}><th scope="row">{feature}</th>{availability.map((cell, i) => <td key={i}>{cell}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="table-note">¹ Requires a compatible local Ollama model.</p>
      </section>

      <section className="faq-section dark-section" id="pricing-faq">
        <div className="editorial-container faq-grid">
          <h2>Frequently asked questions.</h2>
          <div>
            {faqs.map(([question, answer]) => (
              <details key={question}><summary>{question}<Plus size={18} aria-hidden="true" /></summary><p>{answer}</p></details>
            ))}
          </div>
        </div>
      </section>
      <div className="editorial-container"><Cta title="Try the free local preview." /></div>
    </main>
  );
}
