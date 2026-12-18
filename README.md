# xbow-perso

Self-hosted, mobile-first orchestration platform for **authorized** bug bounty and security testing.

## Goal

Enter a target, scope, credentials and program rules from a smartphone. xbow-perso converts them into enforceable policy, launches isolated security workers, correlates evidence, requests independent validation, deduplicates findings and produces a professional submission-ready report.

## Core principles

- **Scope first:** no task is executed before policy authorization.
- **Fail closed:** unknown hosts/actions are blocked.
- **Non-destructive by default:** DoS, destructive actions, social engineering and credential attacks are disabled.
- **Independent validation:** discovery and validation are separate stages.
- **Evidence over claims:** findings require reproducible evidence before `confirmed` status.
- **Mobile-first:** responsive PWA/API, with the heavy work executed server-side.
- **Replaceable engines:** Strix, PentAGI and future engines are adapters, not the core.

## Architecture

```text
Smartphone / PWA
      |
      v
FastAPI Control Plane
      |
      +-- Scope & Rules Engine (fail closed)
      +-- Campaign Orchestrator
      +-- Findings / Evidence Store
      +-- Report Generator
      |
      v
Isolated Worker Adapter Layer
      |
      +-- Strix (first integration)
      +-- PentAGI (guarded preview + dedicated lifecycle workers)
      +-- additional scanners/tools (planned)
```

## Current MVP

The first milestone provides:

1. target/campaign creation;
2. allow/deny scope validation;
3. explicit test policy;
4. campaign state machine;
5. Strix command adapter with dry-run by default;
6. independent validation queue;
7. normalized findings;
8. Markdown bug-bounty report generation;
9. responsive smartphone UI;
10. Docker Compose deployment.

## Run

```bash
cp .env.example .env
docker compose up --build
```

Open `http://SERVER_IP:8080` from your phone.

**Android-only operation:** see [`MOBILE_ONLY.md`](MOBILE_ONLY.md) for the smartphone-only VPS workflow and GitHub Actions deployment path. For the recommended AWS EC2 path, see [`AWS_MOBILE_ONLY.md`](AWS_MOBILE_ONLY.md).

### Interface graphique

The graphical interface is the responsive PWA served by the frontend container on port **8080**:

- same machine: `http://localhost:8080`
- phone on the same LAN: `http://<LAN_IP_OF_SERVER>:8080`
- remote VPS/server: expose it behind an HTTPS reverse proxy and open the configured HTTPS origin.

The shipped PWA is the minimal mobile operator flow: API token entry, control-plane health, reviewed HackerOne batch selection/launch, Hack The Box lab training, OpenAPI preview and campaign journal. The full Control Center, attention-center and dashboard views described in later sections are server-side API capabilities and historical design notes, not panels in the current PWA (`frontend/index.html` loads only `simple.js`).

The default configuration uses `DRY_RUN=true`; external testing engines are not launched until you explicitly configure them.

### Preparing a real HackerOne run

For the step-by-step operator checklist, see `FIRST_REAL_HACKERONE_RUN.md`. The minimal PWA surfaces the server-side readiness gates through `GET /api/hackerone/live-readiness`; the complete preflight checklist remains documented in that guide.

Keep the safe defaults until you have selected a specific program and manually reviewed its current policy. The read-only endpoint `GET /api/hackerone/live-readiness` exposes the non-secret gates and the matching PWA readiness status shows their remediation actions.

For the current pinned scanner image, a live Nuclei run requires all of the following server-side conditions:

```bash
XBOW_ENABLE_ACTIVE_SCANS=true
DRY_RUN=false
XBOW_ENABLE_NUCLEI=true
XBOW_NUCLEI_ALLOWED_VERSION=3.11.1
XBOW_SCANNER_ALLOWED_ENGINES=nuclei
XBOW_SCANNER_SANDBOX_PROFILE=restricted-v1
```

The dedicated scanner worker must also be running:

```bash
docker compose --profile scanner up -d --build
```

Do **not** enable those switches merely because the platform is technically ready. In the HackerOne launcher, first load the exact program, review its current scope/policy, explicitly confirm Safe Harbor/authorization, confirm that automated scanning is permitted, enter the exact request-rate ceiling, review account constraints/exclusions, preview the executable rules, and only then launch.

Direct HackerOne submission remains independently gated by `XBOW_ENABLE_HACKERONE_SUBMISSION=true` and is **not required** for a first real scan. The historical report-sync worker is also optional and can be enabled later.

## HackerOne Control Center

The PWA loads HackerOne programs and complete StructuredScope data through the server-side Hacker API client. Discovery is read-only by default. Optional direct report creation is separately gated and remains disabled unless `XBOW_ENABLE_HACKERONE_SUBMISSION=true` is explicitly configured.

Configure HackerOne credentials only on the server:

```bash
XBOW_HACKERONE_API_USERNAME=YOUR_HACKERONE_API_IDENTIFIER
XBOW_HACKERONE_API_TOKEN=YOUR_HACKERONE_API_TOKEN
```

When `XBOW_VAULT_ENABLED=true`, store the same values as vault entries `hackerone_api_username` and `hackerone_api_token` and leave the legacy environment variables unset. Vault mode refuses environment fallback if either vault entry is unavailable.

Safe launch workflow:

