export type Severity = "critical" | "high" | "medium";

export type ComplianceStatus =
  | "not_started"
  | "in_progress"
  | "blocked"
  | "compliant"
  | "not_applicable";

export type ApplicabilityRule =
  | "always"
  | "sensitive_data"
  | "cross_border"
  | "automated_profiling"
  | "high_risk_processing";

export interface StartupProfile {
  companyName: string;
  stage: "pre-seed" | "seed" | "series_a" | "growth";
  monthlyActiveUsers: number;
  processesSensitiveData: boolean;
  crossBorderTransfers: boolean;
  usesAutomatedProfiling: boolean;
  hasDesignatedDpo: boolean;
  sector: string;
}

export interface ControlItem {
  id: string;
  domain: string;
  title: string;
  titleId: string;
  uuPdpRef: string;
  severity: Severity;
  sprintWeek: 1 | 2 | 3 | 4;
  ownerRole: string;
  estimatedHours: number;
  applicability: ApplicabilityRule;
  description: string;
  evidenceRequired: string[];
  remediationSteps: string[];
}

export interface AssessmentEntry {
  controlId: string;
  status: ComplianceStatus;
  owner: string;
  evidenceLink: string;
  notes: string;
  updatedAt: string;
}

export interface CountdownInfo {
  referenceDateIso: string;
  enforcementDateIso: string;
  daysRemaining: number;
  hoursRemaining: number;
  isEnforced: boolean;
  phase: "preparation" | "final_month" | "critical_sprint" | "final_week" | "enforced";
  urgencyLabel: string;
}

export interface DpoRequirementResult {
  mandatory: boolean;
  confidence: "high" | "medium" | "advisory";
  triggers: string[];
  recommendation: string;
}

export interface DomainSummary {
  domain: string;
  totalControls: number;
  compliantCount: number;
  inProgressCount: number;
  blockedCount: number;
  notStartedCount: number;
  readinessScore: number;
  remainingHours: number;
}

export interface SprintWeekSummary {
  weekNumber: 1 | 2 | 3 | 4;
  window: string;
  label: string;
  controlIds: string[];
  openControlIds: string[];
  estimatedRemainingHours: number;
}

export interface EvaluatedControl {
  control: ControlItem;
  entry: AssessmentEntry;
  applicable: boolean;
}

export interface GapReport {
  profile: StartupProfile;
  countdown: CountdownInfo;
  dpoAssessment: DpoRequirementResult;
  readinessScore: number;
  applicableCount: number;
  compliantCount: number;
  inProgressCount: number;
  blockedCount: number;
  notStartedCount: number;
  notApplicableCount: number;
  totalRemainingHours: number;
  recommendedDailyHours: number;
  criticalGaps: EvaluatedControl[];
  controls: EvaluatedControl[];
  domainSummaries: DomainSummary[];
  sprintPlan: SprintWeekSummary[];
}
