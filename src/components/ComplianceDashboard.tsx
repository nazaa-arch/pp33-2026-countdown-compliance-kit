"use client";

import { useEffect, useId, useMemo, useState } from "react";
import { assessCompliance, exportMarkdownReport } from "@/lib/compliance";
import { DEFAULT_CONTROLS } from "@/lib/controls";
import type {
  AssessmentEntry,
  ComplianceStatus,
  Severity,
  StartupProfile,
} from "@/lib/types";

const STORAGE_KEY = "pp33-2026-countdown-assessment-v1";

const DEFAULT_PROFILE: StartupProfile = {
  companyName: "Nusantara SaaS Labs",
  stage: "seed",
  monthlyActiveUsers: 45000,
  processesSensitiveData: false,
  crossBorderTransfers: true,
  usesAutomatedProfiling: false,
  hasDesignatedDpo: false,
  sector: "B2B SaaS / Fintech",
};

const STATUS_LABELS: Record<ComplianceStatus, string> = {
  not_started: "Not started",
  in_progress: "In progress",
  blocked: "Blocked",
  compliant: "Compliant",
  not_applicable: "Not applicable",
};

function createInitialEntries(): AssessmentEntry[] {
  return DEFAULT_CONTROLS.map((ctrl) => ({
    controlId: ctrl.id,
    status: "not_started",
    owner: ctrl.ownerRole,
    evidenceLink: "",
    notes: "",
    updatedAt: "",
  }));
}

