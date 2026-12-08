# Siah Makan Drilling Performance Analysis

A reproducible engineering analysis of 1,237 daily drilling reports for wells
SI-006, SI-007, SI-008 and SI-009. The four source Excel workbooks remain
read-only. Generated outputs include bilingual per-well reports, a cross-well
comparison, management presentation, Excel dashboard, engineering datasets,
charts and QA evidence.

## Main deliverables

| Need | File or folder |
|---|---|
| Field comparison, English/Persian | `Siahmakan_Analysis/02_Asset_Comparison/` |
| Per-well reports and figures | `Siahmakan_Analysis/01_Well_Reports/` |
| Management presentation | `Siahmakan_Analysis/03_Presentation/` |
| Excel KPI dashboard | `Siahmakan_Analysis/02_Asset_Comparison/Siah_Makan_Well_Dashboard.xlsx` |
| Normalized and calculated data | `Siahmakan_Analysis/04_Engineering_Datasets/` |
| QA evidence | `Siahmakan_Analysis/06_QA_Reports/` |
| Full methodology | `Siahmakan_Analysis/README.md` |

## Headline results

| KPI | SI-006 | SI-007 | SI-008 | SI-009 |
|---|---:|---:|---:|---:|
| Final recorded depth, m MD | 5,144 | 4,410 | 4,900 | 3,084 |
| Actual duration, days | 421 | 498 | 209 | 109 |
| NPT, hours | 4,342 | 5,721.5 | 703 | 1,443 |
| NPT share | 43.1% | 48.0% | 14.1% | 55.5% |
| Whole-well progress, m/day | 12.22 | 8.86 | 23.44 | 28.29 |

NPT is calculated from DDR rows classified `N` or `U`, divided by all recorded
operation hours. Depth is measured depth unless a report explicitly says
otherwise. No cost saving is invented because the source reports contain no
reliable cost field.

## Run the complete pipeline

Requires Python 3.11. From the repository root:

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# Linux or macOS
source .venv/bin/activate
```

Install dependencies and execute:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python run_analysis.py
```

The runner performs extraction, deterministic KPI calculations, all document
and chart builds, dashboard generation and four QA suites in dependency order.
The source `.xlsx` workbooks are never modified.

Other modes:

```bash
python run_analysis.py --build-only
python run_analysis.py --qa-only
```

`--qa-only` validates the committed deliverables without re-reading the four
large workbooks. Numeric QA returns a non-zero status if any row in
`qa_checks.csv` has status `FAIL`. Source-data warnings remain visible but do
not fail the run.

## Current QA status

The committed analysis contains 76 numeric checks: 62 PASS, 11 WARN, 3 N/A and
0 FAIL. The warnings document source-data issues such as duplicated rig days,
limited depth discontinuities and bit runs with footage but no recorded rotary
hours. They are retained rather than hidden or estimated away.