1. authenticate to the xbow-perso control plane with `XBOW_API_TOKEN`;
2. select and load a HackerOne program in the Control Center, or keep using the manual StructuredScope importer;
3. review the loaded policy and scope; the UI never infers permission to automate scanning from free-form policy text;
4. explicitly confirm Safe Harbor/authorization, automated scanning permission, the exact program request-rate ceiling and any account/restriction requirements;
5. preview the executable rules;
6. confirm the preview and launch only if the conservative admission gates remain green.

Remote-bound previews carry a deterministic SHA-256 snapshot of the program metadata, complete scope and exclusions. Launch re-fetches HackerOne before campaign creation. If the remote snapshot changed after review, xbow-perso returns `409 stale_hackerone_snapshot` and requires a fresh review. Unsupported or conflicting scope data remains fail-closed.

The HackerOne API timeout defaults to 10 seconds and its bounded response size to 2 MiB; see `.env.example` for `XBOW_HACKERONE_TIMEOUT_SECONDS` and `XBOW_HACKERONE_MAX_RESPONSE_BYTES`.

Direct HackerOne submission is fail-closed: it requires a current human approval of the exact integrity-verified report artifact, a verified remote program binding, exactly one confirmed finding, an explicit UI confirmation, and the server-side `XBOW_ENABLE_HACKERONE_SUBMISSION=true` gate. The approved report bytes are sent as the report body. Ambiguous transport failures are recorded and automatic retry is blocked to avoid duplicate HackerOne reports.


After a successful direct submission, the Control Center can read the remote report with HackerOne's `GET /v1/hackers/reports/{id}` endpoint. The local API exposes only bounded operational fields (remote report ID, program handle, state, and activity/triage/closure timestamps); report content, relationships, attachments, and user data are intentionally omitted. This status lookup is read-only and does not mutate the campaign audit log.


Optional historical synchronization is provided by the separate `hackerone-report-sync-worker` Compose service. It is disabled by default. Enable it with `XBOW_ENABLE_HACKERONE_REPORT_SYNC=true` and start the `hackerone-sync` profile. Each cycle examines only the configured number of recent campaigns, fetches only reports that already have an audited remote HackerOne report ID, and appends a sealed `hackerone_report_status_synced` event only when tracked state/timestamps changed. The default interval is 60 seconds and the default campaign bound is 100.


When HackerOne returns a public `activity-bug-needs-more-info` activity on a submitted report, the sync worker records a bounded `hackerone_needs_more_info_observed` audit event once per activity ID. The Control Center exposes the public request and generates a local deterministic response draft from already-confirmed findings and stored validation context. The draft endpoint is read-only and explicitly reports `send_supported=false`; no HackerOne reply/comment mutation is implemented by this feature.


The same report response is also reduced to an allowlisted public activity feed for `activity-comment`, `activity-bounty-awarded`, `activity-bug-duplicate`, `activity-bug-informative`, and `activity-bug-resolved`. Internal activities, actors, attachments, and unknown activity types are discarded. The worker records each accepted activity ID once as `hackerone_public_activity_observed`; the Control Center renders these together with synchronized report-state changes and NMI requests in a local timeline and compact activity summary.


The HackerOne attention center is a local-only index over recent stored campaigns. It does not query HackerOne when opened. Reports are grouped by current synchronized state into action-required (`needs-more-info` or `retesting`), active (`new`, `pending-program-review`, `triaged`), awaiting-sync, resolved, duplicate, informative, and other closed states. Bounty observations remain badges/metadata rather than replacing the report's current state. The UI refreshes the local index every 15 seconds and can open the corresponding local campaign monitor.


Each attention item also exposes a stable SHA-256 notification cursor derived only from bounded local event identity/timestamp fields. The browser stores only the report key and last-seen cursor under `xbow:hackerone:attention-seen:v1`; it does not persist report bodies, comments, NMI text, bounty details, credentials, or HackerOne user data. The first load establishes a baseline, later cursor changes become unread, and the operator can mark one item or all items as seen. Opening a report also marks its current cursor as seen. If browser storage is unavailable, the UI falls back to in-memory seen state for the current page session.


The attention table can be filtered entirely in the browser without extra API calls: free-text search, seen/unseen state, priority bucket, program handle, exact synchronized report state, bounty presence, and recency windows (24 hours, 7 days, 30 days). It can be sorted by backend priority, newest/oldest observation, program, or state. Global counters remain unfiltered while a separate result count shows how many reports match the current view. On narrow screens the existing responsive filter grid collapses to a single column.


The browser also persists the last attention-filter configuration under `xbow:hackerone:attention-filters:v1` and restores it after dynamic program/state options are rebuilt. This preference state contains only search/filter/sort values. Built-in saved-view shortcuts apply transparent filter combinations for **À traiter**, **Nouveaux aujourd’hui**, **Avec bounty**, **NMI**, and **Non lus**; selecting or editing any field immediately returns to a custom view when it no longer matches a preset. The `today` view uses the browser's local calendar date rather than a rolling 24-hour window.


Bulk actions operate only on the currently filtered/sorted local view. The operator can mark every visible unread item as seen, open the next visible `action-required` report in sequence (wrapping at the end), and export the visible view to JSON or CSV. Export rows intentionally contain only operational summary fields: campaign id/name, program handle, remote report id, current state/bucket, action-required flag, bounty amount/bonus, last observation timestamp, unread flag, and notification kind. NMI/comment text, report bodies, credentials, user data, and internal notification cursors are excluded.


