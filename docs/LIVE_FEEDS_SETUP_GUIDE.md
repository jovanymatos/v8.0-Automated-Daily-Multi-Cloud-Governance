# Live Policy Feeds Configuration Guide (AWS, Azure, GCP, Wiz & HCP Terraform)

This guide explains how to configure read-only live policy feeds for every supported cloud provider and policy platform, both for **local engineering runs** and for **automated daily GitHub Actions GitOps syncs** (`.github/workflows/daily_multicloud_policy_sync.yml`).

> **Security Rule:** Never hardcode API tokens, service account keys, or client secrets in repository files. Use **OIDC / Workload Identity Federation** in GitHub Actions and local environment variables (`.env` is gitignored) for developer testing.

---

## How Auto-Detection Works (`--sync-all-daily`)

When you run `python3 azure_to_wiz_mapper.py --sync-all-daily` (or `python3 run_live_workbench.py`), the engine automatically enables each live feed whose credentials are present in the environment:

| Feed | Triggered Automatically When Set | CLI Flag (Explicit) |
| --- | --- | --- |
| **Wiz CCR (L3)** | `WIZ_API_URL`, `WIZ_CLIENT_ID`, `WIZ_CLIENT_SECRET` | `--live-wiz` |
| **AWS Config & SCPs** | `AWS_ACCESS_KEY_ID` or `AWS_PROFILE` or `AWS_ROLE_ARN` | `--live-aws` |
| **Azure Policy (ARM)** | `AZURE_CLIENT_ID` or `AZURE_ACCESS_TOKEN` | `--live-azure` |
| **GCP Org Policy / Cloud Armor / SCC** | `GCP_ACCESS_TOKEN` or `GOOGLE_APPLICATION_CREDENTIALS` or `GCP_PROJECT_ID` or `GCP_ORG_ID` | `--live-gcp` |
| **HCP Terraform / TFE Sentinel (L2)** | `TFC_TOKEN` and `TFC_ORG` | `--live-tfc` |

---

## 1. Wiz (Primary CCR Enforcer — AWS, Azure & GCP)

Pulls built-in Cloud Configuration Rules (CCRs), custom OPA Rego rules, severity, Created/Updated timestamps, Issue Generation posture, and Security Graph linkage via the Wiz GraphQL API.

### Step 1: Create a Read-Only Wiz Service Account
1. In the **Wiz Console**, navigate to **Settings → Access Management → Service Accounts**.
2. Click **Add Service Account** and choose **Custom Integration (GraphQL API)**.
3. Assign minimal read-only scopes:
   - `read:cloud_configuration`
   - `read:controls`
   - `read:security_frameworks`
4. Record the **Client ID**, **Client Secret**, and tenant **GraphQL API Endpoint URL** (found under **Settings → Tenant Info**).

### Step 2: Configure Environment / GitHub Secrets
- **GitHub Repository Secrets** (`Settings → Secrets and variables → Actions → Secrets`):
  - `WIZ_API_URL`: `https://api.<tenant>.app.wiz.io/graphql`
  - `WIZ_AUTH_URL`: `https://auth.app.wiz.io/oauth/token` *(optional; defaults to this URL)*
  - `WIZ_CLIENT_ID`: `<wiz-service-account-client-id>`
  - `WIZ_CLIENT_SECRET`: `<wiz-service-account-client-secret>`

### Step 3: Local Test
```bash
export WIZ_API_URL="https://api.<tenant>.app.wiz.io/graphql"
export WIZ_AUTH_URL="https://auth.app.wiz.io/oauth/token"
export WIZ_CLIENT_ID="<wiz-client-id>"
export WIZ_CLIENT_SECRET="<wiz-client-secret>"

python3 azure_to_wiz_mapper.py --live-wiz --cloud-providers AZURE AWS GCP
```

---

## 2. Amazon Web Services (AWS) — AWS Config Rules & Organizations SCPs

Pulls live **AWS Config Rules** (`config:DescribeConfigRules`) and **AWS Organizations Service Control Policies** (`organizations:ListPolicies`, `organizations:DescribePolicy`).

