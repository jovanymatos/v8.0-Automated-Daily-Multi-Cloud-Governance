# Multi-Cloud Policy Governance Workbench (v8.0 Automated GitOps)

Enterprise Policy-as-Code 1:1:1 Tri-Mapping, Native Cloud Policy Comparison, Cross-Cloud Correlation, Automated Gap Scaffolding, and Live Daily SDLC Audit Governance across **Amazon Web Services (AWS)**, **Microsoft Azure**, and **Google Cloud Platform (GCP)**.

---

## 1. What This Workbench Does

This workbench gives cloud security engineers, reviewers, and auditors a single live pane of glass across all three enforcement layers and all three major cloud providers:

- **Primary Runtime Enforcer — Wiz CCR & OPA Rego (Layer 3):** Tracks built-in Wiz Cloud Configuration Rules (CCRs), custom Wiz OPA Rego rules, Security Graph linkage, and Wiz Issue Generation posture.
- **Pre-Deployment IaC Gates — Checkov (Layer 1) ⇄ HashiCorp Sentinel (Layer 2):** Correlates every Wiz CCR to its shift-left CI/PR static scan (`Checkov`) and Terraform Enterprise/HCP Terraform policy gate (`HashiCorp Sentinel`), flagging both **Wiz → Sentinel** (missing IaC gate) and **Sentinel → Wiz** (missing runtime Rego drift check) gaps.
- **Native Cloud Policy Comparison & Cross-Cloud Parity (AWS ⇄ Azure ⇄ GCP):** Maps each Wiz CCR to its pertinent native cloud policy (**AWS Config / SCP**, **Azure Policy**, or **GCP Org Policy / Cloud Armor / SCC**) and correlates it to the equivalent control on the counterpart cloud.
- **Policy Lifecycle & 90-Day SLA Governance:** Tracks **Policy Created**, **Last Policy Update**, **New Policies**, **SME-Pinned 1:1:1 Mappings** (`config/verified_mappings.json`), human-owned rule exceptions (`data/exceptions_registry.json`), and a 90-day reassessment escalation ladder (`T-14d Reminder`, `T-7d Escalation`, `T-0 EXPIRED`) with role-based ownership (`Policy Review Lead`, `Custom Rule Engineering Lead`, `Cloud Security Governance Board`).
- **Automated Gap Scaffolding & SHA-256 Audit Evidence:** Automatically scaffolds draft `.yaml` (Checkov), `.sentinel` + `pass.hcl` (Sentinel), and `.rego` + `_test.rego` (Wiz OPA Rego) files into `policies/*/drafts/`, logs 30-day parity telemetry (`data/metrics_history.jsonl`), and signs deliverables with a **SHA-256 Audit Evidence Manifest** (`reports/audit_evidence_manifest.json`).

---

## 2. How to Use the Workbench

### Option A: Live Auto-Running Workbench Server (Recommended)
Starts the zero-dependency Python HTTP server, immediately executes a policy sync (`--sync-all-daily` when credentials are set, or `--demo` offline fallback), schedules automatic background syncs, and exposes `/api/status` and `/api/sync` for live UI refreshes:

```bash
python3 run_live_workbench.py --port 8080 --interval-minutes 60
```

Open `http://127.0.0.1:8080/` in your browser (automatically redirects to `azure_wiz_mapping_analyzer.html`).

### Option B: Standalone Browser Mode (Offline / Air-Gapped)
Open `azure_wiz_mapping_analyzer.html` directly in any browser (zero external chart dependencies; supports Light/Dark theme switching).

