# How to Use the Multi-Cloud Policy Governance Workbench (v8.0)

This guide walks through installing, running, and operating the **v8.0 Multi-Cloud Policy Governance Workbench** across **AWS**, **Microsoft Azure**, and **Google Cloud Platform (GCP)** using **Wiz CCR / OPA Rego (Layer 3)**, **HashiCorp Sentinel (Layer 2)**, and **Checkov (Layer 1)**.

---

## 1. Prerequisites

- **Python 3.10+** (tested on Python 3.12).
  - The core CLI (`azure_to_wiz_mapper.py`), live HTTP server (`run_live_workbench.py`), and interactive browser workbench (`azure_wiz_mapping_analyzer.html`) run with **zero third-party dependencies** using the Python standard library.
- **Optional Cloud SDKs** (only required when pulling live feeds via cloud SDKs rather than CLI/REST fallbacks):
  ```bash
  python3 -m pip install --upgrade pip
  pip install -r requirements.txt
  ```
- **Modern Web Browser** (Chrome, Edge, Firefox, or Safari) — works completely offline with zero external CDN dependencies.

---

## 2. Quick Start: Three Ways to Run

### Option A — Live Auto-Running Workbench Server (Recommended)
Starts a local HTTP server that immediately runs a sync on startup, schedules periodic background syncs, and exposes `/api/status` and `/api/sync` for one-click live refreshes in the UI.

```bash
python3 run_live_workbench.py --port 8080 --interval-minutes 60
```

- Open `http://127.0.0.1:8080/` in your browser (automatically redirects to `/azure_wiz_mapping_analyzer.html`).
- If `WIZ_API_URL`, `WIZ_CLIENT_ID`, and `WIZ_CLIENT_SECRET` are set in your environment, the server runs `--sync-all-daily` automatically; otherwise it safely falls back to offline `--demo` mode.

#### Useful Server Flags
| Flag | Default | Description |
| --- | --- | --- |
| `--host` | `127.0.0.1` | Bind address |
| `--port` | `8080` | HTTP port |
| `--interval-minutes` | `60` | Background auto-sync interval (minutes) |
| `--since-days` | `1` | Rolling lookback window for flagging `NEW POLICY` / `UPDATED` items |
| `--reassessment-days` | `90` | Periodic review window for rule exceptions |
| `--demo` | `false` | Force offline demo sync even if Wiz credentials are set |
| `--no-scaffold` | `false` | Skip auto-scaffolding draft policy files in `policies/*/drafts/` |
| `--once` | `false` | Run one sync cycle, print JSON status, and exit without starting the HTTP server |

#### Live Server HTTP Endpoints
- `GET /` — Redirects to `/azure_wiz_mapping_analyzer.html`
- `GET /api/status` — Returns JSON with `status`, `mode` (`sync-all-daily` or `demo`), `last_synced_at`, `sync_count`, and `last_error`
- `POST /api/sync` — Triggers an immediate policy sync and returns updated JSON status

---

### Option B — Standalone Browser Mode (Offline / Air-Gapped)
Double-click or open `azure_wiz_mapping_analyzer.html` directly in any browser:
- No server, build step, or internet connection required.
- Supports Light/Dark theme switching and local in-browser uploads of JSON/CSV exports from `azure_to_wiz_mapper.py`.

---

### Option C — Batch CLI (`azure_to_wiz_mapper.py`)

#### 1. Offline Demo & Verification Run
```bash
python3 azure_to_wiz_mapper.py \
  --demo \
  --since-days 1 \
  --reassessment-days 90 \
  --scaffold-gaps \
  --record-metrics
```

#### 2. Full Multi-Cloud Live Daily Sync (Auto-Detects Configured Providers)
```bash
python3 azure_to_wiz_mapper.py \
  --sync-all-daily \
  --cloud-providers AZURE AWS GCP \
  --since-days 1 \
  --reassessment-days 90 \
  --baseline-audit-json ./data/baseline_sdlc_audit.json \
  --config-json ./config/custom_taxonomy.json \
  --verified-mappings-json ./config/verified_mappings.json \
  --exceptions-registry-json ./data/exceptions_registry.json \
  --scaffold-gaps \
  --record-metrics
```

#### 3. Single-Cloud Live Sync Examples
```bash
# AWS + Wiz
python3 azure_to_wiz_mapper.py --live-aws --live-wiz --cloud-providers AWS

# Azure + Wiz
python3 azure_to_wiz_mapper.py --live-azure --live-wiz --cloud-providers AZURE

# GCP + Wiz
python3 azure_to_wiz_mapper.py --live-gcp --live-wiz --cloud-providers GCP

# HCP Terraform / TFE Sentinel + Wiz across all 3 clouds
python3 azure_to_wiz_mapper.py --live-tfc --live-wiz --cloud-providers AZURE AWS GCP
```

---

## 3. Daily Analyst & SME Workflow in the Workbench UI

1. **Live Auto-Sync Strip (Top Bar)**
   - Shows overall **Wiz CCR Coverage**, **New Policies**, **90-Day SLA Alerts**, and **SME-Pinned 1:1:1 Mappings**.
   - Use the auto-refresh cadence selector (`30s` / `5m` / `15m` / `Paused`) or click **`Sync Live Now`** to trigger `POST /api/sync`.

