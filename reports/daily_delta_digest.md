# Daily Multi-Cloud Policy Governance Delta Digest (2026-12-08 01:31 UTC)

- **Schema Version:** `8.0.0-Automated-GitOps-Governance`
- **3-Layer Parity:** **3/6 (50.0%)** · **SME Pinned 1:1:1:** 2
- **New Policies Detected:** 2 · **24h Intake / Updated / Drift:** 5
- **Open Bidirectional Gaps:** 3
- **90-Day Reassessment Escalations (<=14d or Expired):** 1

## Actionable 24h Intake, New Policies & Drift Queue
- **[AZURE] `StorageAccount-001`** (HIGH) — Updated CCR (24h Daily) · Last Updated: `2026-12-08T06:15:00Z` · Owner: *Pending Policies Review (Policy Review Lead)*
- **[AWS] `S3Bucket-004`** (CRITICAL) — Updated CCR (24h Daily) · Last Updated: `2026-12-07T11:00:00Z` · Owner: *Pending Policies Review (Policy Review Lead)*
- **[GCP] `GCSBucket-001`** (CRITICAL) — Updated CCR (24h Daily) · Last Updated: `2026-12-08T06:00:00Z` · Owner: *Pending Policies Review (Policy Review Lead)*
- [NEW POLICY] **[AWS] `RDS-011`** (HIGH) — New CCR (24h Daily) · Last Updated: `2026-12-08T05:30:00Z` · Owner: *Approved Exception (Policies Review - Policy Review Lead)*
- [NEW POLICY] **[GCP] `CloudArmor-001`** (HIGH) — New CCR (24h Daily) · Last Updated: `2026-12-08T04:50:00Z` · Owner: *Pending Policies Review (Policy Review Lead)*

## 90-Day Reassessment Escalation Ladder (T-14d / T-7d / T-0)
- **Reminder Due (T-10d)** — `[AWS] fin-sentinel-aws-mandatory-cost-tags` (Review: `2026-12-18`, Ticket: `SNOW-REQ0088412`, Owner: *Pending Custom Rule Management (Custom Rule Engineering Lead)*)

## Open Bidirectional Gaps (Auto-Scaffolded for Custom Rule Engineering Lead)
- **Sentinel -> Wiz Gap (Missing Wiz CCR)** — `[AWS] Require Bank CostCenter, DataClassification, and AppID tags on all AWS resources` · L1: `CKV2_CUSTOM_AWS_REQUIRE_BANK_COSTC` · Ticket: `SNOW-REQ0088412`
- **Wiz -> Sentinel Gap (Missing Sentinel Policy)** — `[AWS] [Missing HashiCorp Sentinel] RDS DB instance storage encryption should be enabled with KMS CMK` · L1: `CKV_AWS_16` · Ticket: `SNOW-CHG0094120`
- **Wiz -> Sentinel Gap (Missing Sentinel Policy)** — `[GCP] [Missing HashiCorp Sentinel] External HTTP(S) Load Balancer backend should attach a Cloud Armor security policy` · L1: `CKV_GCP_73` · Ticket: `Create Team Issue: Author GCP HashiCorp Sentinel Policy (google_compute_security_policy)`