### Step 1: Create a Read-Only IAM Policy
Create a customer-managed IAM policy (e.g., `MultiCloudPolicyGovernanceReadOnly`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadConfigRulesAndOrgSCPs",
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

> **Note:** `organizations:ListPolicies` and `organizations:DescribePolicy` require running against the AWS Organizations management account or a delegated administrator account. If run from a member account without Organizations access, Config Rules will still sync.

### Step 2: Configure GitHub Actions OIDC Role (Recommended)
1. In **AWS IAM → Identity providers**, ensure `https://token.actions.githubusercontent.com` is registered with audience `sts.amazonaws.com`.
2. Create an IAM Role (e.g., `MultiCloudPolicySyncReadOnly`) with this trust policy (replace `<account-id>`, `<org>`, and `<repo>`):
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Principal": {
           "Federated": "arn:aws:iam::<account-id>:oidc-provider/token.actions.githubusercontent.com"
         },
         "Action": "sts:AssumeRoleWithWebIdentity",
         "Condition": {
           "StringEquals": {
             "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
           },
           "StringLike": {
             "token.actions.githubusercontent.com:sub": "repo:<org>/<repo>:ref:refs/heads/main"
           }
         }
       }
     ]
   }
   ```
3. Attach `MultiCloudPolicyGovernanceReadOnly` to the role.
4. Set **GitHub Repository Variables**:
   - `AWS_ROLE_ARN`: `arn:aws:iam::<account-id>:role/MultiCloudPolicySyncReadOnly`
   - `AWS_REGION`: `us-east-1` *(or your primary AWS Config aggregator region)*

### Step 3: Local Test
```bash
export AWS_PROFILE="<your-readonly-profile>"
export AWS_REGION="us-east-1"

python3 azure_to_wiz_mapper.py --live-aws --aws-region "$AWS_REGION" --live-wiz --cloud-providers AWS
```
*(Works with `boto3` from `requirements.txt` or falls back to the `aws` CLI if installed.)*

---

## 3. Microsoft Azure — Azure Policy Definitions (ARM)

Pulls live **Azure Policy Definitions** at **Management Group** scope (recommended for enterprise-wide governance) or **Subscription** scope via Azure ARM REST API / `azure-mgmt-resource`.

### Step 1: Create Entra ID App Registration & Federated Credential
1. In **Microsoft Entra ID → App registrations**, create an application (e.g., `multicloud-policy-governance-sync`).
2. Under **Certificates & secrets → Federated credentials**, click **Add credential**:
   - Scenario: **GitHub Actions deploying Azure resources**
   - Organization / Repository: `<org>/<repo>`
   - Entity type: **Branch** → `main`

### Step 2: Assign Read-Only RBAC
Assign one of the following at your target **Management Group** or **Subscription**:
- Built-in role: **`Reader`**
- Or a custom role containing only:
  - `Microsoft.Authorization/policyDefinitions/read`
  - `Microsoft.Authorization/policyAssignments/read`

### Step 3: Configure GitHub Repository Variables
- `AZURE_CLIENT_ID`: Entra ID Application (client) ID
- `AZURE_TENANT_ID`: Entra ID Directory (tenant) ID
- `AZURE_SUBSCRIPTION_ID`: Target Subscription ID
- `AZURE_MANAGEMENT_GROUP_ID` *(optional)*: Enterprise Management Group ID (takes precedence over subscription scope when set)

### Step 4: Local Test
```bash
az login
export AZURE_SUBSCRIPTION_ID="<subscription-id>"
export AZURE_MANAGEMENT_GROUP_ID="<optional-mg-id>"
# Optional if running without Azure Python SDK (zero-dependency REST fallback):
export AZURE_ACCESS_TOKEN="$(az account get-access-token --resource https://management.azure.com --query accessToken -o tsv)"