Named custom attention views are stored locally under `xbow:hackerone:attention-custom-views:v1`. The operator can save the current filter/search/sort configuration under a name, re-apply it later, replace an existing view with the same name, or delete it. Custom view names are normalized and capped at 60 characters; at most 20 custom views are retained. Stored custom views contain only validated filter preference fields and never contain report bodies, NMI/comment text, credentials, user data, or notification cursors. Built-in presets remain immutable and separate from user-defined views.

## Target memory and recon graph

xbow-perso now exposes a bounded, read-only cross-campaign memory for the same authorized target through `GET /api/campaigns/{campaign_id}/target-memory`.

The memory aggregates only passive surface observations (`asset`, `endpoint`, `form`, `technology`, `waf`), tracks first/last observation, campaign frequency and source, and computes a deterministic delta against the previous campaign. It is isolated by the primary target host **and** authorization reference so unrelated programs that happen to share infrastructure do not silently share memory.

This layer is advisory only: historical observations never authorize a scan, never bypass scope review and never modify campaign admission. The dashboard renders the current surface and the added/removed delta after a campaign is loaded.

Bound the memory explicitly with:

```bash
XBOW_TARGET_MEMORY_MAX_CAMPAIGNS=50
XBOW_TARGET_MEMORY_MAX_NODES=5000
```

## Recon surface diff intelligence

The target-memory layer also exposes `GET /api/campaigns/{campaign_id}/surface-diff`, a bounded read-only comparison against the previous campaign for the same target + authorization identity.

It classifies added and removed assets, endpoints, forms, technologies and WAF observations, produces a deterministic change score, and highlights newly observed assets/endpoints/forms for operator review. This is advisory only: the diff never expands scope, never authorizes scanning and never influences execution admission.

The dashboard renders the change score and focus set inside **Mémoire de cible** after loading a campaign.

## Diff-prioritized recon

The recon planner can now use the read-only surface diff as a bounded ordering signal. The prioritizer receives only tasks that have already passed normal scope-aware planning and may change **priority/reason only**.

It is explicitly forbidden from creating tasks, rewriting targets, increasing request budgets, changing HTTP methods, or expanding scope. Newly observed endpoints/forms/assets can therefore make an already-authorized recon task run earlier, but they cannot create authority that did not already exist.

The advisory recon-plan endpoint exposes the audit metadata as `diff_priority`; orchestrated campaigns use the same bounded ordering before shared swarm budgets are allocated.

## Historical recon scoring

Diff-prioritized recon also uses bounded historical frequency from Target Memory. Newly observed surface receives a small novelty bonus, while an item that has appeared in many prior campaigns contributes progressively less historical weight.

Historical scoring is intentionally weak relative to the current surface diff: the diff component is capped at +15 priority points, historical novelty at +5, and the combined ordering boost at +20. This still changes **ordering only**. It cannot create tasks, increase request budgets, rewrite targets, change allowed methods, or expand scope.

## Temporal surface profile

The campaign dashboard and API now expose a bounded temporal profile through `GET /api/campaigns/{campaign_id}/surface-temporal`.

For campaigns sharing the same target + authorization identity, xbow classifies observed surface as `stable`, `new`, `returning`, `intermittent`, `disappeared`, or `historical`. It also tracks presence ratio and appearance/disappearance transitions so recurring deployment noise can be distinguished from genuinely new surface.

Only campaigns at or before the selected campaign timestamp are considered, preventing later observations from leaking into historical views. The profile is read-only and has no execution influence: it cannot expand scope, create recon tasks, alter request budgets, or authorize scanning.

## Temporal novelty scoring

The recon prioritizer can now use the temporal surface profile as a weak ordering signal. A surface that has never been observed before receives more attention than a returning or intermittent element that regularly appears and disappears across campaigns.

The temporal component is deliberately bounded: it contributes at most +5 priority points and the combined diff + historical + temporal boost remains capped at +20. Stable, disappeared and historical-only surface contributes no temporal novelty boost.

As with the other recon intelligence layers, this changes ordering only. It cannot create tasks, rewrite targets, increase request budgets, change allowed methods, expand scope, or authorize execution.

## Surface confidence scoring

The API exposes `GET /api/campaigns/{campaign_id}/surface-confidence`, a read-only reliability score for observed surface nodes.

Confidence combines three bounded signals: source diversity, repetition across campaigns, and temporal persistence. Nodes observed by several independent sources and repeatedly across campaigns score higher than one-off observations from a single source. The dashboard shows high/medium/low confidence counts and highlights low-confidence observations that still need corroboration.

This is descriptive only: confidence never changes scope, authorization, task creation, request budgets, or execution admission.

## Confidence-aware recon ordering

The recon prioritizer can now use surface confidence as a **damping signal**. High-confidence observations preserve the full bounded diff/history/temporal ordering boost, while low-confidence observations reduce that boost instead of amplifying uncertain data.

The confidence factor is bounded between 0.5 and 1.0. It never creates additional priority above the existing +20 global cap and cannot create tasks, rewrite targets, change methods, increase request budgets, expand scope, or authorize execution. Missing confidence data is neutral rather than permissive.

## Server-side HackerOne review profiles

A successfully reviewed HackerOne program can now persist its non-secret review profile on the server, keyed by the exact remote snapshot fingerprint. This removes the previous dependency on one browser's localStorage for repeat campaigns.

The persisted profile contains only:
- program handle and exact snapshot SHA-256
- preferred primary URL
- reviewed policy metadata
- explicit request-rate limit
- Safe Harbor / automation confirmations
- test-account constraints and additional restrictions
- reviewer and original review timestamp

