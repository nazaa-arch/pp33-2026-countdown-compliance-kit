"""Compliance gap assessment, countdown, and 30-day sprint engine."""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

from .catalog import DEFAULT_CONTROLS, get_control_by_id
from .models import (
    AssessmentEntry,
    ComplianceStatus,
    ControlItem,
    CountdownInfo,
    DomainSummary,
    DpoRequirementResult,
    EvaluatedControl,
    GapReport,
    Severity,
    SprintWeek,
    StartupProfile,
)

WIB_TZ = timezone(timedelta(hours=7), name="WIB")
ENFORCEMENT_DATE = datetime(2027, 1, 16, 0, 0, 0, tzinfo=WIB_TZ)

_SPRINT_WINDOWS: dict[int, tuple[str, str]] = {
    1: ("Week 1: T-30 to T-23", "Governance, RoPA, Consent & Core Encryption"),
    2: ("Week 2: T-22 to T-15", "Notices, DPIA, Vendors, Cross-Border & DSAR"),
    3: ("Week 3: T-14 to T-8", "SDK Audits, Profiling Opt-Out, Portability & Purge"),
    4: ("Week 4: T-7 to Launch", "Tabletop Verification, Training & Executive Sign-Off"),
}


def _normalize_reference_datetime(reference_date: datetime | date | str | None) -> datetime:
    if reference_date is None:
        return datetime.now(tz=WIB_TZ)
    if isinstance(reference_date, datetime):
        if reference_date.tzinfo is None:
            return reference_date.replace(tzinfo=WIB_TZ)
        return reference_date.astimezone(WIB_TZ)
    if isinstance(reference_date, date):
        return datetime(reference_date.year, reference_date.month, reference_date.day, 0, 0, 0, tzinfo=WIB_TZ)
    if isinstance(reference_date, str):
        normalized = reference_date.strip()
        if normalized.endswith(("Z", "z")):
            normalized = normalized[:-1] + "+00:00"
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=WIB_TZ)
        return parsed.astimezone(WIB_TZ)
    raise TypeError(f"Unsupported reference_date type: {type(reference_date)!r}")


def calculate_countdown(
    reference_date: datetime | date | str | None = None,
    enforcement_date: datetime = ENFORCEMENT_DATE,
) -> CountdownInfo:
    """Calculate days and hours remaining until PP 33/2026 enforcement (16 Jan 2027 WIB)."""
    ref_dt = _normalize_reference_datetime(reference_date)
    target_dt = _normalize_reference_datetime(enforcement_date)
    delta = target_dt - ref_dt
    total_hours = int(math.floor(delta.total_seconds() / 3600))

    ref_day = ref_dt.date()
    target_day = target_dt.date()
    days_remaining = (target_day - ref_day).days
    is_enforced = ref_dt >= target_dt

    if is_enforced:
        phase = "enforced"
        urgency_label = "PP 33/2026 Enforcement Active — Audit & Remediation Mode"
    elif days_remaining <= 7:
        phase = "final_week"
        urgency_label = "Final 7-Day Lock — Freeze Releases & Sign Off"
    elif days_remaining <= 14:
        phase = "critical_sprint"
        urgency_label = "Final 14 Days — Close Critical Gaps & Breach Drills"
    elif days_remaining <= 31:
        phase = "final_month"
        urgency_label = "30-Day Countdown — Active PP 33/2026 Remediation Sprint"
    else:
        phase = "preparation"
        urgency_label = "Pre-Sprint Readiness — Map RoPA & Vendor DPAs"

    return CountdownInfo(
        reference_date=ref_dt.isoformat(),
        enforcement_date=target_dt.isoformat(),
        days_remaining=days_remaining,
        hours_remaining=max(0, total_hours),
        is_enforced=is_enforced,
        phase=phase,
        urgency_label=urgency_label,
    )


