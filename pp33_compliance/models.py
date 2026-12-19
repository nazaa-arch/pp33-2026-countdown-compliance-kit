"""Core domain models for PP 33/2026 compliance assessment."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Severity(str, Enum):
    """Risk severity of a compliance control."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"

    @property
    def weight(self) -> int:
        return {
            Severity.CRITICAL: 3,
            Severity.HIGH: 2,
            Severity.MEDIUM: 1,
        }[self]


class ComplianceStatus(str, Enum):
    """Implementation status of a compliance control."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLIANT = "compliant"
    NOT_APPLICABLE = "not_applicable"

    @property
    def progress_factor(self) -> float:
        return {
            ComplianceStatus.COMPLIANT: 1.0,
            ComplianceStatus.IN_PROGRESS: 0.4,
            ComplianceStatus.BLOCKED: 0.1,
            ComplianceStatus.NOT_STARTED: 0.0,
            ComplianceStatus.NOT_APPLICABLE: 1.0,
        }[self]


@dataclass(frozen=True)
class StartupProfile:
    """Startup operational profile used to determine control applicability."""

    company_name: str
    stage: str = "seed"
    monthly_active_users: int = 25000
    processes_sensitive_data: bool = False
    cross_border_transfers: bool = True
    uses_automated_profiling: bool = False
    has_designated_dpo: bool = False
    sector: str = "SaaS / Technology"

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_name": self.company_name,
            "stage": self.stage,
            "monthly_active_users": self.monthly_active_users,
            "processes_sensitive_data": self.processes_sensitive_data,
            "cross_border_transfers": self.cross_border_transfers,
            "uses_automated_profiling": self.uses_automated_profiling,
            "has_designated_dpo": self.has_designated_dpo,
            "sector": self.sector,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StartupProfile:
        return cls(
            company_name=str(data.get("company_name", "Untitled Startup")),
            stage=str(data.get("stage", "seed")),
            monthly_active_users=max(0, int(data.get("monthly_active_users", 0))),
            processes_sensitive_data=bool(data.get("processes_sensitive_data", False)),
            cross_border_transfers=bool(data.get("cross_border_transfers", False)),
            uses_automated_profiling=bool(data.get("uses_automated_profiling", False)),
            has_designated_dpo=bool(data.get("has_designated_dpo", False)),
            sector=str(data.get("sector", "SaaS / Technology")),
        )


@dataclass(frozen=True)
class ControlItem:
    """A single PP 33/2026 & UU PDP compliance requirement."""

    id: str
    domain: str
    title: str
    title_id: str
    uu_pdp_ref: str
    severity: Severity
    sprint_week: int
    owner_role: str
    estimated_hours: int
    applicability: str = "always"
    description: str = ""
    evidence_required: tuple[str, ...] = ()
    remediation_steps: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "domain": self.domain,
            "title": self.title,
            "title_id": self.title_id,
            "uu_pdp_ref": self.uu_pdp_ref,
            "severity": self.severity.value,
            "sprint_week": self.sprint_week,
            "owner_role": self.owner_role,
            "estimated_hours": self.estimated_hours,
            "applicability": self.applicability,
            "description": self.description,
            "evidence_required": list(self.evidence_required),
            "remediation_steps": list(self.remediation_steps),
        }


@dataclass
class AssessmentEntry:
    """Recorded status for a specific control in a startup assessment."""

    control_id: str
    status: ComplianceStatus = ComplianceStatus.NOT_STARTED
    owner: str = ""
    evidence_link: str = ""
    notes: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "control_id": self.control_id,
            "status": self.status.value,
            "owner": self.owner,
            "evidence_link": self.evidence_link,
            "notes": self.notes,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AssessmentEntry:
        raw_status = str(data.get("status", ComplianceStatus.NOT_STARTED.value))
        try:
            status = ComplianceStatus(raw_status)
        except ValueError as exc:
            raise ValueError(f"Unsupported compliance status: {raw_status}") from exc
        return cls(
            control_id=str(data["control_id"]),
            status=status,
            owner=str(data.get("owner", "")),
            evidence_link=str(data.get("evidence_link", "")),
            notes=str(data.get("notes", "")),
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass(frozen=True)
class CountdownInfo:
    """Countdown metrics relative to PP 33/2026 enforcement on 16 Jan 2027."""

    reference_date: str
    enforcement_date: str
    days_remaining: int
    hours_remaining: int
    is_enforced: bool
    phase: str
    urgency_label: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "reference_date": self.reference_date,
            "enforcement_date": self.enforcement_date,
            "days_remaining": self.days_remaining,
            "hours_remaining": self.hours_remaining,
            "is_enforced": self.is_enforced,
            "phase": self.phase,
            "urgency_label": self.urgency_label,
        }


@dataclass(frozen=True)
class DpoRequirementResult:
    """Evaluation of whether mandatory DPO appointment is triggered."""

    mandatory: bool
    confidence: str
    triggers: tuple[str, ...]
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "mandatory": self.mandatory,
            "confidence": self.confidence,
            "triggers": list(self.triggers),
            "recommendation": self.recommendation,
        }


@dataclass(frozen=True)
class DomainSummary:
    """Aggregated readiness score and counts for a compliance domain."""

    domain: str
    total_controls: int
    compliant_count: int
    in_progress_count: int
    blocked_count: int
    not_started_count: int
    readiness_score: float
    remaining_hours: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "total_controls": self.total_controls,
            "compliant_count": self.compliant_count,
            "in_progress_count": self.in_progress_count,
            "blocked_count": self.blocked_count,
            "not_started_count": self.not_started_count,
            "readiness_score": self.readiness_score,
            "remaining_hours": self.remaining_hours,
        }


@dataclass(frozen=True)
class SprintWeek:
    """One week within the 30-day compliance sprint roadmap."""

    week_number: int
    label: str
    window: str
    control_ids: tuple[str, ...]
    open_control_ids: tuple[str, ...]
    estimated_remaining_hours: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "week_number": self.week_number,
            "label": self.label,
            "window": self.window,
            "control_ids": list(self.control_ids),
            "open_control_ids": list(self.open_control_ids),
            "estimated_remaining_hours": self.estimated_remaining_hours,
        }


@dataclass(frozen=True)
class EvaluatedControl:
    """A control paired with its current assessment status."""

    control: ControlItem
    entry: AssessmentEntry
    applicable: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "control": self.control.to_dict(),
            "entry": self.entry.to_dict(),
            "applicable": self.applicable,
        }


@dataclass(frozen=True)
class GapReport:
    """Complete compliance gap assessment report."""

    profile: StartupProfile
    countdown: CountdownInfo
    dpo_assessment: DpoRequirementResult
    readiness_score: float
    applicable_count: int
    compliant_count: int
    in_progress_count: int
    blocked_count: int
    not_started_count: int
    not_applicable_count: int
    total_remaining_hours: int
    recommended_daily_hours: float
    critical_gaps: tuple[EvaluatedControl, ...] = field(default_factory=tuple)
    controls: tuple[EvaluatedControl, ...] = field(default_factory=tuple)
    domain_summaries: tuple[DomainSummary, ...] = field(default_factory=tuple)
    sprint_plan: tuple[SprintWeek, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile": self.profile.to_dict(),
            "countdown": self.countdown.to_dict(),
            "dpo_assessment": self.dpo_assessment.to_dict(),
            "readiness_score": self.readiness_score,
            "applicable_count": self.applicable_count,
            "compliant_count": self.compliant_count,
            "in_progress_count": self.in_progress_count,
            "blocked_count": self.blocked_count,
            "not_started_count": self.not_started_count,
            "not_applicable_count": self.not_applicable_count,
            "total_remaining_hours": self.total_remaining_hours,
            "recommended_daily_hours": self.recommended_daily_hours,
            "critical_gaps": [item.to_dict() for item in self.critical_gaps],
            "controls": [item.to_dict() for item in self.controls],
            "domain_summaries": [d.to_dict() for d in self.domain_summaries],
            "sprint_plan": [s.to_dict() for s in self.sprint_plan],
        }
