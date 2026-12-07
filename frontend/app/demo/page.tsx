import type { Metadata } from 'next';
import Link from 'next/link';
import { ArrowRight, ArrowUpRight } from 'lucide-react';

const commit = 'af1f402849a11cba805c81003cba35e350ca983f';
const source = `https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace/blob/${commit}`;

export const metadata: Metadata = {
  title: 'TaskForge review demo — Invaria',
  description: 'Walk through a real TaskForge scan and see how source evidence changes a security review decision.',
};

const steps = [
  ['01', 'Scan the repository', 'TaskForge is prefilled as the public GitHub source in the workspace. Run analysis with the local model off.'],
  ['02', 'Open the payment lookup', 'Find the BOLA001 candidate for GET /payments/:id and inspect the route, lookup, and assumptions.'],
  ['03', 'Record your decision', 'Check the ownership predicate and authentication middleware, then save a review note.'],
];

export default function DemoPage() {
  return (
    <main id="main-content" className="marketing-page demo-page">
      <section className="demo-hero dark-section" aria-labelledby="demo-title">
        <div className="editorial-container demo-hero-layout">
          <div>
            <p className="editorial-label">Real repository · guided review</p>
            <h1 id="demo-title">A finding is the start of a review.</h1>
            <p className="demo-lead">We scanned TaskForge, a public compute marketplace, and followed one reported candidate back to its source. Here is what a reviewer can establish from the code.</p>
            <div className="demo-actions">
              <Link href="/workspace?lens=technical" className="button editorial-primary">Open the workspace <ArrowUpRight size={18} /></Link>
              <a href="https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace" target="_blank" rel="noopener noreferrer" className="editorial-text-link">View TaskForge <ArrowUpRight size={16} /></a>
            </div>
            <p className="demo-snapshot">Static scan of commit <code>{commit.slice(0, 12)}</code>. Results can change when the repository changes.</p>
          </div>
          <div className="demo-path" aria-label="Example source path">
            <span className="demo-path-label">Review path / BOLA001</span>
            <div><span>01</span><strong>Request</strong><code>GET /api/v1/wallet/payments/:id</code></div>
            <div><span>02</span><strong>Lookup</strong><code>payment.findFirst(...)</code></div>
            <div><span>03</span><strong>Scope</strong><code>userId: req.user.sub</code></div>
            <div className="demo-path-end"><span>04</span><strong>Decision</strong><span>Review the control</span></div>
          </div>
        </div>
      </section>

      <section className="editorial-container demo-overview" aria-labelledby="demo-overview-title">
        <div>
          <p className="editorial-label">Snapshot facts</p>
          <h2 id="demo-overview-title">The scan mapped the application. A person still makes the call.</h2>
        </div>
        <dl>
          <div><dt>Source files read</dt><dd>134</dd></div>
          <div><dt>Routes resolved</dt><dd>57</dd></div>
          <div><dt>Potential findings</dt><dd>87</dd></div>
        </dl>
        <p className="demo-caveat">These are results from this one snapshot with local model review off and Semgrep unavailable. “Potential finding” is a review queue, not a confirmed vulnerability count. The example below shows why.</p>
      </section>

      <section className="demo-evidence" aria-labelledby="demo-evidence-title">
        <div className="editorial-container demo-evidence-layout">
          <div className="demo-evidence-copy">
            <p className="editorial-label">One candidate · BOLA001</p>
            <h2 id="demo-evidence-title">Look past the alert.</h2>
            <p>Invaria reports a potential object-level authorization issue on TaskForge’s payment detail route. The lookup uses a request-supplied payment ID, so it is worth checking how access is scoped.</p>
            <div className="demo-review-note">
              <span>Source review</span>
              <p>The route calls <code>requireUser</code> and <code>requireRole(&quot;BORROWER&quot;)</code>. Its database lookup requires both the payment ID and <code>userId: req.user.sub</code>. The middleware sets <code>req.user</code> from a verified access token.</p>
              <strong>Likely false positive for this lookup in the scanned commit.</strong>
            </div>
            <p className="demo-limitation">This is a source-level review of one candidate. It does not validate every authorization path or the deployed configuration.</p>
          </div>
          <div className="demo-code-card">
            <div className="demo-code-head"><span>apps/api/src/routes/wallet.js</span><span>101–104</span></div>
            <pre><code>{`101  walletRouter.get("/payments/:id", requireUser, requireRole("BORROWER"), async (req, res, next) => {
102    try {
103      const payment = await req.app.get("prisma").payment.findFirst({
104        where: { id: req.params.id, userId: req.user.sub },`}</code></pre>
            <div className="demo-code-links">
              <a href={`${source}/apps/api/src/routes/wallet.js#L101-L118`} target="_blank" rel="noopener noreferrer">Inspect route <ArrowUpRight size={15} /></a>
              <a href={`${source}/apps/api/src/lib/auth.js#L22-L49`} target="_blank" rel="noopener noreferrer">Inspect middleware <ArrowUpRight size={15} /></a>
            </div>
          </div>
        </div>
      </section>

      <section className="editorial-container demo-followup" aria-labelledby="demo-followup-title">
        <p className="editorial-label">A second path to investigate</p>
        <div>
          <h2 id="demo-followup-title">Follow a wallet credit across functions.</h2>
          <div>
            <p>Another BFL001 candidate follows <code>POST /api/v1/wallet/topup/verify</code> into <code>creditCapturedPayment</code> and a wallet balance update. The route checks a payment signature and compares provider amount and currency with the stored order. Review the transaction and idempotency behavior before deciding whether the candidate is actionable.</p>
            <a href={`${source}/apps/api/src/routes/wallet.js#L210-L273`} target="_blank" rel="noopener noreferrer" className="editorial-text-link">Read the payment path <ArrowUpRight size={16} /></a>
          </div>
        </div>
      </section>

      <section className="demo-run dark-section" aria-labelledby="demo-run-title">
        <div className="editorial-container demo-run-layout">
          <div>
            <p className="editorial-label">Try the same workflow</p>
            <h2 id="demo-run-title">Make the review yourself.</h2>
            <p>The public TaskForge URL is already entered in the workspace. A new scan reads the current default branch, so its results may differ from this pinned example.</p>
            <Link href="/workspace?lens=technical" className="button editorial-primary">Run a TaskForge scan <ArrowRight size={18} /></Link>
          </div>
          <ol>
            {steps.map(([number, title, description]) => (
              <li key={number}><span>{number}</span><div><h3>{title}</h3><p>{description}</p></div></li>
            ))}
          </ol>
        </div>
      </section>
    </main>
  );
}
