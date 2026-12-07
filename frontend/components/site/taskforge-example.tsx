import Link from 'next/link';
import { ArrowUpRight } from 'lucide-react';

const commit = 'af1f402849a11cba805c81003cba35e350ca983f';
const source = `https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace/blob/${commit}`;

export function TaskforgeExample() {
  return <>
    <section id="taskforge-example" className="editorial-container demo-overview" aria-labelledby="taskforge-example-title">
      <p className="editorial-label">Real repository example · TaskForge</p>
      <h2 id="taskforge-example-title">A finding is the start of a review.</h2>
      <p className="taskforge-intro">We scanned a public compute marketplace and followed a reported candidate back to its source. This example shows how the code changes the review decision.</p>
      <p className="taskforge-commit">Static scan of commit <code>{commit.slice(0, 12)}</code>. A new scan of the current branch may differ. <a href="https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace" target="_blank" rel="noopener noreferrer">View repository <ArrowUpRight size={14} /></a></p>
      <dl>
        <div><dt>Source files read</dt><dd>134</dd></div>
        <div><dt>Routes resolved</dt><dd>57</dd></div>
        <div><dt>Potential findings</dt><dd>87</dd></div>
      </dl>
      <p className="demo-caveat">This snapshot had local model review off and Semgrep unavailable. Potential findings are a review queue, not confirmed vulnerabilities. The example below shows why.</p>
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
          <p className="demo-limitation">This source review does not validate every authorization path or the deployed configuration.</p>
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
      <p className="editorial-label">Another path to investigate</p>
      <div>
        <h2 id="demo-followup-title">Follow a wallet credit across functions.</h2>
        <div>
          <p>BFL001 follows <code>POST /api/v1/wallet/topup/verify</code> into <code>creditCapturedPayment</code> and a wallet balance update. The route checks a payment signature and compares provider amount and currency with the stored order. Review the transaction and idempotency behavior before deciding whether the candidate is actionable.</p>
          <a href={`${source}/apps/api/src/routes/wallet.js#L210-L273`} target="_blank" rel="noopener noreferrer" className="editorial-text-link">Read the payment path <ArrowUpRight size={16} /></a>
          <Link href="#live-workspace" className="editorial-text-link">Explore the live scan below <ArrowUpRight size={16} /></Link>
        </div>
      </div>
    </section>
  </>;
}
