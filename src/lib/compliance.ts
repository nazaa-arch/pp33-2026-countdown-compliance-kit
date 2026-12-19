import { DEFAULT_CONTROLS } from "./controls";
import type {
  AssessmentEntry,
  ComplianceStatus,
  ControlItem,
  CountdownInfo,
  DomainSummary,
  DpoRequirementResult,
  EvaluatedControl,
  GapReport,
  Severity,
  SprintWeekSummary,
  StartupProfile,
} from "./types";

const SEVERITY_WEIGHT: Record<Severity, number> = {
  critical: 3,
  high: 2,
  medium: 1,
};

const PROGRESS_FACTOR: Record<ComplianceStatus, number> = {
  compliant: 1.0,
  in_progress: 0.4,
  blocked: 0.1,
  not_started: 0.0,
  not_applicable: 1.0,
};

const SPRINT_META: Record<1 | 2 | 3 | 4, { window: string; label: string }> = {
  1: {
    window: "Week 1: T-30 to T-23",
    label: "Governance, RoPA, Consent & Core Encryption",
  },
  2: {
    window: "Week 2: T-22 to T-15",
    label: "Notices, DPIA, Vendors, Cross-Border & DSAR",
  },
  3: {
    window: "Week 3: T-14 to T-8",
    label: "SDK Audits, Profiling Opt-Out, Portability & Purge",
  },
  4: {
    window: "Week 4: T-7 to Launch",
    label: "Tabletop Verification, Training & Executive Sign-Off",
  },
};

export const ENFORCEMENT_ISO_WIB = "2027-01-16T00:00:00+07:00";

interface TemporalZonedLike {
  toPlainDate(): { toString(): string };
  until(
    other: TemporalZonedLike,
    options?: { largestUnit?: string; smallestUnit?: string }
  ): { days: number; hours: number; sign: number; total?(opts: { unit: string }): number };
}

interface TemporalGlobalLike {
  Now?: {
    zonedDateTimeISO(timeZone?: string): TemporalZonedLike;
  };
  PlainDate?: {
    from(item: string): {
      toPlainDateTime(time: string): {
        toZonedDateTime(timeZone: string): TemporalZonedLike;
      };
    };
  };
}

function getWibCalendarParts(date: Date): { year: number; month: number; day: number } {
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Jakarta",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  const parts = formatter.formatToParts(date);
  const year = Number(parts.find((p) => p.type === "year")?.value ?? "2026");
  const month = Number(parts.find((p) => p.type === "month")?.value ?? "12");
  const day = Number(parts.find((p) => p.type === "day")?.value ?? "17");
  return { year, month, day };
}