It never stores HackerOne API credentials, tokens, the full StructuredScope document, or decrypted vault material.

Profiles are written only when the rules preview is complete, the conservative admission checks pass, the target is inside the reviewed scope, and the user has enabled the "remember" option. The dashboard still keeps a local copy as a fast fallback, but server profiles survive browser cache loss and can be reused across devices.

A changed HackerOne fingerprint never matches an old server profile; the program falls back to first-review mode until the new fingerprint is reviewed.

## HackerOne quick start

The HackerOne launcher includes an express-start profile for repeated bounty work. After a program policy/scope has been reviewed and accepted once, the non-secret review settings can be remembered locally **only for that exact HackerOne snapshot fingerprint**. If HackerOne changes the policy, scope or exclusions, the fingerprint changes and the launcher requires a fresh review instead of silently reusing the old authorization assumptions.

The express flow can restore the reviewer, verified rate limit, policy reference/date, automation/Safe Harbor confirmations, account constraints, notes and preferred primary URL. Compatible exact-domain/URL targets are also offered as browser suggestions. Secret credentials remain server-side in the encrypted vault.

For repeat work, the browser can also remember the last selected HackerOne program, reload it automatically after API authentication, and automatically rerun the read-only rules preview when the exact saved fingerprint is unchanged. Advanced first-review controls collapse automatically for a reused profile. Human confirmation and the final launch remain explicit actions.

## Persistent HackerOne Nuclei profile

Active Nuclei execution can be armed once with the root-only production overlay:

```bash
sudo bash /opt/xbow-perso/scripts/mobile-enable-hackerone-nuclei.sh
```

The repository `.env` intentionally remains on the fail-safe baseline (`DRY_RUN=true`, active scans disabled, Nuclei disabled). The activation script writes a mode-0600 root-only overlay at `/root/xbow-live-scanner.env`, rebuilds the production backend/worker/scanner-worker with the reviewed Nuclei 3.11.1 sandbox profile, verifies backend readiness, scanner capability, Linux sandbox attestation, and the installed Nuclei version.

Normal `mobile-production-update.sh` runs preserve that root-only live profile automatically. This removes repeated global scanner setup between bounty campaigns without weakening campaign admission: every HackerOne campaign must still pass its exact remote fingerprint, scope, policy, Safe Harbor, automation permission, target and rate checks before a scanner job can execute.

The activation refuses to arm while queued/running jobs exist, so dry-run jobs cannot unexpectedly become live jobs. On activation failure it removes the live overlay and restores safe production mode.

Disarm at any time with:

```bash
sudo bash /opt/xbow-perso/scripts/mobile-disable-hackerone-nuclei.sh
```

Direct HackerOne report submission remains disabled by this profile.

## HackerOne disclosed-report learning

The general worker also learns from **publicly disclosed Hacktivity reports**. It fetches two bounded views through the HackerOne Hacker API:

- highest historical disclosed awards (sorted by `-total_awarded_amount`);
- most recently disclosed reports (sorted by `-disclosed_at`).

Only reports with `disclosed:true` are normalized. The persisted learning dataset is deliberately redacted to public report metadata: report id/title/URL, CWE label, severity, votes, disclosed award amount/currency, public generated summary, and program identity. Reporter details, credentials, private reports, full report bodies, scope documents and secrets are not persisted.

The engine deterministically classifies reports into vulnerability families such as access control/IDOR, authentication/session, API/GraphQL, business logic/races, XSS, SSRF/OOB, injection/RCE, cache/proxy, cloud surface, file/path, information disclosure and AI/LLM. It aggregates:

- report and high/critical counts;
- historical public USD award totals/maxima where currency is actually USD;
- per-program historical disclosed-value signals;
- current repo capability gaps and candidate tooling.

This data is **advisory only**. It never authorizes a target, expands scope, turns on a scanner, changes rate limits or enables report submission. Public Hacktivity is an incomplete disclosed subset, so historical award signals are never represented as current bounty promises.

The dashboard can sort the HackerOne catalog by this historical signal and shows the strongest observed vulnerability patterns plus capability gaps.

Configuration:

```bash
XBOW_ENABLE_HACKERONE_INTELLIGENCE=true
XBOW_HACKERONE_INTEL_POLL_SECONDS=21600
XBOW_HACKERONE_INTEL_MAX_PAGES=2
```

The default learns from up to two 100-item pages from each bounded view every six hours.

## HackerOne background catalog monitor

The general worker refreshes the read-only HackerOne researcher-program catalog every 15 minutes by default, even when no dashboard is open. The latest normalized catalog is persisted in SQLite/PostgreSQL and excludes policy text, credentials, tokens and scope details.

The monitor records a catalog fingerprint plus added, removed and metadata-changed program handles. The dashboard consumes the cached catalog on open, highlights newly detected or changed programs, and exposes a manual refresh that performs a fresh upstream read.

This monitor does not authorize testing, fetch executable scope automatically, or start campaigns. Exact program scope/policy snapshots are still fetched and revalidated at launch.

Configuration:

```bash
XBOW_ENABLE_HACKERONE_CATALOG_MONITOR=true
XBOW_HACKERONE_CATALOG_POLL_SECONDS=900
```

The minimum poll interval is 300 seconds.

## Server-reviewed multi-bounty launch

The multi-bounty launcher can submit only the selected HackerOne handles to the backend. The backend then performs the sensitive preparation itself:

