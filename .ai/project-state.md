# Project state

Status: active

## Working
- Central AI repo-map generation is configured through dbrckk/repo-standards.
- Repository agent instructions are present.
- Strix lifecycle status, result ingestion, and persisted vulnerability evidence are bound to the same completed run directory.
- Nuclei remains the reviewed active scanner path in the dedicated restricted scanner worker.
- Strix jobs now produce a deterministic execution contract bound to job id, policy fingerprint, scope and request-rate ceiling; broker authorization requires an authenticated contract.
- The Strix boundary now has a broker plus a separate dual-homed read-only egress service; GET/HEAD requests are contract-verified twice, DNS-pinned, public-network-only, non-redirecting, bounded and rate-limited.
- A dedicated inert Strix runner pins v1.6.2, verifies official amd64/arm64 release digests and the exact CLI version at build time, then re-attests the build manifest and extracted binary SHA-256 at runtime without executing the PyInstaller binary; it is attached only to the internal broker network.
- The xbow `xbow-remote-v1` backend hook is verified against the official Strix v1.6.2 Python wheel and registry API; it declares no bind-mount support and intentionally rejects every execution request.
- The isolated runner now exposes authenticated `strix-runner-rpc-v1` on internal port 8092 with strict schemas, HMAC authentication, a 5-second idle socket timeout, a 10-second absolute request-read deadline, a 16-connection concurrency cap, timestamp/nonce replay defenses and no implemented session operations; runner RPC keys must be at least 32 bytes.
- The pinned Strix 1.6.2 Python runtime image is built from attested upstream sources and offline-verified in a non-root, read-only, network-disabled container; `xbow-remote-v1` is registered before the **real** upstream Python interface imports, without invoking the scan entrypoint.
- The remote interface self-test digest is deterministic and excludes random request nonces, while the underlying operation nonces remain random for replay defense.

- The runner now has separate **inert** signed `/v1/session/prepare` and
  `/v1/session/release` metadata operations: an authenticated ticket is
  bound to a contract and manifest digest, sessions get 128-bit random IDs,
  900-second monotonic expiry and bounded concurrency-safe storage.
- A real broker-to-runner integration check covers signed preparation,
  ticket replay rejection, wrong-contract release, release and legacy
  execution blocking.
- A private named Docker volume holds a bounded transactional SQLite journal
  of consumed ticket identities across runner restarts; no manifests are stored.
- The inert runner now checks authenticated, ordered 64 KiB inline file chunks
  against the SHA-256 digests and sizes in the already verified manifest plan;
  only incremental hashes and metadata remain in memory, never file bytes.
- CI proves real broker-to-runner two-chunk verification and fail-closed
  rejection of offset errors, invalid encoding, wrong digests and tampering.
- The trusted broker now internally orchestrates signed-contract validation,
  canonical manifest planning, a fresh signed runner ticket, chunk delivery,
  verified receipts and explicit release on success/error. It exposes no new
  public upload endpoint and does not retain or materialize file contents.
- A real Docker broker-to-runner CI proof verifies multi-file and empty-file
  content, invalid contract/path/size rejection and release after interruption.
- A read-only, signed `/v1/session/preparation-status` lookup now lets the
  broker recover the identity of a **live** inert session after an ambiguous
  prepare response, without replaying its ticket or resetting its 900-second
  monotonic TTL. Failed lookup remains fail-closed.
- The real runner CI proof verifies exactly 4 MiB across four inline files,
  rejects 4 MiB + 1 byte, exercises lost-prepare recovery and verifies expiry
  at 899/900 simulated monotonic seconds.
- The runner now provides authenticated, read-only in-memory verification status
  (exact received byte offset and SHA-256 prefix) and a bounded, session-TTL
  release receipt tied to the original release request identity.
- The broker reconciles ambiguous plan/chunk/release responses only through
  matching read-only proofs; it never blindly resends a mutation, accepts a
  mismatched prefix, or reports success on a missing release confirmation.