### Daily Analyst & SME Workflow Inside the Workbench
1. **Monitor Live Auto-Sync Strip (Top):** View Wiz CCR coverage, New Policies count, 90-day SLA alerts, SME-Pinned count, live countdown timer (`30s` / `5m` / `15m` / `Paused`), and click **`Sync Live Now`** for an on-demand pull.
2. **Filter in the Unified Policy Filter Hub:** Use **Quick Filters** (`New Policies Only`, `Updated <= 24h`, `90d SLA T-14d / Expired`, `SME Pinned 1:1:1`), the **5-Step Daily CCR Review Pipeline**, or granular dropdowns for **Policy Created (`1d–365d`)**, **Last Policy Update (`1d–365d`)**, **Policy Severity**, **Wiz Issue Generation**, **Cloud Provider (`AWS` / `Azure` / `GCP` / `All Wiz`)**, **90d SLA**, **Framework**, and **Role Owner**.
3. **Review the 5-Column Crosswalk Table (Policy Created & Last Update under each respective policy column):**
   - **Col 1 (`Tier & Action`)**: Color-coded match tier, `SME Pinned` badge, and prominent **`Inspect Rule`** button.
   - **Col 2 (`Wiz CCR · Primary Enforcer (L3)`)**: Wiz Policy Name at top, color-coded by Wiz posture (Indigo = Graph Active, Amber = Configure Issue Gen, Rose = Missing Wiz CCR / Rego Gap), with Wiz `NEW POLICY`/`UPDATED`/`BASELINE` badge and `Created` & `Updated` timestamps directly underneath.
   - **Col 3 (`Native Cloud Policy & Cross-Cloud Parity`)**: Native cloud policy at top marked with pertinent cloud (`AWS · AWS Config / SCP`, `AZURE · Azure Policy`, or `GCP · GCP Org Policy / Cloud Armor`) + its `Created` & `Updated` timestamps, followed by the correlated counterpart cloud policy card and its timestamps underneath.
   - **Col 4 (`IaC Gates · Checkov L1 ⇄ Sentinel L2`)**: IaC Policy Name at top with Checkov ID, Sentinel enforcement level, gap direction, compliance frameworks, and IaC `Created` & `Updated` timestamps directly underneath.
   - **Col 5 (`SDLC Owner, Ticket & 90d SLA`)**.
4. **Inspect, Pin & Copy Code:** Click **`Inspect Rule`** on any row (in Column 1) to compare Native vs. Correlated Cloud policies side-by-side, update SDLC disposition/ticket/review date, pin a verified 1:1:1 mapping (`100%`), and copy ready-to-deploy **Checkov YAML**, **HashiCorp Sentinel**, and **Wiz OPA Rego** code.
5. **Export GitOps Registries & Audit Evidence:**
   - **Tab 2 (`Live Engine & GitOps Registries`):** Upload raw JSON snapshots or export updated `config/verified_mappings.json` and `data/exceptions_registry.json`.
   - **Tab 3 (`Gap Scaffolding Studio`):** Copy or download generated `.sentinel` / `.rego` policy drafts.
   - **Tab 4 (`Delta Digest, 90d SLA & Evidence`):** Copy the Markdown delta digest and compute/download the **SHA-256 Audit Evidence Manifest**.

---

## 3. Engineer Setup Guide: Configuring Live Policy Feeds per Cloud Provider

The CLI (`azure_to_wiz_mapper.py --sync-all-daily`) automatically detects which cloud credentials are configured in your environment or GitHub Actions runner and pulls live policies from every configured provider.

> **Security Rule:** Never hardcode credentials, tokens, or secrets in repository files. Always use short-lived OIDC / Workload Identity Federation tokens in CI/CD or local environment variables (`.env` is gitignored).

### 3.1 Wiz (Primary CCR Enforcer — AWS, Azure & GCP)
Pulls built-in CCRs, custom OPA Rego rules, severity, timestamps, Issue Generation status, and Security Graph linkage via the Wiz GraphQL API.

1. In the **Wiz Console**, go to **Settings → Access Management → Service Accounts** and create a read-only **Custom Integration (GraphQL API)** service account.
2. Assign minimal read-only permissions:
   - `read:cloud_configuration`
   - `read:controls`
   - `read:security_frameworks`
3. Export environment variables (or save as **GitHub Repository Secrets**):
   ```bash
   export WIZ_API_URL="https://api.<tenant>.app.wiz.io/graphql"
   export WIZ_AUTH_URL="https://auth.app.wiz.io/oauth/token"
   export WIZ_CLIENT_ID="<wiz-service-account-client-id>"
   export WIZ_CLIENT_SECRET="<wiz-service-account-client-secret>"
   ```

---

### 3.2 Amazon Web Services (AWS) — Live Config Rules & Organizations SCPs
Pulls live `aws configservice describe-config-rules` and `aws organizations list-policies --filter SERVICE_CONTROL_POLICY`.