python3 azure_to_wiz_mapper.py --live-azure --live-wiz --cloud-providers AZURE
```

---

## 4. Google Cloud Platform (GCP) — Org Policy v2, Cloud Armor WAF & SCC SHA

Pulls live policies from three Google Cloud services:
1. **Organization Policy Constraints** (`orgpolicy.googleapis.com/v2`)
2. **Cloud Armor WAF & DDoS Security Policies** (`compute.googleapis.com/compute/v1`)
3. **Security Command Center (SCC) Security Health Analytics Custom Modules** (`securitycenter.googleapis.com/v1`)

### Step 1: Enable Required GCP APIs
```bash
gcloud services enable \
  orgpolicy.googleapis.com \
  compute.googleapis.com \
  securitycenter.googleapis.com \
  --project="<governance-project-id>"
```

### Step 2: Create a Read-Only Service Account & Grant IAM Roles
```bash
export GCP_PROJECT_ID="<governance-project-id>"
export GCP_ORG_ID="<12-digit-org-id>"
export SA_NAME="policy-governance-sync"
export SA_EMAIL="${SA_NAME}@${GCP_PROJECT_ID}.iam.gserviceaccount.com"

gcloud iam service-accounts create "$SA_NAME" \
  --project="$GCP_PROJECT_ID" \
  --display-name="Multi-Cloud Policy Governance Sync (Read-Only)"

# Organization-level read-only bindings (or substitute projects add-iam-policy-binding for project-only scope)
gcloud organizations add-iam-policy-binding "$GCP_ORG_ID" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/orgpolicy.policyViewer"

gcloud organizations add-iam-policy-binding "$GCP_ORG_ID" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/compute.viewer"

gcloud organizations add-iam-policy-binding "$GCP_ORG_ID" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/securitycenter.settingsViewer"
```

### Step 3: Configure Workload Identity Federation (WIF) for GitHub Actions
1. Create a Workload Identity Pool and OIDC Provider trusting `https://token.actions.githubusercontent.com` restricted to `assertion.repository == '<org>/<repo>'`.
2. Grant `roles/iam.workloadIdentityUser` on `${SA_EMAIL}` to the WIF principal set for your repository.
3. Set **GitHub Repository Variables**:
   - `GCP_WORKLOAD_IDENTITY_PROVIDER`: `projects/<project-number>/locations/global/workloadIdentityPools/<pool>/providers/<provider>`
   - `GCP_SERVICE_ACCOUNT`: `policy-governance-sync@<project-id>.iam.gserviceaccount.com`
   - `GCP_ORG_ID`: `<12-digit-org-id>` *(required for Org Policy & SCC organization scope)*
   - `GCP_PROJECT_ID`: `<project-id>` *(required for Cloud Armor & project-scoped Org Policies)*

### Step 4: Local Test
```bash
gcloud auth login
export GCP_ORG_ID="<your-gcp-org-id>"
export GCP_PROJECT_ID="<your-gcp-project-id>"
export GCP_ACCESS_TOKEN="$(gcloud auth print-access-token)"

python3 azure_to_wiz_mapper.py --live-gcp --live-wiz --cloud-providers GCP
```

---

## 5. HCP Terraform / Terraform Enterprise — HashiCorp Sentinel (Layer 2)

Pulls live `.sentinel` policies, policy sets, and enforcement levels (`advisory`, `soft-mandatory`, `hard-mandatory`).

### Step 1: Create a Read-Only Team API Token
1. In **HCP Terraform** (or self-hosted **Terraform Enterprise**), open **Organization Settings → Teams**.
2. Create or select a read-only governance team with **Read Policy Sets** permission and generate a **Team API Token**.

### Step 2: Configure GitHub Secret & Variable
- **GitHub Secret:** `TFC_TOKEN`
- **GitHub Variable:** `TFC_ORG`

### Step 3: Local Test
```bash
export TFC_TOKEN="<readonly-tfc-token>"
export TFC_ORG="<your-tfc-org>"

# For HCP Terraform (default https://app.terraform.io):
python3 azure_to_wiz_mapper.py --live-tfc --live-wiz --cloud-providers AZURE AWS GCP

# For self-hosted Terraform Enterprise:
python3 azure_to_wiz_mapper.py --live-tfc --tfc-url "https://tfe.example.internal" --tfc-org "$TFC_ORG" --live-wiz
```

---

## 6. GitHub Actions Daily Automation Checklist (`06:15 UTC`)