2. **Unified Policy Filter Hub**
   - **Quick Filters:** `New Policies Only`, `Updated <= 24h`, `90d SLA T-14d / Expired`, `SME Pinned 1:1:1`.
   - **5-Step Daily CCR Review Pipeline:** Filter directly by lifecycle review stage.
   - **Granular Dropdowns:** Filter by **Policy Created (`1d–365d`)**, **Last Policy Update (`1d–365d`)**, **Policy Severity**, **Wiz Issue Generation**, **Cloud Provider (`AWS` / `Azure` / `GCP` / `All Wiz`)**, **90d SLA Status**, **Compliance Framework**, and **Role Owner**.

3. **5-Column Governance Crosswalk Table**
   - **Column 1 — `Tier & Action`:** Color-coded match tier, `SME Pinned` badge, and prominent **`Inspect Rule`** button.
   - **Column 2 — `Wiz CCR · Primary Enforcer (L3)`:** Wiz Policy Name at top, color-coded by posture:
     - **Indigo:** Security Graph Active & Issue Generation Enabled
     - **Amber:** Configure Issue Generation
     - **Rose:** Missing Wiz CCR / Custom OPA Rego Gap
     - Includes `NEW POLICY` / `UPDATED` / `BASELINE` badge plus **Created** and **Last Update** timestamps directly underneath.
   - **Column 3 — `Native Cloud Policy & Cross-Cloud Parity`:** Shows the pertinent native cloud policy (`AWS · AWS Config / SCP`, `AZURE · Azure Policy`, or `GCP · GCP Org Policy / Cloud Armor`) with its timestamps, followed by the correlated counterpart cloud policy card underneath.
   - **Column 4 — `IaC Gates · Checkov L1 ⇄ Sentinel L2`:** Displays IaC policy name, Checkov ID, Sentinel enforcement level, gap direction (`Wiz → Sentinel` or `Sentinel → Wiz`), compliance frameworks, and IaC timestamps.
   - **Column 5 — `SDLC Owner, Ticket & 90d SLA`:** Assigned role owner, ServiceNow/Jira ticket, disposition, and 90-day reassessment countdown (`T-14d Reminder`, `T-7d Escalation`, `T-0 EXPIRED`).

4. **Rule Inspector & Code Drawer (`Inspect Rule`)**
   - Compare Native vs. Correlated Cloud policies side-by-side.
   - Update SDLC disposition, change/exception ticket, and next periodic review date.
   - Pin a deterministic SME-verified 1:1:1 mapping (`100%` confidence).
   - Copy ready-to-deploy **Checkov YAML (L1)**, **HashiCorp Sentinel (L2)**, and **Wiz OPA Rego (L3)** snippets.

5. **Workbench Tabs**
   - **Tab 1 (`Governance Crosswalk`):** Primary 5-column interactive table and filter hub.
   - **Tab 2 (`Live Engine & GitOps Registries`):** Upload local JSON snapshots or export updated `config/verified_mappings.json` and `data/exceptions_registry.json` for PR review.
   - **Tab 3 (`Gap Scaffolding Studio`):** Inspect, copy, or download auto-scaffolded `.yaml`, `.sentinel`, and `.rego` policy drafts + test stubs.
   - **Tab 4 (`Delta Digest, 90d SLA & Evidence`):** View/copy `reports/daily_delta_digest.md`, inspect 30-day parity trends (`data/metrics_history.jsonl`), and generate/download `reports/audit_evidence_manifest.json` (SHA-256 checksums).

---

## 4. Key Output Files & GitOps Registries

| File | Purpose |
| --- | --- |
| `config/custom_taxonomy.json` | AWS/Azure/GCP resource mapping taxonomy and similarity weights |
| `config/verified_mappings.json` | Human-owned SME-pinned deterministic 1:1:1 mappings (locked to 100%) |
| `data/exceptions_registry.json` | Human-owned rule exceptions, tickets, approvers, and 90-day review dates |
| `data/baseline_sdlc_audit.json` | Machine-generated daily audit baseline snapshot |
| `data/metrics_history.jsonl` | Append-only 30-day multi-cloud parity KPI trend log |
| `policies/{checkov,sentinel,wiz_rego}/drafts/` | Auto-scaffolded draft policy files and test stubs for open gaps |
| `reports/sdlc_cloud_policy_governance_audit.csv` | Full SDLC audit ledger export (CSV) |
| `reports/interactive_mapping_report.html` | Standalone shareable executive HTML report |
| `reports/daily_delta_digest.md` | Delta-only Markdown briefing for PR descriptions & Slack/Teams |
| `reports/audit_evidence_manifest.json` | SHA-256 cryptographic manifest of all generated audit artifacts |

---

## 5. Verification & Unit Tests

Run the built-in unit, schema, multi-cloud parity, and security hygiene test suite at any time:

```bash
python3 run_live_workbench.py --once
python3 -m unittest discover -s tests -p "test_*.py" -v
```

For configuring live cloud credentials and GitHub Actions automation, see **`docs/LIVE_FEEDS_SETUP_GUIDE.md`**.