- Release receipts now keep a bounded 120-second minimum proof window after a
  late release (original session TTL when longer) without extending live
  sessions; the durable replay journal rejects symlinked paths/ancestors and is
  created `0600` as a regular file before SQLite opens it; unexpected RPC
  handler exceptions fail closed as a detail-free 500.
- Fault-injection integration checks passed on 2026-12-19: prepared session
  capacity 128 → 503 then freed by expiry/release, durable ticket capacity
  1,024 → 503 then pruned, nonce cache saturation → 503 with 30s window prune,
  late release receipt recovered inside its 120s window then 404, replay
  journal symlink/0600/restart checks, handler exception → hidden 500.
  Local full pytest: 2,720 passed, 19 skipped; only 4 Redis integration errors
  without a local Redis. Ruff and compileall pass. Hosted CI, security,
  supply-chain and Repository standards all SUCCESS on a323ec7.
- Live isolated Docker integration confirms 128 inline files accepted,
  129 rejected, tampered prefix refusal, lost-response recovery and failure
  on a release that never reached the runner.

## Broken / blockers
- Active Strix execution is still not wired through the isolated runner/broker path; runner RPC session operations remain unimplemented.
- The standalone Strix binary does not load Python `xbow-remote-v1` registration. The pinned Python bootstrap can import the upstream interface and temporarily bypass two attested Docker-preflight aliases, but **does not invoke the scanner entrypoint**.
- The upstream-compatible RPC create, exec, resolve-port and delete remain unimplemented; inert preparation is **not** a runnable session. Inline file bytes can be streamed and checked in memory, but manifests are never materialized or executed.
- Durable SQLite replay protection was merged via PR #675 on a private named volume; deletion or rollback of this volume remains an operational risk, with active execution still disabled.
- The scanner worker intentionally does not expose a host container socket; do not solve Strix execution by mounting the host Docker socket.

## Manifest-admission hardening (2026-10-18)
- Pre-materialization checks now reject overlapping file/directory entry paths, NUL-containing environment values, invalid UTF-8 text and oversized content before copying buffers.
- The manifest path remains deliberately non-materializing: no host-path reads, uploads, session execution, or target-network I/O are enabled by these checks.
- The CI workflow validates malformed manifests against the real admission module; existing Python, Docker, security and supply-chain gates remain required before merge.

## Operational observability (2026-12-18)
- `GET /api/metrics/prometheus` exposes the existing aggregate snapshot in Prometheus text format under the authenticated API namespace; no targets, payloads or secrets.
- `GET /api/metrics` and `GET /api/metrics/prometheus` share a bounded in-process TTL cache (`XBOW_METRICS_CACHE_SECONDS`, default 5, allowed 0–60; invalid values return HTTP 503); alert evaluation and delivery still compute fresh snapshots.
- The operational metrics snapshot exports `emergency_stop_active` / `xbow_emergency_stop_active` and the example Grafana dashboard displays it; legacy unshipped `frontend/app.js` and `frontend/hackerone.js` were removed and README now documents the minimal PWA scope.
- Operational alert delivery supports `generic`, `slack`, `discord` and `ntfy` bodies via `XBOW_ALERT_WEBHOOK_STYLE`; HMAC signs the exact sent body.
- The general worker can periodically evaluate and deliver aggregate alerts when `XBOW_ALERT_DELIVERY_INTERVAL_SECONDS` is enabled (30–3600 s, default 0); identical alert sets are suppressed for `XBOW_ALERT_DELIVERY_COOLDOWN_SECONDS` (default 900) with in-memory state and advisory-only failures.
- Docker Compose now forwards documented runtime settings to the backend, worker, scanner-worker, PentAGI workers and the HackerOne report sync worker (alert/watchdog thresholds, rate limits, HackerOne, validation/recon/browser/planner bounds, deployment preflight variables, audit HMAC key).
- Monitoring assets are available in `docs/observability/prometheus-alerts.yml` and `docs/observability/grafana-dashboard.json`.

