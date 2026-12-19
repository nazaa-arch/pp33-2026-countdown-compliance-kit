# PP 33/2026 30-Day Countdown Compliance Kit

[![CI](https://github.com/nazaa-arch/pp33-2026-countdown-compliance-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/pp33-2026-countdown-compliance-kit/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

An interactive compliance gap checklist, readiness scorer, and 30-day remediation sprint planner designed to help Indonesian startups prepare for **PP 33/2026** and **UU PDP (Law No. 27/2022)** enforcement on **16 January 2027 (WIB / UTC+7)**.

Includes both:
- **Zero-dependency Python CLI & library (`pp33_compliance`)** for CI/CD gating, automated gap reports (table, JSON, Markdown), DPO threshold evaluation, and weekly sprint tracking.
- **Interactive Next.js + TypeScript web dashboard (`src/`)** for founders, legal, security, and engineering teams to track countdown milestones and remediate controls visually.

---

## Features

- **18 Bilingual PP 33/2026 & UU PDP Controls (`PP33-01` – `PP33-18`)** across 7 compliance domains:
  - Governance & DPO
  - Legal Basis & Consent
  - Security & DPIA
  - Breach & Notification (3×24-hour / 72h SLA)
  - Data Subject Rights (DSAR, Portability, Profiling Opt-Out)
  - Cross-Border Transfer (Art. 56)
  - Vendor & Processor (DPAs & SDK/AI API audits)
  - Retention & Deletion
- **Profile-Aware Applicability Filtering**: Automatically scopes controls based on whether your startup processes sensitive/specific personal data, performs cross-border transfers, uses automated profiling, or exceeds 100,000 MAU.
- **UU PDP Art. 53 Mandatory DPO Evaluator**: Flags statutory DPO triggers with confidence level and actionable recommendations.
- **Severity-Weighted Readiness Scoring**: Calculates overall and per-domain readiness scores (`critical` = 3×, `high` = 2×, `medium` = 1×) alongside estimated remaining hours and recommended daily pace.
- **4-Week (30-Day) Countdown Sprint Plan**: Maps open controls into `T-30..T-23`, `T-22..T-15`, `T-14..T-8`, and `T-7..Launch` milestones.
- **CI Strict Mode**: `pp33-compliance assess --strict` exits with code `2` whenever critical compliance gaps remain open.

---

## Repository Structure

```text
pp33-2026-countdown-compliance-kit/
├── pp33_compliance/       # Python stdlib-only engine, catalog, models & CLI
│   ├── __init__.py
│   ├── __main__.py
│   ├── catalog.py         # 18 PP 33/2026 & UU PDP controls
│   ├── cli.py             # CLI commands: countdown, init, assess, sprint, update, catalog
│   ├── engine.py          # Countdown, DPO check, gap scoring, sprint planner, JSON/MD export
│   └── models.py          # Dataclasses & enums
├── src/                   # Next.js 15 / React 19 interactive compliance dashboard
│   ├── app/
│   ├── components/
│   └── lib/
├── tests/                 # Python unittest suite
├── pyproject.toml
├── package.json
└── LICENSE
```

---

## Installation

### Python CLI & Library (Python 3.10+)

No external Python dependencies are required.

```bash
# Editable install (exposes the `pp33-compliance` command)
pip install -e .

# Or run directly as a module without installing
python -m pp33_compliance --help
```

### Next.js Web Dashboard (Node.js 20+)

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

For production builds and type checking:

```bash
npm run typecheck
npm run build
npm run start
```

---

## CLI Usage

### 1. Check the Enforcement Countdown

```bash
pp33-compliance countdown
pp33-compliance countdown --date 2026-12-17 --format json
```

### 2. Initialize a Starter Assessment

```bash
pp33-compliance init \
  --company "Nusantara Fintech" \
  --stage series_a \
  --sector "Fintech" \
  --mau 150000 \
  --sensitive-data \
  --profiling \
  -o pp33-assessment.json
```

### 3. Update Control Progress

```bash
pp33-compliance update \
  -f pp33-assessment.json \
  --control-id PP33-02 \
  --status compliant \
  --owner "Legal & Data Lead" \
  --evidence "https://docs.internal/ropa-v2" \
  --notes "Completed RoPA inventory across all production DBs"
```

Supported statuses: `not_started`, `in_progress`, `blocked`, `compliant`, `not_applicable`.

### 4. Run a Gap Assessment & Export Reports

```bash
# Terminal summary table (gaps only)
pp33-compliance assess -f pp33-assessment.json --gaps-only

# Export Markdown compliance dossier
pp33-compliance assess -f pp33-assessment.json --format markdown > compliance-report.md

# Export structured JSON
pp33-compliance assess -f pp33-assessment.json --format json > compliance-report.json

# CI/CD gate (exits with code 2 if any critical gaps remain)
pp33-compliance assess -f pp33-assessment.json --strict
```

### 5. View the 30-Day Remediation Sprint & Control Catalog

```bash
pp33-compliance sprint -f pp33-assessment.json --date 2026-12-17
pp33-compliance catalog
pp33-compliance catalog --domain "Security"
```

---

## Running Tests

Run the Python `unittest` suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

---

## Disclaimer

This toolkit is provided for operational readiness and engineering/compliance planning purposes and does not constitute formal legal advice. Consult qualified Indonesian legal counsel for binding regulatory interpretation of UU No. 27/2022 and PP 33/2026.

## License

MIT License — see [LICENSE](LICENSE) for details.
