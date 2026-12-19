"""Unit tests for pp33_compliance catalog, models, and assessment engine."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from pp33_compliance import (
    DEFAULT_CONTROLS,
    WIB_TZ,
    AssessmentEntry,
    ComplianceStatus,
    Severity,
    StartupProfile,
    assess_compliance,
    calculate_countdown,
    create_starter_assessment,
    evaluate_dpo_requirement,
    export_json_report,
    export_markdown_report,
    filter_applicable_controls,
    get_control_by_id,
    load_assessment_json,
    save_assessment_json,
)


class TestCatalog(unittest.TestCase):
    def test_default_controls_integrity(self) -> None:
        self.assertEqual(len(DEFAULT_CONTROLS), 18)
        ids = [c.id for c in DEFAULT_CONTROLS]
        self.assertEqual(len(ids), len(set(ids)))
        for ctrl in DEFAULT_CONTROLS:
            self.assertTrue(ctrl.id.startswith("PP33-"))
            self.assertIn(ctrl.sprint_week, {1, 2, 3, 4})
            self.assertGreater(ctrl.estimated_hours, 0)
            self.assertTrue(ctrl.title)
            self.assertTrue(ctrl.title_id)
            self.assertTrue(ctrl.uu_pdp_ref)
            self.assertTrue(ctrl.evidence_required)
            self.assertTrue(ctrl.remediation_steps)

    def test_get_control_by_id_normalizes_input(self) -> None:
        ctrl = get_control_by_id("  pp33-08 ")
        self.assertEqual(ctrl.id, "PP33-08")
        self.assertEqual(ctrl.severity, Severity.CRITICAL)

    def test_get_control_by_id_raises_for_unknown(self) -> None:
        with self.assertRaises(KeyError):
            get_control_by_id("PP33-999")


class TestCountdown(unittest.TestCase):
    def test_30_day_countdown_date_and_utc_z(self) -> None:
        info = calculate_countdown(reference_date=date(2026, 12, 17))
        self.assertEqual(info.days_remaining, 30)
        self.assertEqual(info.hours_remaining, 720)
        self.assertFalse(info.is_enforced)
        self.assertEqual(info.phase, "final_month")

        # 2026-12-16T17:00:00Z is 2026-12-17T00:00:00+07:00 (WIB)
        info_z = calculate_countdown(reference_date="2026-12-16T17:00:00Z")
        self.assertEqual(info_z.days_remaining, 30)
        self.assertEqual(info_z.hours_remaining, 720)

    def test_countdown_phases(self) -> None:
        prep = calculate_countdown("2026-11-01")
        self.assertEqual(prep.phase, "preparation")

        crit = calculate_countdown("2027-01-05")
        self.assertEqual(crit.phase, "critical_sprint")

        final_week = calculate_countdown("2027-01-10")
        self.assertEqual(final_week.phase, "final_week")

        enforced = calculate_countdown(datetime(2027, 1, 16, 0, 0, tzinfo=WIB_TZ))
        self.assertTrue(enforced.is_enforced)
        self.assertEqual(enforced.phase, "enforced")
        self.assertEqual(enforced.hours_remaining, 0)

        post = calculate_countdown(datetime(2027, 1, 20, 12, 0, tzinfo=timezone.utc))
        self.assertTrue(post.is_enforced)
        self.assertEqual(post.hours_remaining, 0)
        self.assertLess(post.days_remaining, 0)


class TestDpoAndApplicability(unittest.TestCase):
    def test_dpo_advisory_for_small_local_startup(self) -> None:
        profile = StartupProfile(
            company_name="Small SaaS",
            monthly_active_users=5000,
            processes_sensitive_data=False,
            cross_border_transfers=False,
            uses_automated_profiling=False,
            has_designated_dpo=False,
        )
        res = evaluate_dpo_requirement(profile)
        self.assertFalse(res.mandatory)
        self.assertEqual(res.confidence, "advisory")
        self.assertEqual(len(res.triggers), 0)

    def test_dpo_mandatory_single_and_multi_triggers(self) -> None:
        single = StartupProfile(company_name="Scale App", monthly_active_users=100_000)
        res_single = evaluate_dpo_requirement(single)
        self.assertTrue(res_single.mandatory)
        self.assertEqual(res_single.confidence, "medium")
        self.assertEqual(len(res_single.triggers), 1)

        multi = StartupProfile(
            company_name="Fintech AI",
            monthly_active_users=250_000,
            processes_sensitive_data=True,
            uses_automated_profiling=True,
            has_designated_dpo=True,
        )
        res_multi = evaluate_dpo_requirement(multi)
        self.assertTrue(res_multi.mandatory)
        self.assertEqual(res_multi.confidence, "high")
        self.assertEqual(len(res_multi.triggers), 3)
        self.assertIn("DPO is designated", res_multi.recommendation)

    def test_applicability_filtering(self) -> None:
        minimal = StartupProfile(
            company_name="Local Minimal",
            monthly_active_users=10_000,
            processes_sensitive_data=False,
            cross_border_transfers=False,
            uses_automated_profiling=False,
        )
        applicable_ids = {c.id for c in filter_applicable_controls(minimal)}
        self.assertEqual(len(applicable_ids), 14)
        for excluded in ("PP33-06", "PP33-07", "PP33-11", "PP33-13"):
            self.assertNotIn(excluded, applicable_ids)

        full = StartupProfile(
            company_name="Full Risk",
            monthly_active_users=120_000,
            processes_sensitive_data=True,
            cross_border_transfers=True,
            uses_automated_profiling=True,
        )
        self.assertEqual(len(filter_applicable_controls(full)), 18)


class TestAssessmentEngineAndPersistence(unittest.TestCase):
    def test_assess_compliance_with_mixed_statuses_and_blocked_hours(self) -> None:
        profile, entries = create_starter_assessment(
            company_name="Nusantara Pay",
            monthly_active_users=120_000,
            processes_sensitive_data=True,
            cross_border_transfers=True,
            uses_automated_profiling=True,
            has_designated_dpo=True,
        )
        # Update a few statuses including BLOCKED and IN_PROGRESS
        by_id = {e.control_id: e for e in entries}
        self.assertEqual(by_id["PP33-01"].status, ComplianceStatus.COMPLIANT)
        by_id["PP33-02"].status = ComplianceStatus.IN_PROGRESS
        by_id["PP33-03"].status = ComplianceStatus.BLOCKED
        by_id["PP33-16"].status = ComplianceStatus.COMPLIANT

        report = assess_compliance(profile, entries, reference_date="2026-12-17")
        self.assertEqual(report.applicable_count, 18)
        self.assertEqual(report.compliant_count, 2)
        self.assertEqual(report.in_progress_count, 1)
        self.assertEqual(report.blocked_count, 1)
        self.assertEqual(report.not_started_count, 14)
        self.assertGreater(report.readiness_score, 0.0)
        self.assertLess(report.readiness_score, 100.0)

        # Sprint remaining hours must match total_remaining_hours even with BLOCKED items
        sprint_hours = sum(w.estimated_remaining_hours for w in report.sprint_plan)
        self.assertEqual(sprint_hours, report.total_remaining_hours)

        # Exports
        parsed = json.loads(export_json_report(report))
        self.assertEqual(parsed["profile"]["company_name"], "Nusantara Pay")
        self.assertEqual(parsed["total_remaining_hours"], report.total_remaining_hours)

        md = export_markdown_report(report)
        self.assertIn("# PP 33/2026 Compliance Gap Report — Nusantara Pay", md)
        self.assertIn("## DPO Requirement Assessment", md)
        self.assertIn("## 30-Day Remediation Sprint", md)

    def test_save_and_load_assessment_json(self) -> None:
        profile, entries = create_starter_assessment("Garuda Cloud", has_designated_dpo=False)
        entries[0].status = ComplianceStatus.IN_PROGRESS
        entries[0].notes = "Drafting DPO charter"

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "assessment.json"
            save_assessment_json(path, profile, entries)
            loaded_profile, loaded_entries = load_assessment_json(path)

            self.assertEqual(loaded_profile, profile)
            self.assertEqual(len(loaded_entries), len(entries))
            self.assertEqual(loaded_entries[0].status, ComplianceStatus.IN_PROGRESS)
            self.assertEqual(loaded_entries[0].notes, "Drafting DPO charter")

            bad_path = Path(tmpdir) / "bad.json"
            bad_path.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_assessment_json(bad_path)


if __name__ == "__main__":
    unittest.main()