1. **Create a Read-Only IAM Policy** with these permissions:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "config:DescribeConfigRules",
           "organizations:ListPolicies",
           "organizations:DescribePolicy"
         ],
         "Resource": "*"
       }
     ]
   }
   ```
2. **GitHub Actions OIDC (Recommended):** Create an IAM Role trusting `token.actions.githubusercontent.com` scoped to your repository and branch (`main`), attach the policy above, and set GitHub **Repository Variables**:
   - `AWS_ROLE_ARN`: `arn:aws:iam::<account-id>:role/MultiCloudPolicySyncReadOnly`
   - `AWS_REGION`: `us-east-1` (or primary Config aggregator region)
3. **Local Engineer Test:**
   ```bash
   export AWS_PROFILE="<your-readonly-profile>"
   export AWS_REGION="us-east-1"
   python3 azure_to_wiz_mapper.py --live-aws --live-wiz --cloud-providers AWS
   ```

---

### 3.3 Microsoft Azure — Live Azure Policy Definitions (ARM)
Pulls live Azure Policy definitions at **Management Group** (recommended for enterprise scope) or **Subscription** scope via Azure ARM REST API / SDK.

1. **Create an Entra ID App Registration** (or User-Assigned Managed Identity) and add a **Federated Credential** for your GitHub repository (`main` branch / workflow).
2. **Assign Read-Only RBAC** at your target Management Group or Subscription:
   - Built-in role: **`Reader`** (or custom role with `Microsoft.Authorization/policyDefinitions/read` and `Microsoft.Authorization/policyAssignments/read`).
3. **Set GitHub Repository Variables:**
   - `AZURE_CLIENT_ID`: Application (client) ID
   - `AZURE_TENANT_ID`: Entra ID Tenant ID
   - `AZURE_SUBSCRIPTION_ID`: Target Subscription ID
   - `AZURE_MANAGEMENT_GROUP_ID` *(optional)*: Enterprise Management Group ID
4. **Local Engineer Test:**
   ```bash
   az login
   export AZURE_SUBSCRIPTION_ID="<subscription-id>"
   export AZURE_MANAGEMENT_GROUP_ID="<optional-mg-id>"
   python3 azure_to_wiz_mapper.py --live-azure --live-wiz --cloud-providers AZURE
   ```

---

### 3.4 Google Cloud Platform (GCP) — Live Org Policies, Cloud Armor & SCC SHA
Pulls live:
- **Organization Policy Constraints** (`orgpolicy.googleapis.com/v2`)
- **Cloud Armor WAF & DDoS Security Policies** (`compute.googleapis.com/compute/v1`)
- **Security Command Center (SCC) Security Health Analytics Custom Modules** (`securitycenter.googleapis.com/v1`)

1. **Enable Required GCP APIs** on your governance project:
   ```bash
   gcloud services enable orgpolicy.googleapis.com compute.googleapis.com securitycenter.googleapis.com
   ```
2. **Create a Read-Only Service Account** (e.g., `policy-governance-sync@<project-id>.iam.gserviceaccount.com`) and grant read-only IAM roles at the Organization (or Project) level:
   - `roles/orgpolicy.policyViewer` *(Organization Policies)*
   - `roles/compute.viewer` *(Cloud Armor Security Policies)*
   - `roles/securitycenter.settingsViewer` *(SCC SHA Custom Modules)*
3. **Configure Workload Identity Federation (WIF) for GitHub Actions** trusting `https://token.actions.githubusercontent.com` bound to your repository, and set **GitHub Repository Variables**:
   - `GCP_WORKLOAD_IDENTITY_PROVIDER`: `projects/<project-number>/locations/global/workloadIdentityPools/<pool>/providers/<provider>`
   - `GCP_SERVICE_ACCOUNT`: `policy-governance-sync@<project-id>.iam.gserviceaccount.com`
   - `GCP_ORG_ID`: `<12-digit-org-id>` *(for Org Policy & SCC org scope)*
   - `GCP_PROJECT_ID`: `<project-id>` *(for Cloud Armor & project-scoped policies)*
4. **Local Engineer Test:**
   ```bash
   gcloud auth login
   export GCP_ORG_ID="<your-gcp-org-id>"
   export GCP_PROJECT_ID="<your-gcp-project-id>"
   export GCP_ACCESS_TOKEN="$(gcloud auth print-access-token)"
   python3 azure_to_wiz_mapper.py --live-gcp --live-wiz --cloud-providers GCP
   ```

---

