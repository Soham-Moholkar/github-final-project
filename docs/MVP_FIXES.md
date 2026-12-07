# MVP correctness and reliability fixes

Implemented 6 December 2026. This milestone strengthens the existing local,
single-user scanner; it does not add PKT, account isolation, distributed jobs,
general control-flow verification or exploit validation.

## Changed behavior

- INVARIANT 1.1 always retains supported sensitive-write candidates. Repository
  policy is declared intent. Empty control lists are invalid; parsed call names
  are observations, including conditional/dead calls, not proven enforcement.
- Candidate decisions distinguish reported, rejected and deduplicated results.
  Source evidence is verified before optional inference. The final ledger counts
  only reported findings; rule coverage lists bounded units and skipped rules.
- Shared deterministic redaction covers credential assignments (including short
  values), URLs, bearer tokens, private keys and document context. Extraction,
  persistence, model inputs and report exports apply the same policy. This is
  pattern-based protection, not a guarantee of recognizing every secret format.
- Retained document context is redacted and remains separate from source evidence.
  `DELETE /api/scans/{id}/documents` clears document rows/context and generated
  product/business summaries, while retaining findings/reviews. Active scan or
  summary work returns 409. The dashboard provides the deletion action.
- Feedback accepts optional `expected_review_revision`; a stale revision returns
  409. The dashboard refreshes a conflicting review for inspection before another
  save. Older clients without a revision retain serialized last-write behavior.
  Append-only review events record the local actor, before/after values and time.
- PostgreSQL row locks and SQLite immediate transactions protect read/modify/write
  payload changes. The additive `review_events` table is created on startup;
  existing reports remain readable with missing-field defaults.
- A PostgreSQL advisory lock or SQLite database-adjacent OS lock grants exclusive
  API/CLI execution. Second runners fail visibly. Restarted jobs still fail as
  interrupted and require resubmission. Startup removes only orphan UUID-owned
  upload/snapshot directories after acquiring exclusive execution.
- The API and streaming Next.js proxy enforce 27,000,000 actual request bytes and
  a 60-second body deadline. Existing per-document and combined limits remain.
  A declared or streamed oversize request returns 413; a body timeout returns 408.
- The shared subprocess runner limits documents/parser/Semgrep to 45/120/120
  seconds and 8/32/16 MiB stdout, with 64 KiB stderr. Linux uses address-space
  limits. Windows uses Job Objects, with a launch gate so child work cannot start
  before attachment; the job limits aggregate memory and kills descendants.
  Documents use 768 MiB, parser/Semgrep 1 GiB. Isolation setup failure is visible.
- JSON and Markdown include warnings, coverage, decisions, review history, model
  audit and an analysis manifest. Model availability alone does not imply review:
  requested inference with no candidates is `no-candidates`.

## Local upgrade and data cleanup

Stop API/CLI scan runners before maintenance. Keep backups private: they contain
original retained text and are intentionally not redacted. The sanitizer refuses
an existing backup filename, acquires exclusive runtime ownership, saves a logical
backup of the affected tables (including Studio jobs when present), then sanitizes retained fields in one
transaction. Its sidecar records a checksum, version and changed-field count.
It is idempotent, but each invocation needs a new backup filename. It does not
alter previously downloaded exports, external backups or source repositories.

```powershell
.venv/Scripts/python.exe -m invaria.cli sanitize --backup .data/backups/before-sanitize.json
```

For Docker, stop API/web and take a standard PostgreSQL dump as well. The local
upgrade completed with `.data/backups/invaria-before-mvp-fixes.dump`; the logical
backup and audit are also retained in the scan-data volume under
`/app/.data/backups/mvp-fixes-v1.json`. Native SQLite cleanup has its own backup
under `.data/backups/native-mvp-fixes-v1.json`.

Rollback uses the pre-upgrade application and database backup together. Never run
old/new API processes against the same live database. Existing reports retain
their original algorithm versions; no historical finding is silently rescanned.

## Evaluation and verification

`backend/invaria/evaluation.json` is a versioned manifest with six regression and
six frozen hand-authored held-out cases, including an unsupported-framework case.
Labels specify expected rules and rationale instead of inferring correctness from
folder names. Its SHA-256 is included in evaluation output. Changes to labels or
cases create a new baseline; do not tune against a held-out set while continuing
to describe it as untouched. This small corpus is not independently annotated and
does not establish real-world accuracy or calibrated confidence.