export function calculateCountdown(referenceDate?: Date): CountdownInfo {
  const now = referenceDate ?? new Date();
  const targetUtcMs = Date.parse(ENFORCEMENT_ISO_WIB);
  let daysRemaining: number;
  let hoursRemaining: number;
  let isEnforced = false;

  const maybeTemporal = (globalThis as { Temporal?: TemporalGlobalLike }).Temporal;
  if (maybeTemporal?.Now?.zonedDateTimeISO && maybeTemporal.PlainDate?.from && !referenceDate) {
    try {
      const nowZoned = maybeTemporal.Now.zonedDateTimeISO("Asia/Jakarta");
      const targetZoned = maybeTemporal.PlainDate.from("2027-01-16")
        .toPlainDateTime("00:00:00")
        .toZonedDateTime("Asia/Jakarta");
      const dayDiff = nowZoned.until(targetZoned, { largestUnit: "day", smallestUnit: "day" });
      const hourDiff = nowZoned.until(targetZoned, { largestUnit: "hour", smallestUnit: "hour" });
      isEnforced = hourDiff.sign < 0 || (hourDiff.sign === 0 && dayDiff.days <= 0);
      daysRemaining = dayDiff.days;
      hoursRemaining = Math.max(0, hourDiff.hours);
    } catch {
      const diffMs = targetUtcMs - now.getTime();
      isEnforced = diffMs <= 0;
      hoursRemaining = Math.max(0, Math.floor(diffMs / 3_600_000));
      const wib = getWibCalendarParts(now);
      const refUtcDay = Date.UTC(wib.year, wib.month - 1, wib.day);
      const targetUtcDay = Date.UTC(2027, 0, 16);
      daysRemaining = Math.round((targetUtcDay - refUtcDay) / 86_400_000);
    }
  } else {
    const diffMs = targetUtcMs - now.getTime();
    isEnforced = diffMs <= 0;
    hoursRemaining = Math.max(0, Math.floor(diffMs / 3_600_000));
    const wib = getWibCalendarParts(now);
    const refUtcDay = Date.UTC(wib.year, wib.month - 1, wib.day);
    const targetUtcDay = Date.UTC(2027, 0, 16);
    daysRemaining = Math.round((targetUtcDay - refUtcDay) / 86_400_000);
  }

  let phase: CountdownInfo["phase"];
  let urgencyLabel: string;

  if (isEnforced) {
    phase = "enforced";
    urgencyLabel = "PP 33/2026 Enforcement Active — Audit & Remediation Mode";
  } else if (daysRemaining <= 7) {
    phase = "final_week";
    urgencyLabel = "Final 7-Day Lock — Freeze Releases & Sign Off";
  } else if (daysRemaining <= 14) {
    phase = "critical_sprint";
    urgencyLabel = "Final 14 Days — Close Critical Gaps & Breach Drills";
  } else if (daysRemaining <= 31) {
    phase = "final_month";
    urgencyLabel = "30-Day Countdown — Active PP 33/2026 Remediation Sprint";
  } else {
    phase = "preparation";
    urgencyLabel = "Pre-Sprint Readiness — Map RoPA & Vendor DPAs";
  }

  return {
    referenceDateIso: now.toISOString(),
    enforcementDateIso: ENFORCEMENT_ISO_WIB,
    daysRemaining,
    hoursRemaining,
    isEnforced,
    phase,
    urgencyLabel,
  };
}

export function evaluateDpoRequirement(profile: StartupProfile): DpoRequirementResult {
  const triggers: string[] = [];

  if (profile.processesSensitiveData) {
    triggers.push(
      "Core or regular processing of specific/sensitive personal data (biometric, health, financial, or child data)"
    );
  }
  if (profile.usesAutomatedProfiling) {
    triggers.push("Regular and systematic monitoring or automated profiling of data subjects");
  }
  if (profile.monthlyActiveUsers >= 100_000) {
    triggers.push(
      `Large-scale user footprint (${profile.monthlyActiveUsers.toLocaleString("en-US")} MAU >= 100,000 threshold heuristic)`
    );
  }

  const mandatory = triggers.length > 0;
  const confidence: DpoRequirementResult["confidence"] =
    triggers.length >= 2 ? "high" : triggers.length === 1 ? "medium" : "advisory";

  let recommendation: string;
  if (mandatory) {
    recommendation = profile.hasDesignatedDpo
      ? "Mandatory DPO criteria triggered and DPO is designated. Verify formal charter, independence from product KPIs, and published contact channel."
      : "Mandatory DPO criteria triggered. Appoint an internal or fractional DPO immediately and publish their contact point in your Indonesian Privacy Notice.";
  } else {
    recommendation =
      "Statutory mandatory triggers not detected from current profile, but startups should still name a Privacy Lead / Fractional DPO to handle 3x24h DSAR and breach SLAs.";
  }

  return {
    mandatory,
    confidence,
    triggers,
    recommendation,
  };
}

export function isControlApplicable(control: ControlItem, profile: StartupProfile): boolean {
  switch (control.applicability) {
    case "always":
      return true;
    case "sensitive_data":
      return profile.processesSensitiveData;
    case "cross_border":
      return profile.crossBorderTransfers;
    case "automated_profiling":
      return profile.usesAutomatedProfiling;
    case "high_risk_processing":
      return (
        profile.processesSensitiveData ||
        profile.usesAutomatedProfiling ||
        profile.monthlyActiveUsers >= 100_000
      );
    default:
      return true;
  }
}

