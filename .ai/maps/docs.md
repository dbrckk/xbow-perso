This file is a merged representation of a subset of the codebase, containing specifically included files and files not matching ignore patterns, combined into a single document by Repomix.
The content has been processed where content has been compressed (code blocks are separated by ⋮---- delimiter).

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Only files matching these patterns are included: **/*.{py,js,mjs,cjs,ts,tsx,jsx,java,kt,kts,gd,groovy,gradle,toml,json,yaml,yml,sql,sh}
- Files matching these patterns are excluded: .ai/**, **/node_modules/**, **/.gradle/**, **/build/**, **/dist/**, **/.venv/**, **/__pycache__/**, **/.pytest_cache/**, **/.git/**, **/coverage/**, **/*.lock, **/*.min.js, **/*.map, assets/**, art/**, art_sources/**, marketing/**, colab/**, kaggle/**, discovery-cache.json, health-snapshot.json, history.json
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Content has been compressed - code blocks are separated by ⋮---- delimiter
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
```
observability/
  grafana-dashboard.json
  prometheus-alerts.yml
```

# Files

## File: observability/grafana-dashboard.json
```json
{
  "annotations": {
    "list": []
  },
  "editable": true,
  "graphTooltip": 1,
  "links": [],
  "panels": [
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {"defaults": {"unit": "short"}, "overrides": []},
      "gridPos": {"h": 6, "w": 6, "x": 0, "y": 0},
      "id": 1,
      "options": {"colorMode": "value", "graphMode": "area", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": false}, "textMode": "auto"},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_campaigns_stored", "legendFormat": "campaigns", "refId": "A"}
      ],
      "title": "Stored campaigns",
      "type": "stat"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {"defaults": {"unit": "short"}, "overrides": []},
      "gridPos": {"h": 6, "w": 6, "x": 6, "y": 0},
      "id": 2,
      "options": {"colorMode": "value", "graphMode": "area", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": false}, "textMode": "auto"},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_jobs_stored", "legendFormat": "jobs", "refId": "A"}
      ],
      "title": "Stored queue jobs",
      "type": "stat"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {"defaults": {"unit": "short"}, "overrides": []},
      "gridPos": {"h": 6, "w": 6, "x": 12, "y": 0},
      "id": 3,
      "options": {"colorMode": "value", "graphMode": "area", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": false}, "textMode": "auto"},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_outbox_pending", "legendFormat": "pending", "refId": "A"}
      ],
      "title": "Pending API outbox intents",
      "type": "stat"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {
        "defaults": {
          "mappings": [],
          "thresholds": {"mode": "absolute", "steps": [{"color": "green", "value": null}, {"color": "red", "value": 1}]},
          "unit": "short"
        },
        "overrides": []
      },
      "gridPos": {"h": 6, "w": 6, "x": 18, "y": 0},
      "id": 4,
      "options": {"colorMode": "value", "graphMode": "none", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": false}, "textMode": "auto"},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_campaign_audit_invalid_chains", "legendFormat": "invalid chains", "refId": "A"}
      ],
      "title": "Invalid campaign audit chains",
      "type": "stat"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {"defaults": {"min": 0, "unit": "s"}, "overrides": []},
      "gridPos": {"h": 8, "w": 12, "x": 0, "y": 6},
      "id": 5,
      "options": {"legend": {"calcs": ["lastNotNull"], "displayMode": "list", "placement": "bottom", "showLegend": true}, "tooltip": {"mode": "multi", "sort": "none"}},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_queue_oldest_queued_age_seconds", "legendFormat": "oldest queued", "refId": "A"},
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_queue_oldest_running_lease_age_seconds", "legendFormat": "oldest running lease", "refId": "B"}
      ],
      "title": "Queue and lease ages",
      "type": "timeseries"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {"defaults": {"min": 0, "unit": "short"}, "overrides": []},
      "gridPos": {"h": 8, "w": 12, "x": 12, "y": 6},
      "id": 6,
      "options": {"legend": {"calcs": ["lastNotNull"], "displayMode": "list", "placement": "bottom", "showLegend": true}, "tooltip": {"mode": "multi", "sort": "none"}},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_jobs_by_status", "legendFormat": "{{status}}", "refId": "A"}
      ],
      "title": "Jobs by status",
      "type": "timeseries"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {"defaults": {"min": 0, "unit": "short"}, "overrides": []},
      "gridPos": {"h": 8, "w": 12, "x": 0, "y": 14},
      "id": 7,
      "options": {"legend": {"calcs": ["lastNotNull"], "displayMode": "list", "placement": "bottom", "showLegend": true}, "tooltip": {"mode": "multi", "sort": "none"}},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_outbox_pending_by_kind", "legendFormat": "{{kind}}", "refId": "A"}
      ],
      "title": "Pending outbox intents by kind",
      "type": "timeseries"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {"defaults": {"min": 0, "unit": "short"}, "overrides": []},
      "gridPos": {"h": 8, "w": 12, "x": 12, "y": 14},
      "id": 8,
      "options": {"legend": {"calcs": ["lastNotNull"], "displayMode": "list", "placement": "bottom", "showLegend": true}, "tooltip": {"mode": "multi", "sort": "none"}},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_worker_watchdog_issues", "legendFormat": "{{severity}}", "refId": "A"}
      ],
      "title": "Worker watchdog issues",
      "type": "timeseries"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {
        "defaults": {
          "mappings": [
            {"options": {"0": {"text": "UNHEALTHY"}, "1": {"text": "OK"}}, "type": "value"}
          ],
          "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": null}, {"color": "green", "value": 1}]},
          "unit": "short"
        },
        "overrides": []
      },
      "gridPos": {"h": 6, "w": 6, "x": 0, "y": 22},
      "id": 9,
      "options": {"colorMode": "value", "graphMode": "none", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": false}, "textMode": "auto"},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_worker_watchdog_healthy", "legendFormat": "watchdog", "refId": "A"}
      ],
      "title": "Worker watchdog",
      "type": "stat"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {
        "defaults": {
          "thresholds": {"mode": "absolute", "steps": [{"color": "green", "value": null}, {"color": "red", "value": 1}]},
          "unit": "short"
        },
        "overrides": []
      },
      "gridPos": {"h": 6, "w": 6, "x": 6, "y": 22},
      "id": 10,
      "options": {"colorMode": "value", "graphMode": "none", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": false}, "textMode": "auto"},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_queue_recovery_issues{severity=\"critical\"}", "legendFormat": "critical issues", "refId": "A"}
      ],
      "title": "Queue recovery critical issues",
      "type": "stat"
    },
    {
      "datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"},
      "fieldConfig": {
        "defaults": {
          "mappings": [
            {"options": {"0": {"text": "INACTIVE"}, "1": {"text": "STOPPED"}}, "type": "value"}
          ],
          "thresholds": {"mode": "absolute", "steps": [{"color": "green", "value": null}, {"color": "red", "value": 1}]},
          "unit": "short"
        },
        "overrides": []
      },
      "gridPos": {"h": 6, "w": 12, "x": 12, "y": 22},
      "id": 11,
      "options": {"colorMode": "value", "graphMode": "none", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": false}, "textMode": "auto"},
      "targets": [
        {"datasource": {"type": "prometheus", "uid": "${DS_PROMETHEUS}"}, "expr": "xbow_emergency_stop_active", "legendFormat": "emergency stop", "refId": "A"}
      ],
      "title": "Emergency stop",
      "type": "stat"
    }
  ],
  "refresh": "30s",
  "schemaVersion": 39,
  "tags": ["xbow-perso", "operational"],
  "templating": {
    "list": [
      {
        "current": {},
        "hide": 0,
        "includeAll": false,
        "label": "Prometheus",
        "multi": false,
        "name": "DS_PROMETHEUS",
        "options": [],
        "query": "prometheus",
        "refresh": 1,
        "regex": "",
        "skipUrlSync": false,
        "type": "datasource"
      }
    ]
  },
  "time": {"from": "now-6h", "to": "now"},
  "timepicker": {},
  "timezone": "browser",
  "title": "xbow-perso operational",
  "uid": "xbow-perso-operational",
  "version": 1
}
```

## File: observability/prometheus-alerts.yml
```yaml
groups:
  - name: xbow-perso-operational
    interval: 30s
    rules:
      - alert: XbowMetricsAbsent
        expr: absent(xbow_campaigns_stored)
        for: 10m
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso metrics are not being scraped"
          description: "No xbow_campaigns_stored series was returned for 10 minutes."

      - alert: XbowQueueStalled
        expr: xbow_queue_oldest_queued_age_seconds > 300
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso oldest queued job exceeds 300s"
          description: "Default threshold matches XBOW_ALERT_QUEUE_AGE_SECONDS=300; update the rule if thresholds were customized."

      - alert: XbowRunningLeaseStale
        expr: xbow_queue_oldest_running_lease_age_seconds > 900
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso oldest running job lease exceeds 900s"
          description: "Default threshold matches XBOW_ALERT_RUNNING_LEASE_AGE_SECONDS=900; update the rule if thresholds were customized."

      - alert: XbowFailedJobs
        expr: xbow_jobs_by_status{status="failed"} >= 1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso reports failed jobs"
          description: "Default threshold matches XBOW_ALERT_FAILED_JOBS=1; update the rule if thresholds were customized."

      - alert: XbowQueueBacklog
        expr: xbow_jobs_by_status{status="queued"} >= 20
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "xbow-perso queued jobs reach 20"
          description: "Default threshold matches XBOW_ALERT_QUEUED_JOBS=20; update the rule if thresholds were customized."

      - alert: XbowOutboxBacklog
        expr: xbow_outbox_pending >= 20
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "xbow-perso pending API outbox intents reach 20"
          description: "Default threshold matches XBOW_ALERT_PENDING_OUTBOX=20; update the rule if thresholds were customized."

      - alert: XbowOutboxStalled
        expr: xbow_outbox_oldest_pending_age_seconds > 300
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso oldest pending API outbox intent exceeds 300s"
          description: "Default threshold matches XBOW_ALERT_OUTBOX_AGE_SECONDS=300; update the rule if thresholds were customized."

      - alert: XbowAuditChainInvalid
        expr: xbow_campaign_audit_invalid_chains > 0
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso detects an invalid campaign audit chain"
          description: "Investigate the sealed campaign audit chain immediately; do not retry or broaden campaigns."

      - alert: XbowQueueRecoveryCritical
        expr: xbow_queue_recovery_issues{severity="critical"} > 0
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso queue recovery reports critical consistency issues"
          description: "Pause execution work and inspect the bounded queue recovery snapshot."

      - alert: XbowWorkerWatchdogError
        expr: xbow_worker_watchdog_issues{severity="error"} > 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "xbow-perso worker watchdog reports errors"
          description: "Watchdog status is error; inspect stale leases and worker health."

      - alert: XbowWorkerWatchdogWarning
        expr: xbow_worker_watchdog_issues{severity="warning"} > 0
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "xbow-perso worker watchdog reports warnings"
          description: "Inspect queue age, failed jobs, or worker liveness."
```
