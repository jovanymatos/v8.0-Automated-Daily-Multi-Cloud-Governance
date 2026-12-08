import json
import os
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

import azure_to_wiz_mapper as mapper


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestV8GovernanceEngine(unittest.TestCase):
    def test_custom_taxonomy_and_registries_valid_json(self):
        for rel in (
            "config/custom_taxonomy.json",
            "config/verified_mappings.json",
            "data/exceptions_registry.json",
        ):
            full = os.path.join(REPO_ROOT, rel)
            self.assertTrue(os.path.isfile(full), f"Missing required registry: {rel}")
            with open(full, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertIn("schema_version", data)

    def test_demo_pinning_exceptions_and_sla_escalation(self):
        raw_pols, raw_wiz = mapper.get_demo_datasets()
        pol_records = mapper.parse_policy_controls(raw_pols)
        wiz_records = mapper.parse_wiz_rules(raw_wiz, since_days=1)

        mappings = mapper.build_bidirectional_mappings(pol_records, wiz_records, min_threshold=0.42, reassessment_days=90)
        mappings = mapper.apply_verified_mappings_and_exceptions(
            mappings,
            os.path.join(REPO_ROOT, "config/verified_mappings.json"),
            os.path.join(REPO_ROOT, "data/exceptions_registry.json"),
        )

        self.assertEqual(len(mappings), 6)
        clouds_present = {m.cloud_provider for m in mappings}
        self.assertEqual(clouds_present, {"AWS", "AZURE", "GCP"})
        pinned = [m for m in mappings if m.mapping_pinned]
        self.assertEqual(len(pinned), 2)
        for p in pinned:
            self.assertEqual(p.confidence_score, 1.0)
            self.assertIn("SME Pinned", p.mapping_tier)

        by_guid = {m.azure_policy_guid: m for m in mappings}
        self.assertEqual(by_guid["MISSING-SENTINEL-RDS-011"].team_action_ticket, "SNOW-CHG0094120")
        self.assertEqual(by_guid["fin-sentinel-aws-mandatory-cost-tags"].team_action_ticket, "SNOW-REQ0088412")
        self.assertIn("Reminder Due", by_guid["fin-sentinel-aws-mandatory-cost-tags"].reassessment_sla_status)
        self.assertIn("GCSBucket-001", {m.wiz_short_id for m in mappings})
        self.assertIn("CloudArmor-001", {m.wiz_short_id for m in mappings})
        for m in mappings:
            self.assertTrue(m.native_cloud_engine)
            self.assertTrue(m.native_cloud_policy_name)
            self.assertIn(m.cross_cloud_provider, ("AWS", "AZURE", "GCP"))
            self.assertNotEqual(m.cross_cloud_provider, m.cloud_provider)
            self.assertTrue(m.cross_cloud_policy_name)

    def test_new_policy_and_last_update_tracking(self):
        raw_pols, raw_wiz = mapper.get_demo_datasets()
        mappings = mapper.build_bidirectional_mappings(
            mapper.parse_policy_controls(raw_pols),
            mapper.parse_wiz_rules(raw_wiz, since_days=1),
        )
        # Simulate a prior baseline containing only the first record so the rest are newly detected
        with tempfile.TemporaryDirectory() as tmp:
            baseline_file = os.path.join(tmp, "baseline.json")
            first = mappings[0]
            with open(baseline_file, "w", encoding="utf-8") as bf:
                json.dump(
                    {
                        "mappings": [
                            {
                                "cloud_provider": first.cloud_provider,
                                "azure_policy_guid": first.azure_policy_guid,
                                "wiz_short_id": first.wiz_short_id,
                                "shared_controls": first.shared_controls,
                                "wiz_severity": first.wiz_severity,
                                "wiz_updated_at": first.wiz_updated_at,
                                "last_policy_update_at": first.wiz_updated_at,
                            }
                        ]
                    },
                    bf,
                )
            checked = mapper.apply_baseline_diff_and_expiration_check(mappings, baseline_file)
            self.assertFalse(checked[0].is_new_policy)
            self.assertTrue(checked[0].last_policy_update_at.endswith("Z"))
            self.assertTrue(checked[1].is_new_policy)
            self.assertTrue(checked[1].last_policy_update_at.endswith("Z"))

    def test_expired_exception_flags_t0(self):
        raw_pols, raw_wiz = mapper.get_demo_datasets()
        mappings = mapper.build_bidirectional_mappings(
            mapper.parse_policy_controls(raw_pols),
            mapper.parse_wiz_rules(raw_wiz, since_days=1),
        )
        yesterday = (datetime.now(timezone.utc).date() - timedelta(days=2)).strftime("%Y-%m-%d")
        mappings[0].next_periodic_review_date = yesterday
        updated = mapper.apply_verified_mappings_and_exceptions(mappings, None, None)
        self.assertTrue(updated[0].reassessment_sla_status.startswith("EXPIRED"))
        self.assertIn("EXPIRED:", updated[0].sdlc_governance_stage)

    def test_scaffold_gaps_and_evidence_manifest(self):
        raw_pols, raw_wiz = mapper.get_demo_datasets()
        mappings = mapper.build_bidirectional_mappings(
            mapper.parse_policy_controls(raw_pols),
            mapper.parse_wiz_rules(raw_wiz, since_days=1),
        )
        with tempfile.TemporaryDirectory() as tmp:
            created = mapper.scaffold_gap_policies(mappings, policies_root=os.path.join(tmp, "policies"))
            self.assertGreaterEqual(len(created), 4)
            self.assertTrue(any(p.endswith(".sentinel") for p in created))
            self.assertTrue(any(p.endswith(".rego") for p in created))
            self.assertTrue(any(p.endswith(".yaml") for p in created))

            digest_path = os.path.join(tmp, "digest.md")
            mapper.write_delta_digest_markdown(mappings, digest_path)
            self.assertTrue(os.path.isfile(digest_path))

            manifest_path = os.path.join(tmp, "manifest.json")
            manifest = mapper.export_audit_evidence_manifest([digest_path] + created, manifest_path)
            self.assertEqual(manifest["artifact_count"], len(created) + 1)
            for item in manifest["artifacts"]:
                self.assertEqual(len(item["sha256"]), 64)

    def test_security_and_pii_hygiene_across_repo(self):
        secret_patterns = [
            re.compile(r"AKIA[0-9A-Z]{16}"),
            re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
            re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----"),
        ]
        for root, dirs, files in os.walk(REPO_ROOT):
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv", "venv")]
            for fn in files:
                if fn.endswith((".pdf", ".png", ".jpg", ".pyc")):
                    continue
                full = os.path.join(root, fn)
                with open(full, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                for rx in secret_patterns:
                    self.assertIsNone(rx.search(content), f"Potential secret match in {full}")

    def test_live_workbench_controller_sync(self):
        import run_live_workbench as live_wb

        controller = live_wb.LiveSyncController(since_days=1, reassessment_days=90, scaffold_gaps=True, force_demo=True)
        result = controller.run_sync()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["mode"], "demo")
        self.assertEqual(result["sync_count"], 1)
        self.assertTrue(str(result["last_synced_at"]).endswith("Z"))


if __name__ == "__main__":
    unittest.main()