## Emergency stop and campaign export (2026-12-18)
- Added a fail-closed server-side emergency stop marker (`XBOW_EMERGENCY_STOP_FILE`, default `/data/EMERGENCY_STOP` in Compose): general/scanner and PentAGI workers claim no new jobs while active, campaign start returns HTTP 423 with a sealed `campaign_blocked` audit event, HackerOne batch starts map to `blocked`/`emergency_stop_active`, and state is exposed read-only at `GET /api/execution/emergency-stop`.
- Added read-only authorized campaign export at `GET /api/campaigns/{campaign_id}/export` with campaign policy, findings, report readiness, report artifact integrity/submission metadata, audit-chain verification summary and canonical `export_sha256`.
- Documented both controls in README and propagated the emergency stop setting through the Compose backend, worker, scanner-worker and PentAGI worker services.

## Current priority
- Manifest ticket v2 with signed 120-second expiry was merged as PR #674 after CI, security and supply-chain success.
- PR #675 merged after CI, security, supply-chain, 2,743 Python tests and a real runner restart proof rejecting previously consumed tickets.
- PR #677 merged after CI, security and supply-chain success: the inert runner verifies canonical manifest-plan bytes, SHA-256 digest, signed counts and one-shot session receipt; no file contents or execution.
- PR #678 merged after 2,743 Python tests, Ruff, Docker broker-to-runner chunk-integrity proof, security and supply-chain success. PR #676 was closed as superseded by the integrated implementation.
- PR #679 merged after 2,743 existing Python tests, Ruff, Docker broker-to-runner integration, security and supply-chain success. Commit `2b4a0ca5f92db2eaf4c9b0df5c7420f12b847a2d`.
- PR #680 merged after CI, security, supply-chain, 2,743 existing Python tests, Ruff and live Docker proof of one-shot recovery, 4 MiB content bounds and monotonic 900-second expiry. Merge commit `aaae3709c653b646f3992b01c1abf0716fca2c78`.
- PR #681 merged after 2,743 existing tests, Ruff, all GitHub security and supply-chain gates and real Docker broker-runner proof for lost plan/chunk/release outcomes and 128-file limit. Merge commit `7f669921cab6cecb5c1ce48f861b03ab60a3640f`.
- PR #683 merged as a documentation-only security audit after CI, security and supply-chain success. It records that runner HTTP responses are not cryptographically authenticated even though RPC requests are HMAC-signed; this blocks trustworthy byte-proof claims under internal-network compromise. Merge commit `5364dde2c419ad531c98d00f07b287972421e704`.
- PR #685 merged after 2,743 existing Python tests, Ruff, real broker-to-runner Docker HTTP response-HMAC tampering proof, security and supply-chain success. Every successful session RPC response is now domain-separated HMAC-signed over request identity, status and exact response bytes, verified before broker JSON parsing. Merge commit `1643c08a270cd5868393c7ce58de3904d1d2416f`.
- **Response authenticity gate completed:** PR #685 now signs every successful broker–runner session HTTP response at serialization and mandates strict HMAC verification before broker acceptance. The live Docker CI also rejects changed status/body/nonce/path/request and missing/replayed signatures.
- **Next priority:** independently threat-model and design strictly isolated, quota-bound **non-executing file materialization**, with no host bind mounts, host Docker socket or target egress. Examine release-receipt expiry, memory/nonce saturation and malformed input boundaries before enabling any materialization. Active Strix execution remains disabled until enforceable scope, rate and egress policies are independently verified.