1. fetch the current remote snapshot for every selected handle;
2. require an exact server-side reviewed profile for that snapshot SHA-256;
3. rebuild the policy and preferred target from the persisted non-secret profile;
4. preflight every selected program before creating any campaign;
5. run the existing conservative admission and remote-binding checks again while creating the durable batch.

This means the browser no longer needs to reconstruct or send full reviewed policy/scope payloads for repeat batch launches. If one selected program has changed fingerprint or lacks an exact server profile, the whole batch is rejected before campaign creation and that handle is returned for review.

The endpoint is:

```text
POST /api/imports/hackerone/batches/launch-reviewed
{"mode":"sequential","handles":["program-one","program-two"]}
```

Parallel mode is also supported. As before, the server-side batch persists and continues after the dashboard closes.

## HackerOne multi-bounty batches

The HackerOne control center can load the researcher program catalog read-only, let the operator select up to 20 previously reviewed programs, and launch them as a durable server-side batch.

Two modes are available:

- **sequential** — one campaign is started at a time; when its queued/running worker jobs drain, the server starts the next reviewed campaign;
- **parallel** — all selected campaigns are admitted and made runnable immediately, while actual concurrency remains bounded by the configured worker pool.

Batch state is persisted in the same durable storage backend as campaigns. The general worker reconciles active batches independently of the browser, so closing the dashboard does not stop the run. Batch cancellation remains an authenticated mutation.

Every selected program is revalidated against its exact HackerOne remote snapshot before admission. Programs without a matching locally reviewed fingerprint are rejected from the batch and require a first review. Batch scheduling never enables scanners, changes request-rate limits, expands scope, or enables HackerOne report submission.

## Vault migration

Legacy server-side credentials can be moved into the encrypted vault with the redacted migration workflow documented in [VAULT_MIGRATION.md](VAULT_MIGRATION.md). The CLI also supports a private source env file for containerized/mobile cutovers, so legacy values do not need to be copied into the shell. The migration never prints secret values, verifies every encrypted write before legacy cleanup, and keeps vault enablement as a separate fail-closed cutover step.

## Production migration

Existing single-node SQLite installations can be migrated to PostgreSQL + Redis with the controlled migration CLI documented in [PRODUCTION_MIGRATION.md](PRODUCTION_MIGRATION.md).

The migration performs a redacted plan first, refuses running source jobs or non-empty targets, verifies artifact hashes, creates a private SQLite backup, preserves queue history/dedupe state, and leaves the source database unchanged.

## Production hardening preflight

`GET /api/deployment/preflight` now treats `XBOW_DEPLOYMENT_ENV=production` as a strict fail-closed contract. In addition to digest-pinned backend/frontend images, production mode requires PostgreSQL metadata storage, a Redis queue, Redis-backed API rate limiting, and the encrypted vault with a master-key **file** source.

The preflight reports only redacted configuration state; it never returns database URLs, Redis URLs, vault paths, key material, or credentials.

Required production posture:

```bash
XBOW_DEPLOYMENT_ENV=production
XBOW_STORAGE_BACKEND=postgresql
XBOW_QUEUE_BACKEND=redis
XBOW_API_RATE_LIMIT_ENABLED=true
XBOW_API_RATE_LIMIT_BACKEND=redis
XBOW_VAULT_ENABLED=true
XBOW_VAULT_MASTER_KEY_FILE=/run/secrets/xbow_vault_master_key
```

Inline `XBOW_VAULT_MASTER_KEY` is rejected by production preflight. The distributed Compose overlay now enables Redis-backed API rate limiting automatically; vault migration remains an explicit operator step so existing credentials are never silently moved or lost.

Keep `DRY_RUN=true` and active scanner switches disabled while migrating storage/secrets. Production hardening does not imply permission to test any target.

## Disaster recovery integrity

Backups remain operator-managed. xbow-perso does not automatically restore PostgreSQL, Redis, or vault data.

After producing trusted copies of the PostgreSQL dump, Redis snapshot, and encrypted vault, create an integrity manifest:

```bash
PYTHONPATH=backend python -m app.dr_cli manifest \
  --postgres-dump /backups/postgres.dump \
  --redis-snapshot /backups/dump.rdb \
  --vault-copy /backups/secrets.vault.json \
  --output /backups/xbow-manifest.json
```

Before any restore operation, verify the copies non-destructively:

```bash
PYTHONPATH=backend python -m app.dr_cli verify \
  --manifest /backups/xbow-manifest.json \
  --postgres-dump /backups/postgres.dump \
  --redis-snapshot /backups/dump.rdb \
  --vault-copy /backups/secrets.vault.json
```

Before considering a restore, run the non-destructive structural and freshness preflight:

```bash
PYTHONPATH=backend python -m app.dr_cli preflight \
  --manifest /backups/xbow-manifest.json \
  --postgres-dump /backups/postgres.dump \
  --redis-snapshot /backups/dump.rdb \
  --vault-copy /backups/secrets.vault.json
```

