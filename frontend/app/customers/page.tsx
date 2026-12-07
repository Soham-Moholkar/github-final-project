import type { Metadata } from 'next';
import Link from 'next/link';
import { ArrowUpRight } from 'lucide-react';
import { Cta } from '@/components/site/cta';
import { EditorialHero } from '@/components/site/editorial-hero';

export const metadata: Metadata = {
  title: 'Customers — Invaria',
  description: 'Explore how product teams use Invaria to review sensitive business operations.',
};

const customerTypes = [
  {
    title: 'AI-built SaaS and internal tools',
    description: 'Trace role checks, ownership rules, and tenant boundaries on the routes that read and change customer data.',
  },
  {
    title: 'E-commerce and marketplaces',
    description: 'Review the product rules that govern discounts, inventory, payouts, order updates, and refunds.',
  },
  {
    title: 'Fintech and payments',
    description: 'Focus a human review on request-controlled changes to payment amounts, account balances, and other sensitive values.',
  },
  {
    title: 'Healthcare and multi-tenant products',
    description: 'Connect a requested record to the route and ownership constraints that determine who can access it.',
  },
];

export default function CustomersPage() {
  return (
    <main id="main-content" className="marketing-page">
      <EditorialHero
        title="Security review for product teams."
        description="Review the business rules that protect customer data, govern money movement, and control important changes to product state."
        image="/images/review-team.webp"
        imageAlt="Two engineers review a highlighted source path together at a workstation."
      >
        <Link href="/workspace?lens=business" className="button editorial-primary">
          Explore the business view <ArrowUpRight size={18} />
        </Link>
      </EditorialHero>
      <section className="editorial-container editorial-steps" aria-labelledby="customer-workflows">
        <h2 id="customer-workflows">What teams can review.</h2>
        <dl>
          {customerTypes.map(({ title, description }) => (
            <div key={title}>
              <dt><h3>{title}</h3></dt>
              <dd>{description}</dd>
            </div>
          ))}
        </dl>
      </section>
      <div className="editorial-container"><Cta title="Review a workflow from your product." /></div>
    </main>
  );
}
