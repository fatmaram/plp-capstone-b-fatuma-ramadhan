# PesaPap repeat use | Track B

**Author** Ramadhan Fatuma Soud · PLP Data Analytics specialization · [fatmaram](https://github.com/fatmaram)

## Business problem

The Head of Growth needs to decide where to pilot acquisition spend to increase repeat digital-payments activity. This capstone uses a synthetic extension of the Week 5 PesaPap generator. It supports a pilot design and demonstrates how to test the underlying assumptions.

### Analytical questions

1. Which channel has the highest month-one activity rate?
2. How did monthly active users and transaction value change?
3. Which products and counties contribute most transaction value?
4. How do activation and retention vary across the same channels and signup cohorts?
5. Is acquisition channel associated with month-one activity in the simulation?

Success for the analysis means reconciling channel KPIs between SQL and pandas, comparing cohorts only when follow-up exists, and documenting the pilot decision. A real pilot would target an improvement of three percentage points in month-one activity, with cost per additional active user and fraud rates as guardrails.

## Key findings

The clean dataset contains 4,200 signups and 33,043 transactions. Month-one activity was 51.4% overall. Referral led at 63.5% and Social was at 43.2%, a gap of 20.3 percentage points. The channel association reflects the simulator’s assumptions and motivates a pilot. See the [executive summary](reports/executive_summary.md) for generated results, statistical interpretation, the proposed pilot and limitations.

## Tools and repository structure

Python, pandas, NumPy, SQLite, SciPy, Matplotlib, Jupyter and openpyxl.

| Path | Purpose |
| --- | --- |
| data/ | Source, privacy statement and deterministic generator |
| src/ | Reusable cleaning, KPI and report functions |
| notebooks/ | Cleaning, exploratory analysis, SQL and statistical analysis |
| sql/queries.sql | Six commented analytical queries |
| reports/ | Visual report, executive summary, slides and filterable Excel scorecard |

## Reproduce

Clone this repository, install packages with `python -m pip install -r requirements.txt`, then use Jupyter in VS Code or another Jupyter notebook editor to restart the kernel and run all cells in each notebook in order. All paths work from the repository root or the notebooks folder.

1. [01_cleaning.ipynb](notebooks/01_cleaning.ipynb) generates data, audits six quality dimensions and recreates SQLite.
2. [02_eda.ipynb](notebooks/02_eda.ipynb) shows distributions, trends, segmentation and cohort retention.
3. [03_analysis.ipynb](notebooks/03_analysis.ipynb) reconciles SQL and pandas, tests channel association and rebuilds the reports.

## Reports and presentation

[Live Data Studio dashboard](https://datastudio.google.com/reporting/183920f2-4634-4dbf-aa33-cc4f851421b3/page/Oh4EG) has three KPI scorecards, a chronological trend, channel and county breakdowns, and a channel filter. Run `python src/dashboard_data.py` after notebook 01 to recreate its aggregate CSV for import.

[Visual report](reports/visual_report.pdf) · [Filterable Excel summary](reports/stakeholder_summary.xlsx) · [Demo Day slides](reports/slides.pdf)

The ten-minute Demo Day walkthrough uses slides 1–5 for the seven-minute business story and slide 6 for three minutes of live code. Slide 7 supports questions.

Data source, licensing status and access date are documented in the [data README](data/README.md).
