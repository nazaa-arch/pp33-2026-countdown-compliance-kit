"""Catalog of PP 33/2026 & UU PDP compliance controls for startups."""

from __future__ import annotations

from .models import ControlItem, Severity

DEFAULT_CONTROLS: tuple[ControlItem, ...] = (
    ControlItem(
        id="PP33-01",
        domain="Governance & DPO",
        title="Appoint or Scope Data Protection Officer (DPO)",
        title_id="Penunjukan & Tugas Pejabat Pelindung Data Pribadi (PPDP/DPO)",
        uu_pdp_ref="UU 27/2022 Art. 53-54; PP 33/2026 Governance",
        severity=Severity.CRITICAL,
        sprint_week=1,
        owner_role="Founder / Legal",
        estimated_hours=6,
        applicability="always",
        description=(
            "Assess mandatory DPO thresholds (large-scale monitoring or core sensitive data "
            "processing) and formally assign internal or fractional DPO accountability."
        ),
        evidence_required=(
            "Signed DPO appointment letter or fractional DPO engagement memo",
            "Public DPO contact channel published in Privacy Notice",
        ),
        remediation_steps=(
            "Evaluate UU PDP Art. 53 criteria against active user volume and data types",
            "Issue formal charter separating DPO advisory duties from conflict-of-interest roles",
            "Publish dedicated privacy@ or dpo@ contact address",
        ),
    ),
    ControlItem(
        id="PP33-02",
        domain="Governance & DPO",
        title="Build Record of Processing Activities (RoPA)",
        title_id="Inventarisasi Daftar Aktivitas Pemrosesan Data (RoPA)",
        uu_pdp_ref="UU 27/2022 Art. 31; PP 33/2026 Accountability",
        severity=Severity.CRITICAL,
        sprint_week=1,
        owner_role="Product / Legal",
        estimated_hours=10,
        applicability="always",
        description=(
            "Document every personal data flow across signup, billing, analytics, HR, and "
            "customer support including purpose, lawful basis, storage location, and retention."
        ),
        evidence_required=(
            "Up-to-date RoPA register covering production databases and SaaS tools",
            "Data flow diagram mapping ingestion to deletion",
        ),
        remediation_steps=(
            "Inventory all tables, event streams, and third-party SaaS holding user PII",
            "Tag each data category as General or Specific (Sensitive) personal data",
            "Assign business owner and retention TTL per dataset",
        ),
    ),
    ControlItem(
        id="PP33-03",
        domain="Legal Basis & Consent",
        title="Map Lawful Basis & Fix Consent Capture",
        title_id="Pemetaan Dasar Pemrosesan & Persetujuan Eksplisit",
        uu_pdp_ref="UU 27/2022 Art. 20-24; PP 33/2026 Consent Standards",
        severity=Severity.CRITICAL,
        sprint_week=1,
        owner_role="Product / Engineering",
        estimated_hours=8,
        applicability="always",
        description=(
            "Ensure every processing purpose relies on a valid lawful basis and remove "
            "bundled or pre-ticked consent checkboxes in onboarding and marketing flows."
        ),
        evidence_required=(
            "Consent audit log storing timestamp, notice version, user ID, and scope",
            "Unbundled UI screenshots for registration, marketing, and cookie consent",
        ),
        remediation_steps=(
            "Separate Terms of Service acceptance from optional marketing consent",
            "Persist immutable consent audit records in backend database",
            "Add one-click consent withdrawal setting inside account preferences",
        ),
    ),
    ControlItem(
        id="PP33-04",
        domain="Legal Basis & Consent",
        title="Publish Bilingual Indonesian Privacy Notice",
        title_id="Kebijakan Privasi Bahasa Indonesia yang Transparan",
        uu_pdp_ref="UU 27/2022 Art. 21; PP 33/2026 Transparency",
        severity=Severity.HIGH,
        sprint_week=2,
        owner_role="Legal / Content",
        estimated_hours=6,
        applicability="always",
        description=(
            "Provide an accessible, plain-language Bahasa Indonesia privacy notice detailing "
            "purposes, data categories, retention periods, cross-border transfers, and rights."
        ),
        evidence_required=(
            "Published Indonesian Privacy Notice with version number and effective date",
            "Just-in-time disclosure links at signup and payment screens",
        ),
        remediation_steps=(
            "Draft Bahasa Indonesia notice aligned with RoPA inventory",
            "List third-party processor categories and overseas hosting regions",
            "Deploy versioned notice page and notify existing users of material updates",
        ),
    ),
    ControlItem(
        id="PP33-05",
        domain="Legal Basis & Consent",
        title="Verify Child & Guardian Consent Controls",
        title_id="Mekanisme Persetujuan Anak & Wali",
        uu_pdp_ref="UU 27/2022 Art. 25",
        severity=Severity.HIGH,
        sprint_week=2,
        owner_role="Product / Legal",
        estimated_hours=5,
        applicability="always",
        description=(
            "Implement age-gating or verifiable parental/guardian consent if minors can access "
            "the platform, or document technical prevention of underage signups."
        ),
        evidence_required=(
            "Age verification policy and onboarding gate specification",
            "Guardian consent verification flow (if minors are served)",
        ),
        remediation_steps=(
            "Review user demographics and onboarding terms for age restrictions",
            "Add date-of-birth or age attestation check during account creation",
            "Block or route underage accounts through guardian verification",
        ),
    ),
    ControlItem(
        id="PP33-06",
        domain="Security & DPIA",
        title="Harden Specific / Sensitive Personal Data Controls",
        title_id="Perlindungan Ketat Data Pribadi Bersifat Spesifik",
        uu_pdp_ref="UU 27/2022 Art. 4(2) & Art. 35",
        severity=Severity.CRITICAL,
        sprint_week=1,
        owner_role="Security / Engineering",
        estimated_hours=12,
        applicability="sensitive_data",
        description=(
            "Apply heightened safeguards for health, biometric, genetic, financial, child, or "
            "criminal-record data including column-level encryption and strict RBAC."
        ),
        evidence_required=(
            "RBAC access matrix and secrets/KMS key management policy",
            "Field-level encryption or tokenization config for sensitive columns",
        ),
        remediation_steps=(
            "Segregate sensitive attributes (NIK, biometrics, health, financial) from general logs",
            "Enforce MFA and least-privilege IAM roles on production stores",
            "Scrub sensitive fields from APM traces, error trackers, and analytics events",
        ),
    ),
    ControlItem(
        id="PP33-07",
        domain="Security & DPIA",
        title="Complete Data Protection Impact Assessment (DPIA)",
        title_id="Penilaian Dampak Pelindungan Data Pribadi (DPIA)",
        uu_pdp_ref="UU 27/2022 Art. 34; PP 33/2026 Risk Assessment",
        severity=Severity.HIGH,
        sprint_week=2,
        owner_role="Legal / Security",
        estimated_hours=8,
        applicability="high_risk_processing",
        description=(
            "Conduct and sign off a DPIA for high-risk processing: large-scale user tracking, "
            "sensitive personal data, AI profiling, or systematic monitoring."
        ),
        evidence_required=(
            "Completed DPIA document with residual risk sign-off",
            "Mitigation tracker for high/critical privacy risks",
        ),
        remediation_steps=(
            "Identify high-risk product features (scoring, KYC, biometrics, geo-tracking)",
            "Score necessity, proportionality, and breach impact",
            "Document technical and organizational mitigations before launch",
        ),
    ),
    ControlItem(
        id="PP33-08",
        domain="Breach & Notification",
        title="Operationalize 3x24-Hour Breach Notification Runbook",
        title_id="Prosedur Notifikasi Kegagalan Pelindungan Data 3x24 Jam",
        uu_pdp_ref="UU 27/2022 Art. 46; PP 33/2026 Breach Reporting",
        severity=Severity.CRITICAL,
        sprint_week=1,
        owner_role="Security / Founder",
        estimated_hours=8,
        applicability="always",
        description=(
            "Establish an incident response playbook capable of notifying the PDP Authority "
            "and affected data subjects in writing within 3x24 hours (72 hours) of discovery."
        ),
        evidence_required=(
            "Tested 72-hour breach escalation runbook and notification templates (ID/EN)",
            "Tabletop simulation log with engineering, legal, and comms leads",
        ),
        remediation_steps=(
            "Define P0/P1 privacy incident severity triggers and 24/7 on-call escalation",
            "Pre-draft regulator and user notice templates covering Art. 46 mandatory elements",
            "Run a 60-minute breach tabletop drill before enforcement date",
        ),
    ),
    ControlItem(
        id="PP33-09",
        domain="Breach & Notification",
        title="Enable Audit Trail & Unauthorized Access Alerting",
        title_id="Logging Akses Data & Deteksi Insiden Keamanan",
        uu_pdp_ref="UU 27/2022 Art. 35 & Art. 39",
        severity=Severity.HIGH,
        sprint_week=2,
        owner_role="Engineering / Infra",
        estimated_hours=8,
        applicability="always",
        description=(
            "Log all administrative reads, bulk exports, and permission changes on personal "
            "data stores with tamper-resistant retention and anomaly alerts."
        ),
        evidence_required=(
            "Centralized immutable audit log configuration",
            "Alert rules for bulk PII export, failed admin logins, and token leaks",
        ),
        remediation_steps=(
            "Forward DB audit logs, IAM events, and admin panel actions to SIEM/log sink",
            "Configure alerts for unusual query volume or off-hours exports",
            "Verify log retention covers incident investigation needs without storing raw secrets",
        ),
    ),
    ControlItem(
        id="PP33-10",
        domain="Data Subject Rights",
        title="Launch DSAR Fulfillment Workflow (3x24h SLA)",
        title_id="Alur Pemenuhan Hak Subjek Data (Akses, Koreksi, Hapus)",
        uu_pdp_ref="UU 27/2022 Art. 5-13 & Art. 40-44",
        severity=Severity.HIGH,
        sprint_week=2,
        owner_role="Product / Support",
        estimated_hours=10,
        applicability="always",
        description=(
            "Provide an intake form and internal fulfillment SOP to verify identity and fulfill "
            "access, rectification, restriction, and deletion requests within statutory timelines."
        ),
        evidence_required=(
            "Self-service privacy request form or dedicated support queue",
            "DSAR verification & fulfillment SLA tracking spreadsheet/ticket workflow",
        ),
        remediation_steps=(
            "Expose 'Delete Account / Export My Data' or verified support intake channel",
            "Implement identity verification to prevent social-engineered disclosures",
            "Build admin script or endpoint to cascade deletion/rectification across systems",
        ),
    ),
    ControlItem(
        id="PP33-11",
        domain="Data Subject Rights",
        title="Add Automated Profiling & Decision Opt-Out",
        title_id="Hak Keberatan atas Pemrosesan Otomatis & Profiling",
        uu_pdp_ref="UU 27/2022 Art. 10",
        severity=Severity.MEDIUM,
        sprint_week=3,
        owner_role="Product / ML",
        estimated_hours=6,
        applicability="automated_profiling",
        description=(
            "Allow users to object to solely automated decision-making or profiling that "
            "produces legal or significant effects (e.g., credit scoring, fraud auto-ban)."
        ),
        evidence_required=(
            "Human-review appeal workflow for automated decisions",
            "Disclosure of automated profiling logic in Privacy Notice",
        ),
        remediation_steps=(
            "Identify ML/rule-based scoring flows affecting user eligibility or pricing",
            "Add manual review escalation path for contested automated decisions",
            "Respect user opt-out flags for behavioral profiling",
        ),
    ),
    ControlItem(
        id="PP33-12",
        domain="Data Subject Rights",
        title="Support Structured Data Portability Export",
        title_id="Ekspor Portabilitas Data Pribadi Terstruktur",
        uu_pdp_ref="UU 27/2022 Art. 13",
        severity=Severity.MEDIUM,
        sprint_week=3,
        owner_role="Engineering",
        estimated_hours=6,
        applicability="always",
        description=(
            "Enable users to obtain their provided personal data in a commonly used, "
            "machine-readable format (JSON or CSV)."
        ),
        evidence_required=(
            "Verified JSON/CSV export endpoint or support tooling",
            "Test output verifying completeness and absence of other users' PII",
        ),
        remediation_steps=(
            "Define export schema covering profile, transactions, and user-submitted content",
            "Generate signed, time-limited download links after authentication",
        ),
    ),
    ControlItem(
        id="PP33-13",
        domain="Cross-Border Transfer",
        title="Validate Cross-Border Transfer Safeguards",
        title_id="Kepatuhan Transfer Data Pribadi ke Luar Negeri",
        uu_pdp_ref="UU 27/2022 Art. 56; PP 33/2026 Cross-Border",
        severity=Severity.CRITICAL,
        sprint_week=2,
        owner_role="Legal / Infra",
        estimated_hours=8,
        applicability="cross_border",
        description=(
            "Document legal mechanism (equivalent destination protection, binding contractual "
            "clauses, or explicit user consent) for every overseas cloud region and SaaS vendor."
        ),
        evidence_required=(
            "Cross-border transfer register listing country, vendor, and Art. 56 basis",
            "Executed Standard Contractual Clauses / DPA with overseas processors",
        ),
        remediation_steps=(
            "Audit AWS/GCP/Vercel/Supabase/LLM regions where Indonesian user PII is routed",
            "Execute DPAs with cross-border transfer clauses for each foreign vendor",
            "Disclose overseas transfers and obtain Art. 56(4) consent where required",
        ),
    ),
    ControlItem(
        id="PP33-14",
        domain="Vendor & Processor",
        title="Execute Data Processing Agreements (DPAs) with Vendors",
        title_id="Perjanjian Pemrosesan Data (DPA) dengan Pihak Ketiga",
        uu_pdp_ref="UU 27/2022 Art. 50-51",
        severity=Severity.CRITICAL,
        sprint_week=2,
        owner_role="Legal / Procurement",
        estimated_hours=10,
        applicability="always",
        description=(
            "Ensure all cloud hosts, payment gateways, CRM, email, and AI API vendors sign "
            "written instructions, security duties, sub-processor rules, and breach notice SLAs."
        ),
        evidence_required=(
            "Signed vendor DPA tracker for Tier-1 and Tier-2 processors",
            "Sub-processor list linked from Privacy Notice or Trust page",
        ),
        remediation_steps=(
            "Rank active vendors by PII volume and sensitivity",
            "Counter-sign vendor DPAs or attach UU PDP addendum for local processors",
            "Verify vendor breach notification SLA is <= 24-48 hours so controller meets 72h limit",
        ),
    ),
    ControlItem(
        id="PP33-15",
        domain="Vendor & Processor",
        title="Audit Client-Side SDKs, Trackers & AI APIs",
        title_id="Audit SDK Pihak Ketiga, Analitik & Integrasi API",
        uu_pdp_ref="UU 27/2022 Art. 20 & Art. 51",
        severity=Severity.HIGH,
        sprint_week=3,
        owner_role="Engineering",
        estimated_hours=6,
        applicability="always",
        description=(
            "Eliminate undocumented data leakage via mobile SDKs, session replays, pixels, "
            "and LLM prompts by enforcing PII redaction and consent gating."
        ),
        evidence_required=(
            "Inventory of frontend trackers and mobile SDKs with consent triggers",
            "PII masking rule verified on analytics and AI gateway payloads",
        ),
        remediation_steps=(
            "Inspect network calls on web/mobile builds for unconsented tracking IDs",
            "Disable session replay masking bypasses on form inputs",
            "Ensure zero-data-retention or enterprise DPA agreements for external LLM APIs",
        ),
    ),
    ControlItem(
        id="PP33-16",
        domain="Security & DPIA",
        title="Enforce Encryption, TLS & Secrets Hygiene",
        title_id="Enkripsi Data Saat Disimpan & Transit serta Manajemen Kunci",
        uu_pdp_ref="UU 27/2022 Art. 35 & Art. 39",
        severity=Severity.CRITICAL,
        sprint_week=1,
        owner_role="Security / Infra",
        estimated_hours=6,
        applicability="always",
        description=(
            "Verify TLS 1.2+/1.3 for all endpoints, AES-256 at-rest encryption on databases "
            "and backups, encrypted S3 buckets, and automated secret scanning."
        ),
        evidence_required=(
            "Cloud encryption verification report (RDS/CloudSQL, object storage, backups)",
            "CI secret scanning and key rotation schedule",
        ),
        remediation_steps=(
            "Verify production DB snapshots and object storage buckets reject public access",
            "Rotate long-lived API keys and enforce short-lived tokens",
        ),
    ),
    ControlItem(
        id="PP33-17",
        domain="Retention & Deletion",
        title="Implement Retention Schedule & Automated Purge",
        title_id="Jadwal Retensi & Penghapusan / Pemusnahan Data Otomatis",
        uu_pdp_ref="UU 27/2022 Art. 42-44",
        severity=Severity.HIGH,
        sprint_week=3,
        owner_role="Engineering / Legal",
        estimated_hours=8,
        applicability="always",
        description=(
            "Define explicit retention windows per data category and automate deletion or "
            "irreversible anonymization once purpose or statutory hold expires."
        ),
        evidence_required=(
            "Approved Data Retention Policy table mapped to database tables",
            "Scheduled cron/job logs demonstrating expired PII purge or anonymization",
        ),
        remediation_steps=(
            "Set TTLs for OTP logs, inactive trial accounts, support attachments, and backups",
            "Separate statutory tax/accounting retention from operational product PII",
            "Run dry-run purge job in staging before enabling production schedule",
        ),
    ),
    ControlItem(
        id="PP33-18",
        domain="Governance & DPO",
        title="Complete Staff Training & Executive Sign-Off",
        title_id="Pelatihan Tim & Pengesahan Kesiapan Kepatuhan Direksi",
        uu_pdp_ref="UU 27/2022 Art. 39; PP 33/2026 Organizational Readiness",
        severity=Severity.MEDIUM,
        sprint_week=4,
        owner_role="People / Founder",
        estimated_hours=4,
        applicability="always",
        description=(
            "Train engineering, support, and growth teams on handling personal data and "
            "obtain leadership sign-off on the final pre-enforcement compliance dossier."
        ),
        evidence_required=(
            "Staff completion log for 30-minute PDP awareness briefing",
            "Signed executive readiness checklist ahead of 16 Jan 2027",
        ),
        remediation_steps=(
            "Run concise PDP & breach-escalation briefing for all employees",
            "Review remaining open risks with founders/board and lock remediation dates",
        ),
    ),
)

_CONTROLS_BY_ID: dict[str, ControlItem] = {c.id: c for c in DEFAULT_CONTROLS}


def get_control_by_id(control_id: str) -> ControlItem:
    """Look up a control by ID, raising KeyError if unknown."""
    key = control_id.strip().upper()
    if key not in _CONTROLS_BY_ID:
        raise KeyError(f"Unknown PP 33/2026 control ID: {control_id}")
    return _CONTROLS_BY_ID[key]