function remainingHoursFor(item: EvaluatedControl): number {
  if (item.entry.status === "compliant" || item.entry.status === "not_applicable") {
    return 0;
  }
  if (item.entry.status === "in_progress") {
    return Math.max(1, Math.floor(item.control.estimatedHours / 2));
  }
  return item.control.estimatedHours;
}

export function assessCompliance(
  profile: StartupProfile,
  entries: AssessmentEntry[],
  referenceDate?: Date,
  controls: ControlItem[] = DEFAULT_CONTROLS
): GapReport {
  const countdown = calculateCountdown(referenceDate);
  const dpoAssessment = evaluateDpoRequirement(profile);
  const entryMap = new Map<string, AssessmentEntry>();
  for (const entry of entries) {
    entryMap.set(entry.controlId.trim().toUpperCase(), entry);
  }

  const evaluated: EvaluatedControl[] = controls.map((control) => {
    const applicable = isControlApplicable(control, profile);
    const existing = entryMap.get(control.id);
    let entry: AssessmentEntry;

    if (!existing) {
      const defaultStatus: ComplianceStatus =
        control.id === "PP33-01" && profile.hasDesignatedDpo
          ? "compliant"
          : applicable
            ? "not_started"
            : "not_applicable";
      entry = {
        controlId: control.id,
        status: defaultStatus,
        owner: control.ownerRole,
        evidenceLink: "",
        notes: "",
        updatedAt: "",
      };
    } else if (!applicable && existing.status === "not_started") {
      entry = {
        ...existing,
        status: "not_applicable",
      };
    } else {
      entry = existing;
    }

    return { control, entry, applicable };
  });

  const applicableItems = evaluated.filter(
    (item) => item.applicable && item.entry.status !== "not_applicable"
  );

  const totalWeight = applicableItems.reduce(
    (acc, item) => acc + SEVERITY_WEIGHT[item.control.severity],
    0
  );
  const earnedWeight = applicableItems.reduce(
    (acc, item) =>
      acc + SEVERITY_WEIGHT[item.control.severity] * PROGRESS_FACTOR[item.entry.status],
    0
  );
  const readinessScore =
    totalWeight > 0 ? Math.round((earnedWeight / totalWeight) * 1000) / 10 : 100;

  const compliantCount = applicableItems.filter((i) => i.entry.status === "compliant").length;
  const inProgressCount = applicableItems.filter((i) => i.entry.status === "in_progress").length;
  const blockedCount = applicableItems.filter((i) => i.entry.status === "blocked").length;
  const notStartedCount = applicableItems.filter((i) => i.entry.status === "not_started").length;
  const notApplicableCount = evaluated.length - applicableItems.length;

  const totalRemainingHours = applicableItems.reduce(
    (acc, item) => acc + remainingHoursFor(item),
    0
  );
  const effectiveDays = Math.max(1, countdown.daysRemaining);
  const recommendedDailyHours = Math.round((totalRemainingHours / effectiveDays) * 10) / 10;

  const criticalGaps = applicableItems
    .filter((i) => i.control.severity === "critical" && i.entry.status !== "compliant")
    .sort((a, b) =>
      a.control.sprintWeek !== b.control.sprintWeek
        ? a.control.sprintWeek - b.control.sprintWeek
        : a.control.id.localeCompare(b.control.id)
    );

  const byDomain = new Map<string, EvaluatedControl[]>();
  for (const item of applicableItems) {
    const group = byDomain.get(item.control.domain) ?? [];
    group.push(item);
    byDomain.set(item.control.domain, group);
  }

  const domainSummaries: DomainSummary[] = Array.from(byDomain.entries())
    .map(([domain, items]) => {
      const dWeight = items.reduce((acc, i) => acc + SEVERITY_WEIGHT[i.control.severity], 0);
      const dEarned = items.reduce(
        (acc, i) => acc + SEVERITY_WEIGHT[i.control.severity] * PROGRESS_FACTOR[i.entry.status],
        0
      );
      const dScore = dWeight > 0 ? Math.round((dEarned / dWeight) * 1000) / 10 : 100;
      return {
        domain,
        totalControls: items.length,
        compliantCount: items.filter((i) => i.entry.status === "compliant").length,
        inProgressCount: items.filter((i) => i.entry.status === "in_progress").length,
        blockedCount: items.filter((i) => i.entry.status === "blocked").length,
        notStartedCount: items.filter((i) => i.entry.status === "not_started").length,
        readinessScore: dScore,
        remainingHours: items.reduce((acc, i) => acc + remainingHoursFor(i), 0),
      };
    })
    .sort((a, b) =>
      a.readinessScore !== b.readinessScore
        ? a.readinessScore - b.readinessScore
        : a.domain.localeCompare(b.domain)
    );

  const sprintPlan: SprintWeekSummary[] = ([1, 2, 3, 4] as const).map((weekNumber) => {
    const items = evaluated.filter((i) => i.applicable && i.control.sprintWeek === weekNumber);
    const openItems = items.filter(
      (i) => i.entry.status !== "compliant" && i.entry.status !== "not_applicable"
    );
    return {
      weekNumber,
      window: SPRINT_META[weekNumber].window,
      label: SPRINT_META[weekNumber].label,
      controlIds: items.map((i) => i.control.id),
      openControlIds: openItems.map((i) => i.control.id),
      estimatedRemainingHours: openItems.reduce((acc, i) => acc + remainingHoursFor(i), 0),
    };
  });

  return {
    profile,
    countdown,
    dpoAssessment,
    readinessScore,
    applicableCount: applicableItems.length,
    compliantCount,
    inProgressCount,
    blockedCount,
    notStartedCount,
    notApplicableCount,
    totalRemainingHours,
    recommendedDailyHours,
    criticalGaps,
    controls: evaluated,
    domainSummaries,
    sprintPlan,
  };
}