def evaluate_dpo_requirement(profile: StartupProfile) -> DpoRequirementResult:
    """Assess whether the startup likely triggers mandatory DPO designation under UU PDP Art. 53."""
    triggers: list[str] = []
    if profile.processes_sensitive_data:
        triggers.append(
            "Core or regular processing of specific/sensitive personal data (biometric, health, financial, or child data)"
        )
    if profile.uses_automated_profiling:
        triggers.append(
            "Regular and systematic monitoring or automated profiling of data subjects"
        )
    if profile.monthly_active_users >= 100_000:
        triggers.append(
            f"Large-scale user footprint ({profile.monthly_active_users:,} MAU >= 100,000 threshold heuristic)"
        )

    mandatory = len(triggers) > 0
    if len(triggers) >= 2:
        confidence = "high"
    elif len(triggers) == 1:
        confidence = "medium"
    else:
        confidence = "advisory"

    if mandatory:
        if profile.has_designated_dpo:
            recommendation = (
                "Mandatory DPO criteria triggered and DPO is designated. Verify formal charter, "
                "independence from product KPIs, and published contact channel."
            )
        else:
            recommendation = (
                "Mandatory DPO criteria triggered. Appoint an internal or fractional DPO immediately "
                "and publish their contact point in your Indonesian Privacy Notice."
            )
    else:
        recommendation = (
            "Statutory mandatory triggers not detected from current profile, but startups should "
            "still name a Privacy Lead / Fractional DPO to handle 3x24h DSAR and breach SLAs."
        )

    return DpoRequirementResult(
        mandatory=mandatory,
        confidence=confidence,
        triggers=tuple(triggers),
        recommendation=recommendation,
    )


def is_control_applicable(control: ControlItem, profile: StartupProfile) -> bool:
    """Determine if a control applies to the given startup profile."""
    rule = control.applicability
    if rule == "always":
        return True
    if rule == "sensitive_data":
        return profile.processes_sensitive_data
    if rule == "cross_border":
        return profile.cross_border_transfers
    if rule == "automated_profiling":
        return profile.uses_automated_profiling
    if rule == "high_risk_processing":
        return (
            profile.processes_sensitive_data
            or profile.uses_automated_profiling
            or profile.monthly_active_users >= 100_000
        )
    return True


def filter_applicable_controls(
    profile: StartupProfile,
    controls: Iterable[ControlItem] = DEFAULT_CONTROLS,
) -> list[ControlItem]:
    """Return all controls applicable to the startup profile."""
    return [c for c in controls if is_control_applicable(c, profile)]


def _build_entry_map(entries: Iterable[AssessmentEntry]) -> dict[str, AssessmentEntry]:
    result: dict[str, AssessmentEntry] = {}
    for entry in entries:
        result[entry.control_id.strip().upper()] = entry
    return result