export function ComplianceDashboard() {
  const [profile, setProfile] = useState<StartupProfile>(DEFAULT_PROFILE);
  const [entries, setEntries] = useState<AssessmentEntry[]>(createInitialEntries);
  const [searchQuery, setSearchQuery] = useState("");
  const [domainFilter, setDomainFilter] = useState("all");
  const [severityFilter, setSeverityFilter] = useState<"all" | Severity>("all");
  const [statusFilter, setStatusFilter] = useState<"all" | ComplianceStatus>("all");
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});
  const [announcement, setAnnouncement] = useState("");
  const [hydrated, setHydrated] = useState(false);

  const companyInputId = useId();
  const stageInputId = useId();
  const mauInputId = useId();
  const searchInputId = useId();
  const domainSelectId = useId();
  const severitySelectId = useId();
  const statusSelectId = useId();

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved) as {
          profile?: StartupProfile;
          entries?: AssessmentEntry[];
        };
        if (parsed.profile) {
          setProfile(parsed.profile);
        }
        if (Array.isArray(parsed.entries) && parsed.entries.length > 0) {
          setEntries(parsed.entries);
        }
      }
    } catch {
      // Ignore malformed local storage data and retain starter state
    } finally {
      setHydrated(true);
    }
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ profile, entries }));
    } catch {
      // Ignore storage quota errors
    }
  }, [profile, entries, hydrated]);

  const report = useMemo(() => assessCompliance(profile, entries), [profile, entries]);

  const domains = useMemo(
    () => Array.from(new Set(DEFAULT_CONTROLS.map((c) => c.domain))),
    []
  );

  const visibleControls = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    return report.controls.filter((item) => {
      if (domainFilter !== "all" && item.control.domain !== domainFilter) {
        return false;
      }
      if (severityFilter !== "all" && item.control.severity !== severityFilter) {
        return false;
      }
      if (statusFilter !== "all" && item.entry.status !== statusFilter) {
        return false;
      }
      if (query.length > 0) {
        const haystack = [
          item.control.id,
          item.control.title,
          item.control.titleId,
          item.control.uuPdpRef,
          item.control.domain,
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(query)) {
          return false;
        }
      }
      return true;
    });
  }, [report.controls, domainFilter, severityFilter, statusFilter, searchQuery]);

  function updateEntry(
    controlId: string,
    patch: Partial<Omit<AssessmentEntry, "controlId">>
  ) {
    const nowIso = new Date().toISOString();
    setEntries((prev) => {
      const exists = prev.some((e) => e.controlId === controlId);
      if (!exists) {
        return [
          ...prev,
          {
            controlId,
            status: patch.status ?? "not_started",
            owner: patch.owner ?? "",
            evidenceLink: patch.evidenceLink ?? "",
            notes: patch.notes ?? "",
            updatedAt: nowIso,
          },
        ];
      }
      return prev.map((e) =>
        e.controlId === controlId ? { ...e, ...patch, updatedAt: nowIso } : e
      );
    });
  }

  function handleDownloadJson() {
    const payload = {
      schema_version: "1.0",
      enforcement_date: "2027-01-16",
      profile: {
        company_name: profile.companyName,
        stage: profile.stage,
        monthly_active_users: profile.monthlyActiveUsers,
        processes_sensitive_data: profile.processesSensitiveData,
        cross_border_transfers: profile.crossBorderTransfers,
        uses_automated_profiling: profile.usesAutomatedProfiling,
        has_designated_dpo: profile.hasDesignatedDpo,
        sector: profile.sector,
      },
      entries: entries.map((e) => ({
        control_id: e.controlId,
        status: e.status,
        owner: e.owner,
        evidence_link: e.evidenceLink,
        notes: e.notes,
        updated_at: e.updatedAt,
      })),
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "pp33-assessment.json";
    link.click();
    URL.revokeObjectURL(url);
    setAnnouncement("Exported assessment JSON compatible with the Python CLI.");
  }

  function handleDownloadMarkdown() {
    const md = exportMarkdownReport(report);
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "pp33-gap-report.md";
    link.click();
    URL.revokeObjectURL(url);
    setAnnouncement("Exported PP 33/2026 Markdown gap report.");
  }

  function handleResetChecklist() {
    setProfile(DEFAULT_PROFILE);
    setEntries(createInitialEntries());
    setExpandedIds({});
    setAnnouncement("Checklist reset to default startup baseline.");
  }

  return (
    <div className="shell">
      <header className="top-header">
        <div className="title-block">
          <h1>PP 33/2026 30-Day Countdown Compliance Checklist</h1>
          <p>
            Interactive UU PDP (UU No. 27/2022) &amp; PP 33/2026 readiness gap tracker for
            Indonesian startup teams preparing for enforcement on 16 January 2027 (WIB).
          </p>
        </div>

        <section className="countdown-panel" aria-label="Enforcement countdown">
          <div className="countdown-row">
            <span className="countdown-value tabular">
              {report.countdown.isEnforced
                ? "ENFORCEMENT ACTIVE"
                : `${report.countdown.daysRemaining} days left`}
            </span>
            <span className="mono countdown-meta tabular">
              Target: 2027-01-16 00:00 WIB ({report.countdown.hoursRemaining}h)
            </span>
          </div>
          <div className="countdown-meta">{report.countdown.urgencyLabel}</div>
          <div
            className="progress-track"
            role="progressbar"
            aria-label="Overall PP 33/2026 readiness score"
            aria-valuenow={Math.round(report.readinessScore)}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div
              className="progress-fill"
              style={{ width: `${Math.min(100, Math.max(0, report.readinessScore))}%` }}
            />
          </div>
          <div className="countdown-row countdown-meta tabular">
            <span>Readiness: {report.readinessScore.toFixed(1)}%</span>
            <span>
              Remaining effort: {report.totalRemainingHours}h (~
              {report.recommendedDailyHours}h/day)
            </span>
          </div>
        </section>
      </header>

      <div aria-live="polite" className="sr-only">
        {announcement}
      </div>

      <main id="main-content" tabIndex={-1} className="workspace-grid">
        <aside className="panel stack-md" aria-label="Startup profile and sprint summary">
          <section>
            <h2>Startup Profile &amp; Scope</h2>
            <div className="stack-sm">
              <div className="field">
                <label htmlFor={companyInputId}>Startup name</label>
                <input
                  id={companyInputId}
                  type="text"
                  value={profile.companyName}
                  onChange={(e) =>
                    setProfile((p) => ({ ...p, companyName: e.target.value }))
                  }
                />
              </div>

              <div className="field">
                <label htmlFor={stageInputId}>Company stage</label>
                <select
                  id={stageInputId}
                  value={profile.stage}
                  onChange={(e) =>
                    setProfile((p) => ({
                      ...p,
                      stage: e.target.value as StartupProfile["stage"],
                    }))
                  }
                >
                  <option value="pre-seed">Pre-seed</option>
                  <option value="seed">Seed</option>
                  <option value="series_a">Series A</option>
                  <option value="growth">Growth / Series B+</option>
                </select>
              </div>

              <div className="field">
                <label htmlFor={mauInputId}>Monthly active users (MAU)</label>
                <input
                  id={mauInputId}
                  type="number"
                  min={0}
                  step={1000}
                  value={profile.monthlyActiveUsers}
                  onChange={(e) =>
                    setProfile((p) => ({
                      ...p,
                      monthlyActiveUsers: Math.max(0, Number(e.target.value) || 0),
                    }))
                  }
                />
              </div>

              <fieldset className="toggle-group">
                <legend>Processing triggers</legend>

                <label className="toggle-row">
                  <input
                    type="checkbox"
                    checked={profile.processesSensitiveData}
                    onChange={(e) =>
                      setProfile((p) => ({
                        ...p,
                        processesSensitiveData: e.target.checked,
                      }))
                    }
                  />
                  <span>Processes specific / sensitive data (KYC, health, financial)</span>
                </label>

                <label className="toggle-row">
                  <input
                    type="checkbox"
                    checked={profile.crossBorderTransfers}
                    onChange={(e) =>
                      setProfile((p) => ({
                        ...p,
                        crossBorderTransfers: e.target.checked,
                      }))
                    }
                  />
                  <span>Uses overseas cloud or SaaS (cross-border transfer)</span>
                </label>

                <label className="toggle-row">
                  <input
                    type="checkbox"
                    checked={profile.usesAutomatedProfiling}
                    onChange={(e) =>
                      setProfile((p) => ({
                        ...p,
                        usesAutomatedProfiling: e.target.checked,
                      }))
                    }
                  />
                  <span>Uses automated scoring or profiling</span>
                </label>

                <label className="toggle-row">
                  <input
                    type="checkbox"
                    checked={profile.hasDesignatedDpo}
                    onChange={(e) =>
                      setProfile((p) => ({
                        ...p,
                        hasDesignatedDpo: e.target.checked,
                      }))
                    }
                  />
                  <span>Designated internal or fractional DPO</span>
                </label>
              </fieldset>

              <div
                className={`dpo-callout ${
                  !report.dpoAssessment.mandatory || profile.hasDesignatedDpo ? "ready" : ""
                }`}
              >
                <strong>
                  DPO Assessment:{" "}
                  {report.dpoAssessment.mandatory
                    ? `Mandatory trigger (${report.dpoAssessment.confidence})`
                    : "Advisory"}
                </strong>
                <span>{report.dpoAssessment.recommendation}</span>
              </div>
            </div>
          </section>

          <section>
            <h2>30-Day Remediation Sprint</h2>
            <ul className="sprint-list">
              {report.sprintPlan.map((week) => (
                <li key={week.weekNumber} className="sprint-item">
                  <div className="sprint-item-head">
                    <span>{week.window}</span>
                    <span className="tabular">{week.estimatedRemainingHours}h</span>
                  </div>
                  <div className="countdown-meta">{week.label}</div>
                  <div className="mono countdown-meta">
                    {week.openControlIds.length === 0
                      ? "All controls complete"
                      : `Open: ${week.openControlIds.join(", ")}`}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        </aside>

        <section className="stack-md" aria-label="Compliance gap ledger">
          <div className="metrics-strip">
            <div className="metric-box">
              <div className="metric-label">Applicable controls</div>
              <div className="metric-val tabular">{report.applicableCount}</div>
            </div>
            <div className="metric-box">
              <div className="metric-label">Compliant</div>
              <div className="metric-val tabular" style={{ color: "var(--emerald)" }}>
                {report.compliantCount}
              </div>
            </div>
            <div className="metric-box">
              <div className="metric-label">Critical open gaps</div>
              <div className="metric-val tabular" style={{ color: "var(--crimson)" }}>
                {report.criticalGaps.length}
              </div>
            </div>
            <div className="metric-box">
              <div className="metric-label">Blocked</div>
              <div className="metric-val tabular" style={{ color: "var(--amber)" }}>
                {report.blockedCount}
              </div>
            </div>
          </div>

          <div className="panel">
            <div className="actions-row">
              <h2 style={{ margin: 0 }}>PP 33/2026 Compliance Ledger</h2>
              <div className="control-controls">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleDownloadJson}
                >
                  Export CLI JSON
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={handleDownloadMarkdown}
                >
                  Export Markdown Report
                </button>
                <button type="button" className="btn" onClick={handleResetChecklist}>
                  Reset
                </button>
              </div>
            </div>

            <search>
              <form
                className="filter-bar"
                onSubmit={(e) => {
                  e.preventDefault();
                }}
              >
                <div className="field">
                  <label htmlFor={searchInputId}>Search controls or UU PDP article</label>
                  <input
                    id={searchInputId}
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="e.g. DPO, Art. 46, breach, consent"
                  />
                </div>

                <div className="field">
                  <label htmlFor={domainSelectId}>Domain</label>
                  <select
                    id={domainSelectId}
                    value={domainFilter}
                    onChange={(e) => setDomainFilter(e.target.value)}
                  >
                    <option value="all">All domains</option>
                    {domains.map((domain) => (
                      <option key={domain} value={domain}>
                        {domain}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="field">
                  <label htmlFor={severitySelectId}>Severity</label>
                  <select
                    id={severitySelectId}
                    value={severityFilter}
                    onChange={(e) =>
                      setSeverityFilter(e.target.value as "all" | Severity)
                    }
                  >
                    <option value="all">All severities</option>
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                  </select>
                </div>

                <div className="field">
                  <label htmlFor={statusSelectId}>Status</label>
                  <select
                    id={statusSelectId}
                    value={statusFilter}
                    onChange={(e) =>
                      setStatusFilter(e.target.value as "all" | ComplianceStatus)
                    }
                  >
                    <option value="all">All statuses</option>
                    <option value="not_started">Not started</option>
                    <option value="in_progress">In progress</option>
                    <option value="blocked">Blocked</option>
                    <option value="compliant">Compliant</option>
                    <option value="not_applicable">Not applicable</option>
                  </select>
                </div>
              </form>
            </search>

            <ul className="control-list">
              {visibleControls.map(({ control, entry, applicable }) => {
                const isExpanded = Boolean(expandedIds[control.id]);
                const statusSelectControlId = `status-${control.id}`;
                const ownerInputControlId = `owner-${control.id}`;
                const evidenceInputControlId = `evidence-${control.id}`;
                const notesInputControlId = `notes-${control.id}`;

                return (
                  <li
                    key={control.id}
                    className={`control-row ${applicable ? "" : "is-na"}`}
                  >
                    <div className="control-head">
                      <div>
                        <div className="control-badges">
                          <span className="badge mono">{control.id}</span>
                          <span className={`badge badge-${control.severity}`}>
                            {control.severity}
                          </span>
                          <span className="badge">Week {control.sprintWeek}</span>
                          <span className="badge">{control.domain}</span>
                          <span className="badge mono">{control.uuPdpRef}</span>
                        </div>
                        <h3 className="control-title">{control.title}</h3>
                        <p className="control-title-id" lang="id">
                          {control.titleId}
                        </p>
                      </div>

                      <div className="control-controls">
                        <label htmlFor={statusSelectControlId} className="sr-only">
                          Status for {control.id}
                        </label>
                        <select
                          id={statusSelectControlId}
                          className="status-select"
                          value={entry.status}
                          onChange={(e) => {
                            const next = e.target.value as ComplianceStatus;
                            updateEntry(control.id, { status: next });
                            setAnnouncement(
                              `${control.id} marked as ${STATUS_LABELS[next]}.`
                            );
                          }}
                        >
                          <option value="not_started">Not started</option>
                          <option value="in_progress">In progress</option>
                          <option value="blocked">Blocked</option>
                          <option value="compliant">Compliant</option>
                          <option value="not_applicable">Not applicable</option>
                        </select>

                        <button
                          type="button"
                          className="btn"
                          aria-expanded={isExpanded}
                          onClick={() =>
                            setExpandedIds((prev) => ({
                              ...prev,
                              [control.id]: !prev[control.id],
                            }))
                          }
                        >
                          {isExpanded ? "Hide guidance" : "Details & evidence"}
                        </button>
                      </div>
                    </div>

                    {isExpanded && (
                      <div className="control-details">
                        <p style={{ margin: 0 }}>{control.description}</p>
                        <div className="two-col-meta">
                          <div>
                            <strong>Required evidence</strong>
                            <ul>
                              {control.evidenceRequired.map((ev) => (
                                <li key={ev}>{ev}</li>
                              ))}
                            </ul>
                          </div>
                          <div>
                            <strong>Startup remediation steps</strong>
                            <ol>
                              {control.remediationSteps.map((step) => (
                                <li key={step}>{step}</li>
                              ))}
                            </ol>
                          </div>
                        </div>

                        <div className="two-col-meta">
                          <div className="field">
                            <label htmlFor={ownerInputControlId}>Assigned owner</label>
                            <input
                              id={ownerInputControlId}
                              type="text"
                              value={entry.owner}
                              onChange={(e) =>
                                updateEntry(control.id, { owner: e.target.value })
                              }
                            />
                          </div>
                          <div className="field">
                            <label htmlFor={evidenceInputControlId}>
                              Evidence URL or doc reference
                            </label>
                            <input
                              id={evidenceInputControlId}
                              type="text"
                              value={entry.evidenceLink}
                              placeholder="https://notion.so/..."
                              onChange={(e) =>
                                updateEntry(control.id, {
                                  evidenceLink: e.target.value,
                                })
                              }
                            />
                          </div>
                        </div>

                        <div className="field">
                          <label htmlFor={notesInputControlId}>Implementation notes</label>
                          <textarea
                            id={notesInputControlId}
                            rows={2}
                            value={entry.notes}
                            onChange={(e) =>
                              updateEntry(control.id, { notes: e.target.value })
                            }
                          />
                        </div>
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <span>
          PP 33/2026 &amp; UU No. 27/2022 Startup Compliance Kit — Not legal advice; verify
          final filings with qualified Indonesian PDP counsel.
        </span>
        <span className="mono">CLI sync: python -m pp33_compliance assess -f pp33-assessment.json</span>
      </footer>
    </div>
  );
}