```powershell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m ruff check backend tests
npm.cmd --prefix frontend run build
.venv/Scripts/python.exe -m invaria.cli evaluate --split all --output artifacts/evaluation.json
.venv/Scripts/python.exe scripts/smoke.py --model
.venv/Scripts/python.exe scripts/verify_mvp.py
```

`scripts/verify_mvp.py` creates only fixture scans in the running local stack and
checks document redaction/deletion, parallel review conflict, audit exports and
actual streamed upload caps through API and dashboard. It saves
`artifacts/mvp-fix-live-verification.json`. Smoke output is stored separately in
`artifacts/smoke-results.json`.

The opt-in PostgreSQL test uses `INVARIA_TEST_POSTGRES_URL` and must point at an
isolated test database. It checks pgvector retrieval, runtime ownership,
concurrent payload updates and the scan/review/export lifecycle. Never point it
at the application database because its startup recovery intentionally changes
interrupted job statuses.

## Remaining boundaries

The manifest records eligible-source hashes, relevant settings, parser/package and
algorithm/prompt versions, rule hash and available model digest. Full replay is
unavailable because source snapshots are ephemeral. A digest is provenance, not
semantic verification. Redaction is bounded by supported credential patterns.
Source/reference checks, local model commentary and human review are displayed
separately. Production accounts, tenant authorization, durable recovery,
state-machine reasoning and authentic PKT decoding still need separate work.

## Backend hardening follow-up

- Scan admissions are bounded before parsing uploads or reaching GitHub. The API and dashboard cap ordinary request bodies at 64 KiB and keep the existing multipart limit. GitHub replies are bounded by time and size, and downloaded source is checked against commit blob hashes before parsing.
- Optional model requests have a wall-clock deadline and response cap. A separate model-work budget bounds a full scan or business-impact job. Static findings stay available when review is incomplete.
- Deleting document context clears persisted document-derived model commentary and extraction warnings along with document records and product/business summaries. Source evidence and review history remain available. Existing backups and exported copies keep their original contents.
- Parsers receive an allowlist of environment variables and work from private temporary directories. Logical backups use owner-only file permissions on POSIX. Markdown export quotes untrusted prose and encloses source snippets in fences sized for their content.
- For authenticated single-operator operation, see the [private hosted deployment guide](../README.md#private-hosted-deployment). Test the intended ingress and recovery procedure before relying on the service.

## Verified results, 6 December 2026

| Check | Result |
| --- | --- |
| Native Windows full suite | 69 passed, 1 opt-in integration test skipped; 2 dependency deprecation warnings. |
| Linux/Docker full suite | 69 passed, 1 opt-in integration test skipped; the same 2 warnings. |
| Isolated PostgreSQL integration | Passed separately, including live EmbeddingGemma retrieval, exclusive runtime ownership, concurrent changes and HTTP review/export. |
| Ruff and whitespace checks | Passed. The original import-formatting error is corrected. |
| Production frontend and Docker builds | Passed, including the streaming API route. Native build reports the existing external-lockfile warning. |
| Live fixture/model smoke | Six vulnerable/fixed cases passed with Semgrep; a separate Gemma review completed with pgvector and accepted references. |
| Live privacy/review/export checks | Passed on the running PostgreSQL stack; concurrent review returned 200 and 409, context deletion preserved findings/history, and exports excluded synthetic credentials. |
| Actual streamed oversize body | Both port 8001 and the port 3001 dashboard proxy returned 413. Body timeouts/disconnects are covered by focused tests; a 60-second proxy timeout was not separately timed over a live connection. |
| Browser interactions | Inspected source/model/human labels, review-conflict refresh, rule coverage and context deletion. The final dashboard reload had no console errors. Expected HTTP 409 appeared during the deliberate conflict check. |
| Long-text redaction | A 750,000-character noncredential input passes the bounded-cost regression on Windows and Linux. |

Local services remain on dashboard port 3001, API port 8001 and PostgreSQL port
15432. Historical Word/PDF readiness reports describe the earlier review and were
preserved; this implementation note records the subsequent corrections.