export function exportMarkdownReport(report: GapReport): string {
  const lines = [
    `# PP 33/2026 Compliance Gap Report — ${report.profile.companyName}`,
    "",
    "- **Enforcement Deadline:** 16 January 2027 (WIB)",
    `- **Days Remaining:** ${report.countdown.daysRemaining} days (${report.countdown.urgencyLabel})`,
    `- **Readiness Score:** ${report.readinessScore.toFixed(1)}%`,
    `- **Applicable Controls:** ${report.applicableCount} (Compliant: ${report.compliantCount}, In Progress: ${report.inProgressCount}, Blocked: ${report.blockedCount}, Not Started: ${report.notStartedCount})`,
    `- **Estimated Remaining Effort:** ${report.totalRemainingHours}h (~${report.recommendedDailyHours}h/day pace)`,
    "",
    "## DPO Requirement Assessment (UU PDP Art. 53)",
    `- **Mandatory DPO Triggered:** ${report.dpoAssessment.mandatory ? "Yes" : "No"} (confidence: ${report.dpoAssessment.confidence})`,
    `- **Recommendation:** ${report.dpoAssessment.recommendation}`,
    ...report.dpoAssessment.triggers.map((t) => `  - Trigger: ${t}`),
    "",
    "## Critical Open Gaps",
  ];

  if (report.criticalGaps.length === 0) {
    lines.push("- None. All applicable critical controls are compliant.");
  } else {
    for (const item of report.criticalGaps) {
      lines.push(
        `- **${item.control.id}** [${item.entry.status}] ${item.control.title} (${item.control.uuPdpRef}) — Owner: ${item.entry.owner || item.control.ownerRole}, Est: ${item.control.estimatedHours}h`
      );
    }
  }

  lines.push("", "## 30-Day Remediation Sprint");
  for (const week of report.sprintPlan) {
    const open = week.openControlIds.length > 0 ? week.openControlIds.join(", ") : "All complete";
    lines.push(
      `- **${week.window} (${week.label})**: ${week.openControlIds.length} open (${week.estimatedRemainingHours}h) -> ${open}`
    );
  }

  return lines.join("\n") + "\n";
}
