# TaskForge review demo

The example on the site's `/product#taskforge-example` section uses the public [TaskForge compute marketplace](https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace) as a real scan target. The source snapshot was commit `af1f402849a11cba805c81003cba35e350ca983f`. The repository was read as data; its scripts and dependencies were not run.

## Reproduce the scan

Start Invaria using [local development](LOCAL_DEVELOPMENT.md). In the workspace, leave **Public GitHub** selected and run the prefilled TaskForge URL. Leave **Include Gemma evidence review** off to match the reference scan. A later default-branch scan may differ from the pinned result below.

From the command line on macOS/Linux:

```sh
.venv/bin/python -m invaria.cli scan https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace --output artifacts/taskforge.json
```

Use `.venv/Scripts/python.exe` on Windows. The scan is source-only and saves a JSON report. The reference run read 134 supported source files, resolved 57 routes, and reported 87 potential findings. The local model was not requested, and Semgrep was unavailable in this environment. The findings are unreviewed candidates, not 87 confirmed vulnerabilities; the demo investigates one likely false positive.

## Review example: payment lookup

Invaria reported BOLA001 on `GET /payments/:id` (mounted at `/api/v1/wallet`) because the route uses a request-controlled payment ID. The report cited [`wallet.js` lines 101–115](https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace/blob/af1f402849a11cba805c81003cba35e350ca983f/apps/api/src/routes/wallet.js#L101-L115).

Read the route and [`requireUser` middleware](https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace/blob/af1f402849a11cba805c81003cba35e350ca983f/apps/api/src/lib/auth.js#L22-L49). The middleware verifies the access token and sets `req.user`. The route requires a borrower, and its `payment.findFirst` query scopes the payment ID with `userId: req.user.sub`. In this snapshot, that is direct evidence against the specific BOLA hypothesis for this lookup. A reasonable review note is:

> Likely false positive for this lookup: `requireUser` verifies the token, and the payment query includes both the requested ID and `userId: req.user.sub`. This source review does not validate every payment route or deployed configuration.

Record the review in the workspace. Keep the report's source evidence and the human decision distinct. Invaria currently misses this authorization pattern and overreports some TaskForge paths. The severity label is a triage hint, not a validated exploit.

## Follow-up example: wallet credit

BFL001 also traces [`POST /topup/verify`](https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace/blob/af1f402849a11cba805c81003cba35e350ca983f/apps/api/src/routes/wallet.js#L210-L273) into [`creditCapturedPayment`](https://github.com/shashankk-42/taskforge-decentralized-compute-marketplace/blob/af1f402849a11cba805c81003cba35e350ca983f/apps/api/src/services/payments.js#L104-L136) and a wallet balance update. The route checks a payment signature and compares the provider amount and currency against the stored order. Review the transaction, capture state, and idempotency handling before confirming or dismissing the candidate. No exploit was demonstrated by this static scan.
