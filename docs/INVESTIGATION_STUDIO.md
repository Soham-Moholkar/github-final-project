# Investigation Studio

Invaria now connects questions, static evidence playback and saved scan comparison.
The deterministic features work without Gemma. Target application code is never
executed. This is not runtime attack replay or proof of exploitability.

## Demo flow

1. Run **Authorization vulnerable**, then **Authorization fixed** as fresh scans.
   Older reports remain readable, but cannot gain trace/comparison metadata without
   a new scan.
2. Select the vulnerable scan and open **Investigation Studio** in either lens.
   Choose **Who can access this?**, then **Investigate**. Ambiguous questions ask
   you to select an actual route/resource rather than guessing.
3. Open **Play evidence path** on the candidate. Use play/pause, previous/next,
   speed and path selectors. Each highlighted card shows its static relationship,
   available source location and saved excerpt. Structural-only steps say so.
4. Select the fixed scan, choose the vulnerable scan as **Baseline**, and press
   **Compare scans**. The candidate should be **no longer reported**, with the
   recognized identity-scope observation shown at its source location. This does
   not prove that authorization is complete.
5. Use **Explain the fix** to ask about the comparison, and export JSON/Markdown.
   Saved Studio jobs can be reopened from the history beneath the panel.
6. Run **Payment write with unverified control calls** and use **Follow the money**.
   The no-op named call remains enforcement-unverified; BFL001 stays visible.

The workspace accepts `?scan=<id>` and `&tab=studio` for a demo link. Scan history
is still available to choose any saved report. A source request, query and resource
connection represents extracted structure; conditional calls are not guaranteed
to execute. Reduced-motion preferences disable automatic playback and retain
manual keyboard-accessible controls.

## Supported investigations

| Starter | Deterministic operation |
| --- | --- |
| Who can access this? | Retrieve matching authorization candidates and recognized scope observations. |
| Follow the money | List sensitive-write candidates across supported routes or a selected resource. |
| Trace the request | Traverse saved route/function/query/resource or execution-sink edges. |
| Explain the fix | Compare two related completed scans, with coverage and version checks. |

Conclusions are **observed fact**, **candidate requires review**, or **unknown**.
Zero findings never becomes a secure verdict. Questions outside these types get
supported starters. Traversal is limited to eight hops and 5,000 visits, with
bounded path output and explicit incomplete coverage. No free-form SQL, arbitrary
tools, repository execution or model-driven graph mutation is available.

## Playback and matching

New findings carry optional `trace` and `comparison` metadata. Trace associations
are recorded inside the detector, using the particular sensitive operation rather
than another query to the same model. Playback supports alternate recorded paths;
disconnected nodes are never joined. Historical findings fall back to an explicitly
labeled evidence slideshow.

Comparison keys use rule, route, relative file and operation/symbol, excluding
line/byte offsets and credential values. Results distinguish introduced,
persistent, changed, no longer reported and unknown. Duplicate keys remain
ambiguous. Human review state is not part of matching and is never transferred.

New/absent-candidate classifications require compatible algorithm, rule, package
and Studio metadata, evaluated rule coverage, relevant files/resolved routes and
no reported baseline/coverage errors. Removed routes/files or incomplete/legacy
analysis become unknown. Credential comparison uses redacted evidence, so changing
a secret's value does not itself establish a resolved credential problem.

Scope observations cite saved graph locations; a fixed report may have no retained
excerpt for a safe lookup. The UI explicitly distinguishes location/structure
from source excerpts. All reports still have ephemeral source snapshots.

## API and storage

- `POST /api/investigations`: `scan_id`, `question`, optional `intent`, `entity_id`,
  `baseline_scan_id`, and `use_model` (false by default).
- `GET /api/investigations/{id}` and `/export?format=json|markdown`.
- `POST /api/comparisons`: `baseline_scan_id`, `candidate_scan_id`.
- `GET /api/comparisons/{id}` and `/export?format=json|markdown`.
- `GET /api/scans/{id}/studio-jobs`: latest 20 jobs for that scan.
- `GET /api/scans/{id}/finding-history` returns up to eight completed versions
  of the same repository or fixture family, ending at the selected scan. It
  collapses consecutive scans of the same commit or fixture variant. A finding
  recurs when it reappears after a compatible scan stopped reporting it. Coverage
  gaps and incompatible versions are marked unknown.
- `PATCH /api/scans/{id}/findings/{finding_id}` accepts an `assignment` with an
  `assignee`, an optional `due_date` in `YYYY-MM-DD` format, and a `follow_up` of
  `pending`, `in_progress`, or `done`. Supply `expected_review_revision` with
  assignment updates. Assignment-only edits preserve the finding status and
  note. Assignments use the existing instance access model and review audit.
- `GET /api/invariant-templates` returns downloadable version 1 manifests for
  resource ownership, payment approvals, and sensitive state changes. Adapt
  the fields, route, and control names to the repository. Templates express
  intended controls for sensitive writes and use the existing evidence rules.

Both POST endpoints return 202 with job ID/kind/status. They share the existing
bounded queue and worker. A full queue returns 429, unfinished scans 409, and
unrelated comparison targets 422. Comparison targets must be the same canonical
GitHub repository or a recognized paired fixture family. Swapping baseline and
candidate changes comparison direction; it does not change either stored scan.

The additive `studio_jobs` table retains redacted requests/results and links to
source scan IDs. Startup marks interrupted jobs failed; submit a new request to
retry. Existing scan schemas and reviews are preserved. The database was backed
up before this upgrade to `.data/backups/invaria-before-studio.dump`.

Optional Gemma receives only the deterministic investigation bundle and can return
an advisory paraphrase with known evidence IDs. Invalid IDs, unsupported inline
locations/URLs, unavailable inference and malformed output are rejected while the
deterministic answer remains available. Schema/reference validation does not prove
the prose semantically correct. Model commentary cannot alter findings, confidence,
review state or deterministic conclusions.

## Verification

```powershell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m ruff check backend tests scripts/verify_studio.py
npm.cmd --prefix frontend run build
.venv/Scripts/python.exe scripts/verify_studio.py --model
```

The live script creates fresh authorization and business fixtures, exercises
questions, playback metadata, comparison, historical-report uncertainty and both
exports, then saves IDs/results in `artifacts/studio-verification.json` for replay.
The held-out evaluation corpus remains unchanged; passing these functional tests
is not an independent measurement of vulnerability detection accuracy.

Security Courtroom, state-machine simulation, PKT, accounts and automatic patches
remain separate milestones.

## Verified results, 6 December 2026

- Windows and Linux/Docker full suites: 91 passed, 1 opt-in integration test skipped; 2 existing dependency deprecation warnings.
- Isolated PostgreSQL/EmbeddingGemma integration passed separately. Live Studio jobs also exercised the running PostgreSQL stack.
- Production TypeScript/Next.js and Docker builds passed. Ruff and whitespace checks passed.
- Live question, scoped path, business-control, comparison, legacy uncertainty and JSON/Markdown export checks passed through the dashboard proxy.
- Optional Gemma commentary was accepted with known evidence IDs; rejection/fallback is covered by tests.
- Browser checks exercised questions, source-step navigation, comparison, reduced-motion behavior, Markdown download, and phone layout. The final 390 px viewport had 390 px document width and no console errors.
- Restart recovery marks interrupted Studio jobs failed in the isolated recovery test. No durable retry capability is claimed.

Use `artifacts/studio-verification.json` for the latest demonstration scan/job IDs. The feature remains a bounded static investigation workflow; tests do not establish general security accuracy.