### 3.5 HCP Terraform / Terraform Enterprise — Live HashiCorp Sentinel Policies
Pulls `.sentinel` policies and enforcement levels directly from your Terraform organization.

1. Generate a read-only **Team API Token** with **Read Policy Sets** permission in HCP Terraform / TFE.
2. Set **GitHub Secret** `TFC_TOKEN` and **GitHub Variable** `TFC_ORG`.
3. **Local Engineer Test:**
   ```bash
   export TFC_TOKEN="<readonly-tfc-token>"
   export TFC_ORG="<your-tfc-org>"
   python3 azure_to_wiz_mapper.py --live-tfc --live-wiz --cloud-providers AZURE AWS GCP
   ```

---

## 4. Running Full Multi-Cloud Live Sync & Automated GitHub Actions

### Run All Configured Clouds Together (CLI)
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

### Automated Daily Cron (GitHub Actions — `06:15 UTC`)
Once the Secrets & Variables above are configured in **Settings → Secrets and variables → Actions**, [`.github/workflows/daily_multicloud_policy_sync.yml`](.github/workflows/daily_multicloud_policy_sync.yml) runs daily at `06:15 UTC` to:
1. Authenticate via OIDC / Workload Identity Federation to **AWS**, **Azure**, and **GCP**, plus **Wiz** and **HCP Terraform**.
2. Run `--sync-all-daily --scaffold-gaps --record-metrics` across all three clouds.
3. Run the unit & security hygiene test suite (`tests/test_v8_governance.py`).
4. Upload 90-day audit artifacts + the **SHA-256 Audit Evidence Manifest**.
5. Open a drift & gap-scaffolding PR with the Markdown delta digest, and create GitHub Issue escalations for any rule exceptions due within `<=7` days.

### Offline Verification & Unit Tests
```bash
python3 run_live_workbench.py --once
python3 -m unittest discover -s tests -p "test_*.py" -v
```

---

## 5. Repository Structure

```text
v7.0-Automated-Daily-Multi-Cloud-Governance/
├── README.md                                        # Workbench guide & per-cloud live feed setup
├── .gitignore                                       # Blocks secrets, tokens, .env, Terraform state
├── requirements.txt                                 # Optional cloud SDKs (core CLI is 100% Python stdlib)
├── azure_to_wiz_mapper.py                           # Multi-cloud (AWS, Azure, GCP) Daily Sync & Scaffolding CLI
├── run_live_workbench.py                            # Live Auto-Sync HTTP Server & Background Scheduler
├── azure_wiz_mapping_analyzer.html                  # Interactive v8.0 Governance Workbench (zero-CDN charts)
├── .github/
│   ├── CODEOWNERS                                   # Role-based PR approval gates
│   └── workflows/
│       ├── daily_multicloud_policy_sync.yml         # Daily 06:15 UTC AWS/Azure/GCP/Wiz/TFC sync workflow
│       └── ci_policy_and_schema_validation.yml      # PR/push CI schema, unit & hygiene validation
├── config/
│   ├── custom_taxonomy.json                         # AWS, Azure & GCP resource taxonomy & scoring weights
│   └── verified_mappings.json                       # SME-pinned deterministic 1:1:1 mappings (locked 100%)
├── data/
│   ├── baseline_sdlc_audit.json                     # Machine-generated daily audit snapshot
│   ├── exceptions_registry.json                     # Human-owned SDLC exception & ticket registry
│   └── metrics_history.jsonl                        # 30-day AWS/Azure/GCP parity trend log
├── policies/
│   ├── checkov/                                     # Layer 1: Custom Checkov YAML + auto-scaffolded drafts/
│   ├── sentinel/                                    # Layer 2: HashiCorp Sentinel (aws/azure/gcp) + drafts/
│   └── wiz_rego/                                    # Layer 3: Custom Wiz OPA Rego + drafts/
├── reports/
│   ├── sdlc_cloud_policy_governance_audit.csv       # Full SDLC audit ledger (CSV)
│   ├── interactive_mapping_report.html              # Standalone shareable interactive HTML report
│   ├── daily_delta_digest.md                        # Delta-only Markdown daily briefing
│   └── audit_evidence_manifest.json                 # SHA-256 signed audit evidence manifest
└── tests/
    └── test_v8_governance.py                        # Unit, schema, multi-cloud & hygiene test suite
```
