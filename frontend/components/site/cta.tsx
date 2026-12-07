import Link from 'next/link';
import { ArrowUpRight } from 'lucide-react';

export function Cta({ title }: { title: string }) {
  return (
    <section className="accent-cta">
      <div>
        <h2>{title}</h2>
        <p>Start with a public repository or a built-in test fixture.</p>
      </div>
      <Link href="/workspace" className="button editorial-primary">Open workspace <ArrowUpRight size={18} /></Link>
    </section>
  );
}
