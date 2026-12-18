# Repo Brain

- Index mode: incremental
- Files indexed: 493
- Files reparsed this run: 6
- Symbols: 5312
- Internal import edges: 1551
- Impacted files: 174
- Selected tests: 114

## Languages
- python: 489 files
- javascript: 4 files

## Highest-density symbol files
- backend/tests/test_no_finding_recovery.py: 152 symbols
- frontend/hackerone.js: 126 symbols
- backend/app/main.py: 92 symbols
- backend/tests/test_coverage.py: 88 symbols
- backend/tests/test_openapi_testgen.py: 71 symbols
- backend/app/hackerone_api.py: 62 symbols
- backend/app/strix_runner_rpc.py: 55 symbols
- backend/tests/test_frontend_auth_proxy.py: 50 symbols
- frontend/simple.js: 50 symbols
- backend/tests/test_strix_runner_rpc.py: 46 symbols
- backend/tests/test_recon_worker.py: 45 symbols
- backend/app/storage_core.py: 44 symbols
- backend/tests/test_learning_memory.py: 42 symbols
- backend/tests/test_technology_fingerprint_intelligence.py: 41 symbols
- backend/tests/test_storage.py: 38 symbols
- backend/tests/test_strix_egress_transport.py: 35 symbols
- backend/app/recon_worker.py: 34 symbols
- backend/tests/test_htb_lab.py: 34 symbols
- backend/tests/test_finding_intelligence.py: 33 symbols
- backend/tests/test_jobqueue.py: 33 symbols

## Agent routing
- Read impact.json first after project/change context.
- Use selected-tests.json before broad validation.
- Search lookup.json for symbol routing; ast-grep enrichment may provide exact ranges.
- Verify source before editing.

## ast-grep enrichment
- ast-grep outline: available
- AST index mode: incremental
- AST files reparsed this run: 6
- outline files retained: 491
- top-level items retained: 7189
- direct members retained: 1838
- symbol shards: 26
- route named symbols via ast-routing.json, then fetch one ast-symbols/<initial>.json shard