## Validation
- PRs #664, #665 and #666 passed CI, security and supply-chain checks before merge: pinned Python runtime image, deterministic remote interface digest, and a real upstream Python import-only proof inside a network-disabled, read-only container.
- PR #666 passed 2,743 existing Python tests; no new unit tests were created. `strix.interface.main` was imported but its scan entrypoint was not invoked.
- PR #484 hardened Strix run-bundle provenance and passed CI, security, supply-chain, Docker builds, Ruff, pytest, and pip-audit before merge.
- Runtime-contract changes require the same full CI/security/supply-chain gates before merge.
- Execution-contract v1 adds deterministic hashing, optional HMAC authentication, policy/job binding, scope checks, rate-cap checks and redacted scan-event tracing.
- Broker isolation is asserted by tests and CI builds the dedicated `strix-broker` Compose profile.
- The read-only egress transport rejects non-public IPs, pins validated DNS results to the socket connection, preserves TLS hostname verification, follows no redirects, bounds responses/timeouts, enforces contract RPS, and allows only one in-flight request per contract.
- Broker readiness now fails closed on the egress service whenever read-only proxying is enabled.
- The Strix runner image pins v1.6.2 release assets/digests and source commit, verifies the archive and exact CLI version during image construction, records that version in the immutable manifest, and re-attests the manifest plus binary SHA-256 at runtime.
- CI verifies the custom backend hook against the official v1.6.2 manylinux x86_64 wheel after checking its pinned SHA-256; the hook self-test proves registration succeeds while backend execution remains blocked.
- The runner RPC contract is independently testable and remains non-executing even if a service instance is constructed with an active flag; the real runner startup attestation still forbids active execution. RPC sockets use a 5-second idle timeout, request headers/body have a 10-second absolute read deadline, truncated bodies are rejected, concurrent connections are capped at 16, and HMAC secrets shorter than 32 bytes are rejected.
- 2026-12-18: operational observability changes verified with Ruff, compileall, 22 targeted existing tests and 2,718 existing Python tests (13 skipped; Redis integration tests excluded locally because no Redis server was available). No new unit tests were created.
- 2026-12-18: emergency stop and campaign export verified with Ruff, compileall, a TestClient functional check (state machine, worker stop, 423 audit event, export digest) and 2,718 existing Python tests (13 skipped; Redis tests excluded locally). No new unit tests were created.
- 2026-12-18: metrics snapshot TTL cache verified with a functional cache-check script (hit/expiry/disabled/invalid config), an HTTP TestClient check (401/503/200 and Prometheus content type), Ruff, compileall and 2,718 existing Python tests (13 skipped; Redis excluded locally). No new unit tests were created.
- 2026-12-18: final pass verified Ruff, compileall, pip check, `node --check frontend/simple.js frontend/sw.js`, `bash -n scripts/*.sh`, observability asset metric coverage, emergency-stop metric/endpoint checks, 2,718 existing Python tests (13 skipped; Redis integration tests excluded), and live local HTTP smoke checks on `/live`, `/ready`, `/health`, `/auth-status`, static assets, authenticated `/api/capabilities`, `/api/metrics`, `/api/metrics/prometheus`, `/api/alerts`, `/api/execution/emergency-stop` and missing-campaign export 404. No new unit tests were created.

## Last verified
- 2026-12-18

<!-- AUTO:START -->
## Automatic repository state

Generated: 2026-12-19T02:46:00Z

### Git
- Branch: `main`
- Head: `a323ec7b905c`
- Commit date: 2026-12-19T02:45:34Z
- Commit: fix(strix-runner): harden bounded replay, receipts and fail-closed RPC handling
- Tracked files: 698

### Recently changed files
- `backend/app/strix_runner_rpc.py`
- `docs/strix-inert-session-lifecycle.md`
- `README.md`
- `backend/app/metrics.py`
- `docs/observability/grafana-dashboard.json`
- `frontend/app.js`
- `frontend/hackerone.js`
- `.env.example`
- `docker-compose.yml`
- `backend/app/campaign_export.py`
- `backend/app/execution_controls.py`
- `backend/app/hackerone_batch.py`
- `backend/app/main.py`
- `backend/app/pentagi_worker_service.py`
- `backend/app/worker_service.py`
- `backend/app/dr_cli.py`

### Project signals
- `pyproject.toml`

> Generated by dbrckk/repo-standards. Keep manual priorities and blockers outside the AUTO markers.
<!-- AUTO:END -->