Configure these under **GitHub Repository → Settings → Secrets and variables → Actions**:

### Repository Secrets
| Secret Name | Provider | Required? |
| --- | --- | --- |
| `WIZ_API_URL` | Wiz | Required for live mode |
| `WIZ_AUTH_URL` | Wiz | Optional (defaults to `https://auth.app.wiz.io/oauth/token`) |
| `WIZ_CLIENT_ID` | Wiz | Required for live mode |
| `WIZ_CLIENT_SECRET` | Wiz | Required for live mode |
| `TFC_TOKEN` | HCP Terraform / TFE | Optional (enables live Sentinel feed) |

### Repository Variables
| Variable Name | Provider | Required? |
| --- | --- | --- |
| `AWS_ROLE_ARN` | AWS | Optional (enables AWS OIDC + Config/SCP feed) |
| `AWS_REGION` | AWS | Optional (defaults to `us-east-1`) |
| `AZURE_CLIENT_ID` | Azure | Optional (enables Azure OIDC + ARM Policy feed) |
| `AZURE_TENANT_ID` | Azure | Required if `AZURE_CLIENT_ID` is set |
| `AZURE_SUBSCRIPTION_ID` | Azure | Required if `AZURE_CLIENT_ID` is set |
| `AZURE_MANAGEMENT_GROUP_ID` | Azure | Optional (overrides subscription scope) |
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | GCP | Optional (enables GCP WIF + Org Policy/Cloud Armor/SCC feed) |
| `GCP_SERVICE_ACCOUNT` | GCP | Required if `GCP_WORKLOAD_IDENTITY_PROVIDER` is set |
| `GCP_ORG_ID` | GCP | Optional (enables org-level Org Policy & SCC SHA feed) |
| `GCP_PROJECT_ID` | GCP | Optional (enables Cloud Armor & project-level Org Policy feed) |
| `TFC_ORG` | HCP Terraform / TFE | Required if `TFC_TOKEN` is set |

### What the Daily Workflow Does Automatically
1. Runs daily at **`06:15 UTC`** (or manually via **Actions → Daily Multi-Cloud Policy Governance Sync → Run workflow**).
2. Authenticates via OIDC/WIF to every configured cloud provider and pulls live policies.
3. Updates `data/baseline_sdlc_audit.json`, `data/metrics_history.jsonl`, `reports/*`, and scaffolds any new gap drafts in `policies/*/drafts/`.
4. Runs `tests/test_v8_governance.py` to enforce schema and security hygiene.
5. Uploads a 90-day audit artifact bundle including the SHA-256 `reports/audit_evidence_manifest.json`.
6. Opens a PR on branch `chore/daily-policy-sync-YYYY-MM-DD` with `reports/daily_delta_digest.md` as the PR body whenever drift or new drafts occur.
7. Opens a GitHub Issue escalation if any rule exception is `<= 7` days from its 90-day reassessment date or expired (`T-0`).

---

## 7. Quick Troubleshooting

- **Workflow runs in `--demo` mode instead of live mode:** Verify `WIZ_API_URL`, `WIZ_CLIENT_ID`, and `WIZ_CLIENT_SECRET` are saved under **Secrets** (not Variables) with no trailing whitespace.
- **AWS SCPs missing while Config Rules work:** Confirm the assumed IAM role runs in the AWS Organizations management account or a delegated administrator account with `organizations:ListPolicies` and `organizations:DescribePolicy`.
- **Azure Policy returns 403:** Confirm the Entra ID App Registration has `Reader` (or `Microsoft.Authorization/policyDefinitions/read`) on the exact Management Group or Subscription ID configured.
- **GCP returns 403 / API not enabled:** Confirm `orgpolicy.googleapis.com`, `compute.googleapis.com`, and `securitycenter.googleapis.com` are enabled and `GCP_ACCESS_TOKEN` is fresh (tokens expire after 1 hour; refresh with `gcloud auth print-access-token`).
- **Local Workbench UI doesn't refresh live:** Ensure you started the server with `python3 run_live_workbench.py` and opened `http://127.0.0.1:8080/` rather than opening the `.html` file via `file://`.