`--max-age-hours` defaults to `24` and applies to signed manifests; see [`PRODUCTION_MIGRATION.md`](PRODUCTION_MIGRATION.md#non-destructive-dr-restore-preflight).

The manifest stores only filenames, sizes, and SHA-256 hashes; it never embeds backup contents or decrypted secrets. When `XBOW_AUDIT_HMAC_KEY` (or the `audit_hmac_key` vault entry) is available, the manifest is also authenticated with HMAC-SHA256 so manifest rewriting is detectable.

## Operational alert delivery

`GET /api/alerts` evaluates the aggregate thresholds (`XBOW_ALERT_*`) against the same read-only snapshot as `/api/metrics`. `POST /api/alerts/deliver` sends the redacted aggregate alerts to the server-configured `XBOW_ALERT_WEBHOOK_URL` (HTTPS only, no redirects, bounded timeout, optional `X-Xbow-Signature-SHA256` HMAC over the exact request body).

`XBOW_ALERT_WEBHOOK_STYLE` adapts the body to the receiving webhook: `generic` (default, redacted JSON payload), `slack` (`{"text": ...}`), `discord` (`{"content": ..., "allowed_mentions": {"parse": []}}`) or `ntfy` (plain-text body with `Title`, `Priority` and `Tags` headers). Message text contains only alert codes, severities, values and thresholds — never targets, payloads or secrets. Delivery can be triggered explicitly (`POST /api/alerts/deliver`) or periodically by the general worker when `XBOW_ALERT_DELIVERY_INTERVAL_SECONDS` is non-zero (30–3600 s, default `0` = disabled). An identical active alert set is suppressed for `XBOW_ALERT_DELIVERY_COOLDOWN_SECONDS` (60–86400 s, default `900`); a changed alert set or an elapsed cooldown delivers again. Delivery state is in-memory only: a worker restart can resend once, and delivery failures never stop campaign execution.

## Prometheus metrics

`GET /api/metrics/prometheus` exposes the same aggregate, read-only operational snapshot as `GET /api/metrics` in the Prometheus text exposition format (`text/plain; version=0.0.4`).

The route lives under `/api/` and therefore requires the regular control-plane bearer token, for example with a `credentials_file` in the scrape configuration. Only aggregate counters, ages and health flags are exported: campaigns by state, jobs by status, queue ages, pending outbox intents, invalid or legacy audit chains, bounded queue-recovery issues, worker-watchdog issues and emergency-stop state. Target names, job identifiers, payloads, outbox identities and secrets are never included.

```yaml
scrape_configs:
  - job_name: xbow-perso
    scheme: http
    metrics_path: /api/metrics/prometheus
    authorization:
      type: Bearer
      credentials_file: /etc/prometheus/xbow_api_token
    static_configs:
      - targets: ["xbow-host:8080"]
```

`GET /api/metrics` and `GET /api/metrics/prometheus` share a bounded in-process snapshot cache configured by `XBOW_METRICS_CACHE_SECONDS` (default `5`, allowed `0`–`60`; `0` disables caching). Each cache miss recomputes the aggregate snapshot over stored campaigns, including audit-chain verification; an invalid cache setting returns HTTP 503. Alert evaluation (`/api/alerts`, `/api/operations/health`) and automated delivery still compute fresh snapshots. Alert thresholds (`XBOW_ALERT_*`, `XBOW_WATCHDOG_*`) remain enforced through `/api/alerts`; the Prometheus series expose the underlying measurements for PromQL alert rules.

Ready-to-adapt monitoring assets are provided in `docs/observability/`: `prometheus-alerts.yml` (PromQL rules aligned with the default `XBOW_ALERT_*` thresholds) and `grafana-dashboard.json` (operational dashboard for the exported `xbow_*` series). Both use aggregate series only; review the rule thresholds whenever `XBOW_ALERT_*` values are customized.

## Authorized campaign export

`GET /api/campaigns/{campaign_id}/export` returns a read-only JSON archive for an authorized campaign: campaign metadata and declared policy, findings, per-finding report readiness, report artifact metadata with integrity verification and submission state, and the sealed audit-chain verification summary. Report bodies are not embedded; fetch them through `GET /api/campaigns/{campaign_id}/artifacts/{artifact_id}` after integrity verification. The response excludes secrets and includes `export_sha256`, the SHA-256 of the canonical JSON of the export before that field is added, for archival verification. The route is authenticated under `/api/` and performs no mutation or external request.

## Emergency stop

Set `XBOW_EMERGENCY_STOP_FILE` (default `/data/EMERGENCY_STOP` in Compose) to a server-side path on the shared `/data` volume. While the regular marker file exists, general/scanner workers and the PentAGI worker claim no new jobs; `POST /api/campaigns/{campaign_id}/start` returns HTTP 423 and records a sealed `campaign_blocked` audit event with `reason=emergency_stop`; HackerOne batch members are marked `blocked` with reason `emergency_stop_active` instead of starting. A symlink, non-regular file, missing parent directory or unreadable path is treated as active (fail-closed). Remove the marker to resume; already running jobs are not killed mid-execution.

For example, create or remove the marker through a container that mounts the shared volume: `docker compose exec backend touch /data/EMERGENCY_STOP` and `docker compose exec backend rm /data/EMERGENCY_STOP`. Current state is exposed read-only at `GET /api/execution/emergency-stop` and as the `xbow_emergency_stop_active` metric in the operational metrics snapshot.

## Safety model

A campaign must include written authorization metadata, allowed targets and prohibited actions. Requests outside the declared scope are rejected by the API before reaching a worker. This is an engineering control, not a substitute for the rules of the bug bounty program.

## Roadmap

Implemented foundations include PostgreSQL storage, Redis-backed queues, encrypted secret vault, recon graph/target memory, evidence artifacts, audit receipts, TLS deployment hardening, HackerOne program import, and bearer-token control-plane authentication.

Remaining major work:

- production migration/runbook automation and tested restore drills
- broker-only Strix execution backend using the pinned/attested runner
- enforceable PentAGI remote execution contract
- Playwright browser worker hardening and authenticated-flow UX
- stronger CVSS/CWE normalization and report metadata assistance
- WebAuthn/passkeys and multi-user roles
- Grafana deployment automation and multi-channel alert routing (Prometheus exposition, alert rules and an example dashboard are available; see `docs/observability/`)
- signed/pinned production image release workflow


## PentAGI workers

PentAGI has two dedicated worker services so its lifecycle never blocks generic scanning workers:

- `pentagi-worker`: reserved for a future execution-capable, fully admitted remote-flow path.
- `pentagi-status-worker`: tracks already-created flows through bounded read-only polling.

The current release intentionally keeps **new PentAGI flow dispatch in `preview_only` mode**. The HTTPS transport, permit validation, dedicated queue and worker gates exist, but xbow-perso cannot yet prove that downstream PentAGI activity enforces the campaign's exact scope and request-rate ceiling after `createFlow`. For that reason, turning on `XBOW_ENABLE_PENTAGI`, `XBOW_ENABLE_PENTAGI_WORKER`, `XBOW_ENABLE_PENTAGI_TRANSPORT`, active scans, and `DRY_RUN=false` is still **not sufficient** to make dispatch admissible.

`GET /api/capabilities` reports the effective PentAGI state and the exact non-secret block reasons. The control plane remains fail-closed until an enforceable downstream execution contract is implemented and reviewed.

The dedicated containers remain behind Compose profiles. The status profile may be enabled separately when tracking previously created/known flows is required:

```bash
docker compose --profile pentagi --profile pentagi-status up -d --build
```


## Dedicated scanner sandbox

Active external scanner execution is isolated from the general worker. The general worker handles recon, browser, validation and report jobs; Strix/Nuclei jobs require the dedicated scanner worker profile.

Start it explicitly:

```bash
docker compose --profile scanner up -d --build
```

Active execution remains fail-closed unless all scanner admission gates are satisfied, including:

- `DRY_RUN=false`;
- `XBOW_ENABLE_ACTIVE_SCANS=true`;
- `XBOW_ENABLE_SCANNER_WORKER=true`;
- `XBOW_SCANNER_SANDBOX_PROFILE=restricted-v1`;
- engine present in `XBOW_SCANNER_ALLOWED_ENGINES`;
- worker runtime attests read-only root filesystem, no-new-privileges and all Linux capabilities dropped;
- engine-specific runtime checks such as the pinned Nuclei version.

The default allowlist contains only Nuclei. Strix lifecycle parsing and evidence ingestion are implemented, and each Strix job now gets a deterministic `strix-execution-contract-v1` bound to the job id, campaign policy fingerprint, normalized allow/deny scope and exact request-rate ceiling. The contract forbids direct egress and host-container-socket access, requires independent validation, and is HMAC-authenticated when the audit signing key is configured. Future broker requests must present an authenticated contract and are rejected when the target is out of scope or the requested RPS exceeds the contract cap.

The `strix-broker` profile now uses three Strix-specific network zones. Within those zones, `scanner-worker` can reach only the broker network; the broker can reach a second internal broker-to-egress network; only the separate `strix-egress` service is attached to an external bridge. The current `scanner-worker` still also uses the general `control` network for the reviewed Nuclei path, so it is **not** yet the final network-isolated Strix runner. Neither service publishes a host port or mounts data volumes or a Docker socket, and both run read-only with no-new-privileges and all Linux capabilities dropped.

The broker keeps `/v1/admit` for policy-only checks, adds `/v1/command-ticket` as the only trusted producer of runner exec tickets, and retains an optional `/v1/request` path for read-only HTTP. Ticket issuance first verifies the signed execution contract, then applies `strix-command-admission-v1`; only after both checks pass does the broker sign a `strix-runner-exec-ticket-v1`. The endpoint performs no target-network I/O and no process execution. For read-only HTTP, every request is verified once by the broker and again by `strix-egress`. The egress service permits only GET/HEAD, rejects private/reserved/link-local destinations, resolves DNS before connecting and pins the validated IP to prevent rebinding, preserves the original hostname for TLS verification, follows no redirects, bounds timeout/response size, filters unsafe hop-by-hop headers, enforces the signed per-contract RPS ceiling before opening the connection, and permits at most one in-flight target request per contract.

Broker readiness now requires both the execution-contract verification key and the runner exec-ticket signing key. When the read-only proxy is enabled, readiness additionally depends on the isolated egress service being ready. The read-only path is disabled by default. To test the boundary, provision the broker, runner-admission and egress keys, enable both read-only gates, then start the profile:

```bash
docker compose --profile strix-broker up -d --build
```

For contract v1, `XBOW_STRIX_BROKER_HMAC_KEY` and `XBOW_STRIX_EGRESS_HMAC_KEY` must match the HMAC secret used to sign the execution contract. `XBOW_STRIX_RUNNER_ADMISSION_HMAC_KEY` is a separate HMAC secret shared only by the trusted broker (signing) and isolated runner (verification); scanner callers receive tickets but never the key. The symmetric-key arrangement is still intermediate and should eventually be replaced by asymmetric verification.

A separate `strix-runner` profile now pins the official Strix **v1.6.2** Linux release. The image verifies the official release-asset SHA-256 before extraction (amd64 and arm64 have separate pinned digests), verifies the CLI reports exactly `strix 1.6.2`, records the pinned source commit `ff5c8cc8e46d8e60c2bc2439f7bcb07c05ca3db2`, and re-attests the extracted binary SHA-256 at runtime. The container has no published ports, volumes, Docker socket or external network and runs as a non-root user with a read-only root filesystem and all Linux capabilities dropped.

The runner remains intentionally non-executing: `XBOW_STRIX_ACTIVE_EXECUTION=false` is mandatory. After runtime attestation it serves an internal-only authenticated control endpoint on port 8092 using `strix-runner-rpc-v1`. The RPC defines strict create/exec/resolve-port/delete request schemas, HMAC transport authentication, a 30-second timestamp window, nonce replay protection and bounded request sizes. Its HTTP boundary also uses a 5-second idle socket timeout, a 10-second absolute header/body read deadline and a 16-connection concurrency cap. `/v1/session/exec` now additionally requires a `strix-runner-exec-ticket-v1` signed with a separate admission key. The ticket binds the command-admission schema, execution-contract hash, session/request ids, argv SHA-256, argc/byte count, profile, executable and timeout. The runner independently rechecks the reviewed profile/tool allowlist, rejects shell interpreters and executable paths, and requires direct egress to remain disabled with broker-only network enforcement. **All session operations are still unimplemented**; even a valid ticket reaches only the disabled-execution gate and cannot launch a process.

Provision separate internal RPC and exec-admission keys of at least 32 bytes before starting the runner. The exec-admission key must also be supplied to the trusted broker, but not to the scanner caller. A 32-byte random value encoded as hex is sufficient for each:

```bash
export XBOW_STRIX_RUNNER_RPC_HMAC_KEY="$(openssl rand -hex 32)"
export XBOW_STRIX_RUNNER_ADMISSION_HMAC_KEY="$(openssl rand -hex 32)"
docker compose --profile strix-runner up -d --build strix-runner
```

The service publishes no host port; port 8092 is exposed only to the internal `strix-broker` network. CI verifies that the broker can reach the runner readiness endpoint while the runner cannot open a direct public-network connection.

The next extension point is verified without enabling execution. The runner RPC enforces the signed exec-ticket boundary before its execution gate, and the trusted broker turns only a verified `strix-command-admission-v1` descriptor into that ticket. `app.strix_backend_hook` now registers `xbow-remote-v1` through Strix v1.6.2's public runtime-backend registry and returns a prepared `(client, session)` pair with the async methods that pinned Strix actually calls: `session.resolve_exposed_port(port)`, `session.exec(*args, timeout=...)`, and `client.delete(session)`. The prepared interface records only bounded non-secret operation metadata; it does not materialize the manifest, perform network I/O, resolve a port, delete a runtime, or execute a process. Each live operation still fails closed. CI downloads the official `strix_agent-1.6.2-py3-none-manylinux_2_17_x86_64.whl`, verifies SHA-256 `1a93fbf0f18fad6bf4802c41fa5e032ce50880a655fddee47f6bec4f1ea2155b`, installs it without dependencies into an isolated temporary path, and runs the hook self-test against the real upstream registry API.

One integration blocker is explicit: the pinned runner still launches the official standalone PyInstaller binary, while the custom backend registration currently exists only in a Python process using the wheel API. The standalone binary does not automatically import `app.strix_backend_hook`. The repository now defines an inert `strix-python-bootstrap-plan-v1` that composes the attested v1.6.2 source, dependency lock and Python/uv toolchain, identifies only `check_docker_installed` and `pull_docker_image` as Docker-preflight patch candidates, and explicitly preserves `validate_environment`. The plan remains non-applying and non-executing: `patch_application_enabled=false`, `entrypoint_enabled=false`, and `active_execution_enabled=false`. The repository also defines `strix-python-preflight-compatibility-v1`, a context-managed shim that can temporarily replace only those two direct aliases in `strix.interface.main` after exact plan and import-identity checks. It leaves the upstream environment module untouched during normal operation, preserves `validate_environment`, restores guarded symbols on every exit path, and is not wired into the runner yet. `strix-python-bootstrap-runtime-v1` now composes those pieces into a prepared runtime context: it registers `xbow-remote-v1` before importing `strix.interface.main`, rechecks the registry after import, re-attests the preflight surface, applies the bounded compatibility shim for the lifetime of the context, and still never calls the Strix entrypoint itself. The next boundary is now explicit too: `strix-command-admission-v1` authenticates the signed execution contract and admits bounded argv only through reviewed profiles. `bootstrap-v1` currently permits only `curl`; `web-active-v1` includes reviewed web-assessment tools such as `nuclei`, `sqlmap`, `ffuf`, `katana`, `dalfox`, `feroxbuster`, `gobuster`, `httpx`, and `nikto`. Shell interpreters and executable paths are rejected, direct runner egress remains forbidden, and network scope must still be enforced by the broker.


**Active Strix dispatch remains fail-closed.** The Python backend can now return the expected client/session shape, but manifest upload/materialization and all remote session operations remain disabled. The standalone Strix binary still does not load the xbow backend hook, and full Strix behavior cannot be represented by the current read-only GET/HEAD subset. `GET /api/capabilities` therefore continues to report `strix_runtime_contract_not_enforceable` and `strix_broker_egress_enforced=false`, while exposing the prepared remote-session blockers. Dry-run planning remains available.
