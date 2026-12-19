"""Command-line interface for PP 33/2026 30-Day Countdown Compliance Checklist."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Sequence

from .catalog import DEFAULT_CONTROLS, get_control_by_id
from .engine import (
    WIB_TZ,
    assess_compliance,
    calculate_countdown,
    create_starter_assessment,
    export_json_report,
    export_markdown_report,
    load_assessment_json,
    save_assessment_json,
)
from .models import AssessmentEntry, ComplianceStatus, GapReport, Severity, StartupProfile


def _format_table_report(report: GapReport, gaps_only: bool = False) -> str:
    lines = [
        f"PP 33/2026 30-Day Countdown Compliance — {report.profile.company_name}",
        "=" * 72,
        f"Deadline (WIB)    : 2027-01-16 00:00:00+07:00",
        f"Countdown         : {report.countdown.days_remaining} day(s) remaining ({report.countdown.urgency_label})",
        f"Readiness Score   : {report.readiness_score:.1f}%",
        (
            f"Controls          : {report.compliant_count}/{report.applicable_count} compliant | "
            f"{report.in_progress_count} in_progress | {report.blocked_count} blocked | "
            f"{report.not_started_count} not_started | {report.not_applicable_count} n/a"
        ),
        f"Effort Pace       : {report.total_remaining_hours}h remaining (~{report.recommended_daily_hours}h/day)",
        f"Mandatory DPO     : {'YES' if report.dpo_assessment.mandatory else 'Advisory'} ({report.dpo_assessment.confidence})",
        "",
        "Domain Breakdown:",
    ]
    for dom in report.domain_summaries:
        lines.append(
            f"  - {dom.domain:<24} {dom.readiness_score:5.1f}%  "
            f"({dom.compliant_count}/{dom.total_controls} done, {dom.remaining_hours}h left)"
        )

    lines.extend(["", "Controls:"])
    for item in report.controls:
        if not item.applicable and gaps_only:
            continue
        if gaps_only and item.entry.status in (ComplianceStatus.COMPLIANT, ComplianceStatus.NOT_APPLICABLE):
            continue
        sev = item.control.severity.value.upper()
        status = item.entry.status.value
        lines.append(
            f"  [{item.control.id}] ({sev:<8} | W{item.control.sprint_week} | {status:<14}) "
            f"{item.control.title}"
        )
    return "\n".join(lines)


def _cmd_countdown(args: argparse.Namespace) -> int:
    info = calculate_countdown(reference_date=args.date)
    if args.format == "json":
        import json

        print(json.dumps(info.to_dict(), indent=2))
    else:
        print(f"Enforcement Date : 2027-01-16 (WIB)")
        print(f"Reference Time   : {info.reference_date}")
        print(f"Days Remaining   : {info.days_remaining}")
        print(f"Hours Remaining  : {info.hours_remaining}")
        print(f"Phase            : {info.phase}")
        print(f"Status           : {info.urgency_label}")
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    profile, entries = create_starter_assessment(
        company_name=args.company,
        stage=args.stage,
        monthly_active_users=args.mau,
        processes_sensitive_data=args.sensitive_data,
        cross_border_transfers=not args.local_only,
        uses_automated_profiling=args.profiling,
        has_designated_dpo=args.has_dpo,
        sector=args.sector,
    )
    out_path = save_assessment_json(args.output, profile, entries)
    print(f"Created PP 33/2026 starter assessment at {out_path}")
    return 0


def _build_demo_profile(args: argparse.Namespace) -> tuple[StartupProfile, list[AssessmentEntry]]:
    return create_starter_assessment(
        company_name=args.company,
        monthly_active_users=args.mau,
        processes_sensitive_data=args.sensitive_data,
        cross_border_transfers=not args.local_only,
        uses_automated_profiling=args.profiling,
        has_designated_dpo=args.has_dpo,
    )


def _cmd_assess(args: argparse.Namespace) -> int:
    if args.file:
        profile, entries = load_assessment_json(args.file)
    else:
        profile, entries = _build_demo_profile(args)

    controls = list(DEFAULT_CONTROLS)
    if args.domain:
        domain_query = args.domain.strip().lower()
        controls = [c for c in controls if domain_query in c.domain.lower()]
    if args.severity:
        sev = Severity(args.severity.lower())
        controls = [c for c in controls if c.severity == sev]

    report = assess_compliance(
        profile=profile,
        entries=entries,
        reference_date=args.date,
        controls=controls,
    )

    if args.format == "json":
        print(export_json_report(report))
    elif args.format == "markdown":
        print(export_markdown_report(report))
    else:
        print(_format_table_report(report, gaps_only=args.gaps_only))

    if args.strict and report.critical_gaps:
        return 2
    return 0


def _cmd_sprint(args: argparse.Namespace) -> int:
    if args.file:
        profile, entries = load_assessment_json(args.file)
    else:
        profile, entries = _build_demo_profile(args)
    report = assess_compliance(profile=profile, entries=entries, reference_date=args.date)
    print(f"30-Day PP 33/2026 Remediation Sprint — {report.profile.company_name}")
    print(f"Days remaining: {report.countdown.days_remaining} | Open effort: {report.total_remaining_hours}h")
    print("-" * 72)
    for week in report.sprint_plan:
        print(f"{week.window} — {week.label} ({week.estimated_remaining_hours}h left)")
        for cid in week.open_control_ids:
            ctrl = get_control_by_id(cid)
            print(f"  * {ctrl.id} [{ctrl.severity.value.upper()}] {ctrl.title} ({ctrl.owner_role})")
        if not week.open_control_ids:
            print("  * All controls in this sprint week are complete.")
    return 0


def _cmd_update(args: argparse.Namespace) -> int:
    profile, entries = load_assessment_json(args.file)
    control = get_control_by_id(args.control_id)
    new_status = ComplianceStatus(args.status)
    now_iso = datetime.now(tz=WIB_TZ).isoformat(timespec="seconds")

    updated = False
    for entry in entries:
        if entry.control_id.upper() == control.id:
            entry.status = new_status
            if args.owner is not None:
                entry.owner = args.owner
            if args.evidence is not None:
                entry.evidence_link = args.evidence
            if args.notes is not None:
                entry.notes = args.notes
            entry.updated_at = now_iso
            updated = True
            break

    if not updated:
        entries.append(
            AssessmentEntry(
                control_id=control.id,
                status=new_status,
                owner=args.owner or control.owner_role,
                evidence_link=args.evidence or "",
                notes=args.notes or "",
                updated_at=now_iso,
            )
        )

    save_assessment_json(args.file, profile, entries)
    print(f"Updated {control.id} -> {new_status.value} in {args.file}")
    return 0


def _cmd_catalog(args: argparse.Namespace) -> int:
    for ctrl in DEFAULT_CONTROLS:
        if args.domain and args.domain.lower() not in ctrl.domain.lower():
            continue
        print(f"{ctrl.id} | W{ctrl.sprint_week} | {ctrl.severity.value.upper():<8} | {ctrl.domain:<21} | {ctrl.title}")
        print(f"       ID : {ctrl.title_id}")
        print(f"       Ref: {ctrl.uu_pdp_ref} | Applicability: {ctrl.applicability}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pp33-compliance",
        description="PP 33/2026 30-Day Countdown Compliance Checklist & Gap Mapper for Startups",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_cd = sub.add_parser("countdown", help="Show countdown to 16 Jan 2027 PP 33/2026 enforcement")
    p_cd.add_argument("--date", help="Override reference ISO date/datetime (e.g. 2026-12-17)")
    p_cd.add_argument("--format", choices=["text", "json"], default="text")
    p_cd.set_defaults(func=_cmd_countdown)

    p_init = sub.add_parser("init", help="Create a starter assessment JSON file")
    p_init.add_argument("--company", required=True, help="Startup name")
    p_init.add_argument("--stage", default="seed", help="Funding/company stage (e.g. seed, series_a)")
    p_init.add_argument("--sector", default="SaaS / Technology", help="Industry sector")
    p_init.add_argument("--mau", type=int, default=25000, help="Monthly active users")
    p_init.add_argument("--sensitive-data", action="store_true", help="Processes specific/sensitive PII")
    p_init.add_argument("--local-only", action="store_true", help="No cross-border personal data transfers")
    p_init.add_argument("--profiling", action="store_true", help="Uses automated decision-making/profiling")
    p_init.add_argument("--has-dpo", action="store_true", help="Already designated a DPO")
    p_init.add_argument("-o", "--output", default="pp33-assessment.json", help="Output JSON path")
    p_init.set_defaults(func=_cmd_init)

    p_assess = sub.add_parser("assess", help="Evaluate compliance gaps and readiness score")
    p_assess.add_argument("-f", "--file", help="Path to assessment JSON file")
    p_assess.add_argument("--company", default="Demo Startup", help="Company name when running without --file")
    p_assess.add_argument("--mau", type=int, default=25000)
    p_assess.add_argument("--sensitive-data", action="store_true")
    p_assess.add_argument("--local-only", action="store_true")
    p_assess.add_argument("--profiling", action="store_true")
    p_assess.add_argument("--has-dpo", action="store_true")
    p_assess.add_argument("--date", help="Override reference ISO date/datetime")
    p_assess.add_argument("--domain", help="Filter controls by domain substring")
    p_assess.add_argument("--severity", choices=["critical", "high", "medium"])
    p_assess.add_argument("--gaps-only", action="store_true", help="Only list non-compliant controls")
    p_assess.add_argument("--strict", action="store_true", help="Exit with code 2 if critical gaps remain")
    p_assess.add_argument("--format", choices=["table", "json", "markdown"], default="table")
    p_assess.set_defaults(func=_cmd_assess)

    p_sprint = sub.add_parser("sprint", help="Print the 30-day weekly remediation sprint")
    p_sprint.add_argument("-f", "--file", help="Path to assessment JSON file")
    p_sprint.add_argument("--company", default="Demo Startup")
    p_sprint.add_argument("--mau", type=int, default=25000)
    p_sprint.add_argument("--sensitive-data", action="store_true")
    p_sprint.add_argument("--local-only", action="store_true")
    p_sprint.add_argument("--profiling", action="store_true")
    p_sprint.add_argument("--has-dpo", action="store_true")
    p_sprint.add_argument("--date", help="Override reference ISO date/datetime")
    p_sprint.set_defaults(func=_cmd_sprint)

    p_upd = sub.add_parser("update", help="Update a control status inside an assessment JSON")
    p_upd.add_argument("-f", "--file", required=True, help="Path to assessment JSON file")
    p_upd.add_argument("--control-id", required=True, help="Control ID (e.g. PP33-02)")
    p_upd.add_argument(
        "--status",
        required=True,
        choices=[s.value for s in ComplianceStatus],
        help="New compliance status",
    )
    p_upd.add_argument("--owner", help="Assigned owner name/role")
    p_upd.add_argument("--evidence", help="Evidence URL or doc reference")
    p_upd.add_argument("--notes", help="Implementation notes")
    p_upd.set_defaults(func=_cmd_update)

    p_cat = sub.add_parser("catalog", help="List PP 33/2026 compliance controls")
    p_cat.add_argument("--domain", help="Filter by domain substring")
    p_cat.set_defaults(func=_cmd_catalog)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
