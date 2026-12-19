"""Unit tests for the pp33_compliance CLI."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from pp33_compliance.catalog import DEFAULT_CONTROLS
from pp33_compliance.cli import main
from pp33_compliance.models import Severity


def _run_cli(argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(argv)
    return code, buf.getvalue()


class TestCli(unittest.TestCase):
    def test_countdown_text_and_json(self) -> None:
        code, out = _run_cli(["countdown", "--date", "2026-12-17"])
        self.assertEqual(code, 0)
        self.assertIn("Days Remaining   : 30", out)

        code_j, out_j = _run_cli(["countdown", "--date", "2026-12-17", "--format", "json"])
        self.assertEqual(code_j, 0)
        payload = json.loads(out_j)
        self.assertEqual(payload["days_remaining"], 30)
        self.assertEqual(payload["phase"], "final_month")

    def test_catalog_listing_and_domain_filter(self) -> None:
        code, out = _run_cli(["catalog"])
        self.assertEqual(code, 0)
        self.assertIn("PP33-01", out)
        self.assertIn("PP33-18", out)

        code_f, out_f = _run_cli(["catalog", "--domain", "Breach"])
        self.assertEqual(code_f, 0)
        self.assertIn("PP33-08", out_f)
        self.assertIn("PP33-09", out_f)
        self.assertNotIn("PP33-01", out_f)

    def test_init_update_assess_strict_and_sprint_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            assessment_path = Path(tmpdir) / "startup.json"

            code, out = _run_cli(
                [
                    "init",
                    "--company",
                    "Kopi Tech",
                    "--mau",
                    "50000",
                    "--local-only",
                    "-o",
                    str(assessment_path),
                ]
            )
            self.assertEqual(code, 0)
            self.assertTrue(assessment_path.exists())
            self.assertIn("Created PP 33/2026 starter assessment", out)

            # Strict mode fails with exit code 2 while critical gaps remain
            code_strict, out_strict = _run_cli(
                [
                    "assess",
                    "-f",
                    str(assessment_path),
                    "--date",
                    "2026-12-17",
                    "--gaps-only",
                    "--strict",
                ]
            )
            self.assertEqual(code_strict, 2)
            self.assertIn("Kopi Tech", out_strict)

            # Mark all applicable critical controls compliant (local-only, no sensitive data)
            applicable_critical = [
                c.id
                for c in DEFAULT_CONTROLS
                if c.severity == Severity.CRITICAL and c.applicability == "always"
            ]
            for cid in applicable_critical:
                upd_code, upd_out = _run_cli(
                    [
                        "update",
                        "-f",
                        str(assessment_path),
                        "--control-id",
                        cid,
                        "--status",
                        "compliant",
                        "--evidence",
                        f"https://docs.example.com/{cid.lower()}",
                    ]
                )
                self.assertEqual(upd_code, 0)
                self.assertIn(f"Updated {cid} -> compliant", upd_out)

            # Strict mode now passes with exit code 0
            code_pass, out_json = _run_cli(
                [
                    "assess",
                    "-f",
                    str(assessment_path),
                    "--date",
                    "2026-12-17",
                    "--format",
                    "json",
                    "--strict",
                ]
            )
            self.assertEqual(code_pass, 0)
            report = json.loads(out_json)
            self.assertEqual(len(report["critical_gaps"]), 0)

            # Markdown output
            code_md, out_md = _run_cli(
                [
                    "assess",
                    "-f",
                    str(assessment_path),
                    "--date",
                    "2026-12-17",
                    "--format",
                    "markdown",
                ]
            )
            self.assertEqual(code_md, 0)
            self.assertIn("# PP 33/2026 Compliance Gap Report — Kopi Tech", out_md)

            # Sprint output
            code_sp, out_sp = _run_cli(
                [
                    "sprint",
                    "-f",
                    str(assessment_path),
                    "--date",
                    "2026-12-17",
                ]
            )
            self.assertEqual(code_sp, 0)
            self.assertIn("30-Day PP 33/2026 Remediation Sprint — Kopi Tech", out_sp)
            self.assertIn("Week 1: T-30 to T-23", out_sp)

    def test_assess_without_file_uses_demo_profile(self) -> None:
        code, out = _run_cli(
            [
                "assess",
                "--company",
                "Demo Co",
                "--date",
                "2026-12-17",
                "--severity",
                "critical",
                "--format",
                "json",
            ]
        )
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["profile"]["company_name"], "Demo Co")
        self.assertTrue(all(c["control"]["severity"] == "critical" for c in payload["controls"]))


if __name__ == "__main__":
    unittest.main()