def generate_30_day_sprint(
    evaluated_controls: Iterable[EvaluatedControl],
) -> tuple[SprintWeek, ...]:
    """Group controls into the 4-week 30-day countdown sprint plan."""
    by_week: dict[int, list[EvaluatedControl]] = {1: [], 2: [], 3: [], 4: []}
    for item in evaluated_controls:
        if not item.applicable:
            continue
        week = min(4, max(1, item.control.sprint_week))
        by_week[week].append(item)

    weeks: list[SprintWeek] = []
    for week_num in (1, 2, 3, 4):
        window, label = _SPRINT_WINDOWS[week_num]
        items = by_week[week_num]
        open_items = [
            it
            for it in items
            if it.entry.status not in (ComplianceStatus.COMPLIANT, ComplianceStatus.NOT_APPLICABLE)
        ]
        remaining_hours = sum(
            max(1, it.control.estimated_hours // 2)
            if it.entry.status == ComplianceStatus.IN_PROGRESS
            else it.control.estimated_hours
            for it in open_items
        )
        weeks.append(
            SprintWeek(
                week_number=week_num,
                label=label,
                window=window,
                control_ids=tuple(it.control.id for it in items),
                open_control_ids=tuple(it.control.id for it in open_items),
                estimated_remaining_hours=remaining_hours,
            )
        )
    return tuple(weeks)


def assess_compliance(
    profile: StartupProfile,
    entries: Iterable[AssessmentEntry] = (),
    reference_date: datetime | date | str | None = None,
    controls: Iterable[ControlItem] = DEFAULT_CONTROLS,
) -> GapReport:
    """Run a full PP 33/2026 compliance gap assessment for a startup."""
    countdown = calculate_countdown(reference_date=reference_date)
    dpo_assessment = evaluate_dpo_requirement(profile)
    entry_map = _build_entry_map(entries)

    evaluated: list[EvaluatedControl] = []
    for control in controls:
        applicable = is_control_applicable(control, profile)
        existing = entry_map.get(control.id)
        if existing is None:
            status = (
                ComplianceStatus.COMPLIANT
                if (control.id == "PP33-01" and profile.has_designated_dpo)
                else (ComplianceStatus.NOT_STARTED if applicable else ComplianceStatus.NOT_APPLICABLE)
            )
            entry = AssessmentEntry(control_id=control.id, status=status, owner=control.owner_role)
        else:
            entry = existing
            if not applicable and entry.status == ComplianceStatus.NOT_STARTED:
                entry = AssessmentEntry(
                    control_id=entry.control_id,
                    status=ComplianceStatus.NOT_APPLICABLE,
                    owner=entry.owner or control.owner_role,
                    evidence_link=entry.evidence_link,
                    notes=entry.notes,
                    updated_at=entry.updated_at,
                )
        evaluated.append(EvaluatedControl(control=control, entry=entry, applicable=applicable))

    applicable_items = [item for item in evaluated if item.applicable and item.entry.status != ComplianceStatus.NOT_APPLICABLE]
    total_weight = sum(item.control.severity.weight for item in applicable_items)
    earned_weight = sum(
        item.control.severity.weight * item.entry.status.progress_factor
        for item in applicable_items
    )
    readiness_score = round((earned_weight / total_weight) * 100, 1) if total_weight > 0 else 100.0

    compliant_count = sum(1 for item in applicable_items if item.entry.status == ComplianceStatus.COMPLIANT)
    in_progress_count = sum(1 for item in applicable_items if item.entry.status == ComplianceStatus.IN_PROGRESS)
    blocked_count = sum(1 for item in applicable_items if item.entry.status == ComplianceStatus.BLOCKED)
    not_started_count = sum(1 for item in applicable_items if item.entry.status == ComplianceStatus.NOT_STARTED)
    not_applicable_count = len(evaluated) - len(applicable_items)

    def _remaining_hours_for(item: EvaluatedControl) -> int:
        if item.entry.status in (ComplianceStatus.COMPLIANT, ComplianceStatus.NOT_APPLICABLE):
            return 0
        if item.entry.status == ComplianceStatus.IN_PROGRESS:
            return max(1, item.control.estimated_hours // 2)
        return item.control.estimated_hours

    total_remaining_hours = sum(_remaining_hours_for(item) for item in applicable_items)
    effective_days = max(1, countdown.days_remaining)
    recommended_daily_hours = round(total_remaining_hours / effective_days, 1)

    critical_gaps = tuple(
        sorted(
            (
                item
                for item in applicable_items
                if item.control.severity == Severity.CRITICAL
                and item.entry.status != ComplianceStatus.COMPLIANT
            ),
            key=lambda x: (x.control.sprint_week, x.control.id),
        )
    )

    domain_groups: dict[str, list[EvaluatedControl]] = {}
    for item in applicable_items:
        domain_groups.setdefault(item.control.domain, []).append(item)

    domain_summaries: list[DomainSummary] = []
    for domain, items in domain_groups.items():
        d_weight = sum(i.control.severity.weight for i in items)
        d_earned = sum(i.control.severity.weight * i.entry.status.progress_factor for i in items)
        d_score = round((d_earned / d_weight) * 100, 1) if d_weight > 0 else 100.0
        domain_summaries.append(
            DomainSummary(
                domain=domain,
                total_controls=len(items),
                compliant_count=sum(1 for i in items if i.entry.status == ComplianceStatus.COMPLIANT),
                in_progress_count=sum(1 for i in items if i.entry.status == ComplianceStatus.IN_PROGRESS),
                blocked_count=sum(1 for i in items if i.entry.status == ComplianceStatus.BLOCKED),
                not_started_count=sum(1 for i in items if i.entry.status == ComplianceStatus.NOT_STARTED),
                readiness_score=d_score,
                remaining_hours=sum(_remaining_hours_for(i) for i in items),
            )
        )
    domain_summaries.sort(key=lambda d: (d.readiness_score, d.domain))

    sprint_plan = generate_30_day_sprint(evaluated)

    return GapReport(
        profile=profile,
        countdown=countdown,
        dpo_assessment=dpo_assessment,
        readiness_score=readiness_score,
        applicable_count=len(applicable_items),
        compliant_count=compliant_count,
        in_progress_count=in_progress_count,
        blocked_count=blocked_count,
        not_started_count=not_started_count,
        not_applicable_count=not_applicable_count,
        total_remaining_hours=total_remaining_hours,
        recommended_daily_hours=recommended_daily_hours,
        critical_gaps=critical_gaps,
        controls=tuple(evaluated),
        domain_summaries=tuple(domain_summaries),
        sprint_plan=sprint_plan,
    )


def create_starter_assessment(
    company_name: str,
    stage: str = "seed",
    monthly_active_users: int = 25000,
    processes_sensitive_data: bool = False,
    cross_border_transfers: bool = True,
    uses_automated_profiling: bool = False,
    has_designated_dpo: bool = False,
    sector: str = "SaaS / Technology",
) -> tuple[StartupProfile, list[AssessmentEntry]]:
    """Build a ready-to-edit starter assessment for a startup."""
    profile = StartupProfile(
        company_name=company_name,
        stage=stage,
        monthly_active_users=monthly_active_users,
        processes_sensitive_data=processes_sensitive_data,
        cross_border_transfers=cross_border_transfers,
        uses_automated_profiling=uses_automated_profiling,
        has_designated_dpo=has_designated_dpo,
        sector=sector,
    )
    entries: list[AssessmentEntry] = []
    for control in DEFAULT_CONTROLS:
        applicable = is_control_applicable(control, profile)
        if not applicable:
            status = ComplianceStatus.NOT_APPLICABLE
        elif control.id == "PP33-01" and profile.has_designated_dpo:
            status = ComplianceStatus.COMPLIANT
        else:
            status = ComplianceStatus.NOT_STARTED
        entries.append(
            AssessmentEntry(
                control_id=control.id,
                status=status,
                owner=control.owner_role,
            )
        )
    return profile, entries


def save_assessment_json(
    path: str | Path,
    profile: StartupProfile,
    entries: Iterable[AssessmentEntry],
) -> Path:
    """Persist startup profile and control entries to a JSON file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "enforcement_date": ENFORCEMENT_DATE.date().isoformat(),
        "profile": profile.to_dict(),
        "entries": [entry.to_dict() for entry in entries],
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target


def load_assessment_json(path: str | Path) -> tuple[StartupProfile, list[AssessmentEntry]]:
    """Load startup profile and assessment entries from a JSON file."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if "profile" not in raw:
        raise ValueError("Assessment JSON missing required 'profile' object")
    profile = StartupProfile.from_dict(raw["profile"])
    entries: list[AssessmentEntry] = []
    for item in raw.get("entries", []):
        entry = AssessmentEntry.from_dict(item)
        # Validate control ID exists in catalog
        get_control_by_id(entry.control_id)
        entries.append(entry)
    return profile, entries


def export_json_report(report: GapReport) -> str:
    """Serialize a GapReport to formatted JSON."""
    return json.dumps(report.to_dict(), indent=2)


def export_markdown_report(report: GapReport) -> str:
    """Render a GapReport as a readable Markdown compliance dossier."""
    lines = [
        f"# PP 33/2026 Compliance Gap Report — {report.profile.company_name}",
        "",
        f"- **Enforcement Deadline:** 16 January 2027 (WIB)",
        f"- **Days Remaining:** {report.countdown.days_remaining} days ({report.countdown.urgency_label})",
        f"- **Readiness Score:** {report.readiness_score:.1f}%",
        f"- **Applicable Controls:** {report.applicable_count} "
        f"(Compliant: {report.compliant_count}, In Progress: {report.in_progress_count}, "
        f"Blocked: {report.blocked_count}, Not Started: {report.not_started_count})",
        f"- **Estimated Remaining Effort:** {report.total_remaining_hours}h "
        f"(~{report.recommended_daily_hours}h/day pace)",
        "",
        "## DPO Requirement Assessment (UU PDP Art. 53)",
        f"- **Mandatory DPO Triggered:** {'Yes' if report.dpo_assessment.mandatory else 'No'} "
        f"(confidence: {report.dpo_assessment.confidence})",
        f"- **Recommendation:** {report.dpo_assessment.recommendation}",
    ]
    if report.dpo_assessment.triggers:
        for trigger in report.dpo_assessment.triggers:
            lines.append(f"  - Trigger: {trigger}")

    lines.extend(["", "## Critical Open Gaps"])
    if not report.critical_gaps:
        lines.append("- None. All applicable critical controls are compliant.")
    else:
        for item in report.critical_gaps:
            lines.append(
                f"- **{item.control.id}** [{item.entry.status.value}] {item.control.title} "
                f"({item.control.uu_pdp_ref}) — Owner: {item.entry.owner or item.control.owner_role}, "
                f"Est: {item.control.estimated_hours}h"
            )

    lines.extend(["", "## Domain Readiness"])
    lines.append("| Domain | Score | Compliant | Open | Remaining Hours |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for dom in report.domain_summaries:
        open_cnt = dom.total_controls - dom.compliant_count
        lines.append(
            f"| {dom.domain} | {dom.readiness_score:.1f}% | {dom.compliant_count}/{dom.total_controls} | "
            f"{open_cnt} | {dom.remaining_hours}h |"
        )

    lines.extend(["", "## 30-Day Remediation Sprint"])
    for week in report.sprint_plan:
        open_list = ", ".join(week.open_control_ids) if week.open_control_ids else "All complete"
        lines.append(
            f"- **{week.window} ({week.label})**: {len(week.open_control_ids)} open "
            f"({week.estimated_remaining_hours}h) -> {open_list}"
        )

    return "\n".join(lines) + "\n"
