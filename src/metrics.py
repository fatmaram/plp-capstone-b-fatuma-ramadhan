"""Calculate repeat-use metrics and write all aggregate presentation outputs."""
import textwrap

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

CUTOFF = pd.Period("2026-08", freq="M")
INK = "#123239"
GREEN = "#087a69"


def account_metrics(users, tx):
    activity = tx[["user_key", "txn_date"]].merge(users[["user_key", "signup_date"]], on="user_key")
    activity["age"] = activity.txn_date.dt.to_period("M").astype("int64") - activity.signup_date.dt.to_period("M").astype("int64")
    first = activity.groupby("user_key").txn_date.min()
    out = users.copy()
    out["month_1_active"] = out.user_key.isin(activity.loc[activity.age.eq(1), "user_key"])
    out["mature_30d"] = out.signup_date.add(pd.Timedelta(days=29)).le(CUTOFF.end_time)
    day = (out.user_key.map(first) - out.signup_date).dt.days
    out["activated_30d"] = day.between(0, 29)
    return out


def cohort_table(users, tx):
    accounts = users.assign(cohort=users.signup_date.dt.to_period("M"))
    activity = tx[["user_key", "txn_date"]].merge(accounts[["user_key", "cohort"]], on="user_key")
    activity["age"] = activity.txn_date.dt.to_period("M").astype("int64") - activity.cohort.astype("int64")
    counts = activity.groupby(["cohort", "age"]).user_key.nunique().unstack(fill_value=0)
    size = accounts.groupby("cohort").user_key.size()
    counts = counts.reindex(index=size.index, columns=range(len(size)+1), fill_value=0)
    percent = 100 * counts.div(size, axis=0)
    for cohort in percent.index:
        percent.loc[cohort, [n for n in percent.columns if cohort + n > CUTOFF]] = float("nan")
    return percent


def channel_summary(accounts):
    mature = accounts[accounts.mature_30d].groupby("channel").activated_30d.mean()
    channels = accounts.groupby("channel").agg(
        signups=("user_key", "size"),
        month_1_active=("month_1_active", "sum"),
        month_1_retention=("month_1_active", "mean"),
    ).join(mature.rename("activation_30d"))
    return channels.sort_values("month_1_retention", ascending=False).reset_index()


def kpis(accounts, tx):
    return pd.DataFrame([
        ("Signups", len(accounts), "Distinct registered user keys during January–July."),
        ("30-day activation", f"{accounts.loc[accounts.mature_30d, 'activated_30d'].mean():.1%}", "Share of eligible signups with first transaction on days 0–29 from signup."),
        ("Month-one retention", f"{accounts.month_1_active.mean():.1%}", "Share of signups with at least one transaction in the calendar month after signup."),
        ("August active users", tx.loc[tx.txn_date.dt.to_period("M").eq(CUTOFF), "user_key"].nunique(), "Distinct users with at least one qualifying transaction in August."),
        ("Transactions", len(tx), "Count of qualifying transactions during January–August."),
        ("Value moved (KES)", int(tx.amount.sum()), "Total KES amount of qualifying transactions during January–August."),
    ], columns=["KPI", "Value", "Definition"])


def page(title, body=(), subtitle="PESAPAP  /  GROWTH ANALYTICS"):
    fig = plt.figure(figsize=(13.33, 7.5), facecolor="#f7faf8")
    fig.text(.07, .93, subtitle, size=11, weight="bold", color=GREEN, va="top")
    fig.text(.07, .85, title, size=28, weight="bold", color=INK, va="top")
    for i, line in enumerate(body):
        fig.text(.07, .68-i*.15, textwrap.fill(line, 86), size=16, color=INK, va="top", linespacing=1.26)
    fig.text(.07, .045, "RAMADHAN FATUMA SOUD  /  PLP DATA ANALYTICS  /  SYNTHETIC DATA", size=9, color=GREEN)
    return fig


def build_reports(root, users, tx, accounts, monthly, chi2, p, dof, v):
    reports = root / "reports"
    channels = channel_summary(accounts)
    score = kpis(accounts, tx)
    best, last = channels.iloc[0], channels.iloc[-1]
    gap = (best.month_1_retention - last.month_1_retention) * 100
    baseline = accounts.month_1_active.mean()
    august_active = int(monthly.iloc[-1].active_users)
    county = (tx.merge(users[["user_key", "county"]], on="user_key")
              .groupby("county").amount.sum().sort_values())
    workbook = Workbook()
    ws = workbook.active
    ws.title = "Channel summary"
    ws.append(["Acquisition channel", "Signups", "Month-one active users", "Month-one retention", "30-day activation"])
    for row in channels.itertuples(index=False, name=None):
        ws.append(list(row))
    for row in ws.iter_rows(min_row=2, min_col=4, max_col=5):
        for cell in row:
            cell.number_format = "0.0%"
    table = Table(displayName="ChannelMetrics", ref=ws.dimensions)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium4", showRowStripes=True)
    ws.add_table(table)
    ws.freeze_panes = "B2"
    for column, width in zip("ABCDE", [23, 13, 28, 24, 22]):
        ws.column_dimensions[column].width = width
    definitions = workbook.create_sheet("Metric definitions")
    definitions.append(list(score.columns))
    for row in score.itertuples(index=False, name=None):
        definitions.append(list(row))
    definitions.freeze_panes = "A2"
    for column, width in zip("ABC", [26, 20, 100]):
        definitions.column_dimensions[column].width = width
    for sheet in workbook.worksheets:
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="123239")
            cell.font = Font(color="FFFFFF", bold=True)
    workbook.save(reports / "stakeholder_summary.xlsx")

    top = f"{best.channel} {best.month_1_retention:.1%}   /   {last.channel} {last.month_1_retention:.1%}"
    dashboard = page("Repeat use varies by acquisition channel")
    for i, row in enumerate(score.itertuples(index=False)):
        dashboard.text(.07 + i*.146, .69, row.KPI, size=9.5, color=INK)
        value = f"{row.Value:,}" if isinstance(row.Value, int) else str(row.Value)
        dashboard.text(.07 + i*.146, .635, value, size=15, weight="bold", color=GREEN)
    ax = dashboard.add_axes([.08, .33, .36, .20])
    ax.plot(monthly.month.str[-2:], monthly.active_users, color=GREEN, marker="o")
    ax.set(title="Monthly transacting users", xlabel="2026 month", ylabel="Users")
    ax.spines[["top", "right"]].set_visible(False)
    ax = dashboard.add_axes([.58, .33, .33, .20])
    ordered = channels.iloc[::-1]
    ax.barh(ordered.channel, 100*ordered.month_1_retention, color=GREEN)
    ax.set(title="Month-one retention by channel", xlabel="% of signups", xlim=(0, 100))
    ax.spines[["top", "right"]].set_visible(False)
    ax = dashboard.add_axes([.18, .12, .65, .12])
    ax.bar(county.index, county / 1e6, color=GREEN)
    ax.set(title="Transaction value by county", ylabel="KES millions")
    ax.spines[["top", "right"]].set_visible(False)
    dashboard.savefig(reports / "visual_report.pdf", facecolor=dashboard.get_facecolor())
    plt.close(dashboard)

    executive = f"""# PesaPap repeat use | Executive summary

## Big Idea

The Head of Growth should pilot a referral-led acquisition change and measure repeat use in a randomized rollout. The capstone tests that decision on synthetic data, with signups from January to July 2026 and transactions observed through August.

## Key findings

- {len(accounts):,} accounts registered and {len(tx):,} transactions passed the cleaning rules. The overall month-one activity rate was {baseline:.1%}. August recorded {august_active:,} active users.
- {best.channel} led at {best.month_1_retention:.1%} ({best.month_1_active:,}/{best.signups:,}). {last.channel} was at {last.month_1_retention:.1%} ({last.month_1_active:,}/{last.signups:,}), a {gap:.1f} percentage-point gap.
- The overall channel association was statistically detectable in this simulation (chi-square({dof}) = {chi2:.2f}, p = {p:.3g}, Cramér's V = {v:.3f}). Channel choice is linked to engagement in the generator by design.

## Recommendations

Run a 50/50 referral offer pilot against the existing signup experience, with assignment fixed per eligible prospect. Use the share of all randomized prospects who sign up within 14 days and transact in the calendar month after signup as the primary outcome. Track signup conversion separately and report conditional retention among signups as a secondary measure. Determine sample size and decision thresholds before launch. Monitor cost per month-one active user, fraud flags and complaints. Expand only if incremental outcomes justify the acquisition cost and guardrails hold.

## Business impact

Each additional percentage point of month-one activity corresponds to 10 additional active users per 1,000 signups. A 3-point threshold would therefore correspond to 30 additional active users per 1,000 signups. The threshold is a planning target. Actual impact requires a randomized test and unit-cost data.

## Limitations

All observations are simulated and no causal real-world effect can be inferred. Month-one activity means any transaction in the next calendar month. Later cohorts lack follow-up at some ages, and blank cells indicate unavailable months. Transaction value measures money moved; fees, margins and true acquisition costs are unavailable.
"""
    (reports / "executive_summary.md").write_text(executive.replace("moved; fees", "moved. Fees"), encoding="utf-8")
    specs = [
        ("Which channel brings users back?", ["Decision for the Head of Growth: where to pilot acquisition spend.", "Primary outcome: at least one transaction in the calendar month after signup."]),
        ("Start with a trustworthy dataset", [f"{len(accounts):,} synthetic signups and {len(tx):,} valid transactions.", "Six audit dimensions. Remove duplicates, orphan records and invalid timings. Pseudonymise account keys before SQLite."]),
        ("Referral leads month-one activity", [top, f"{gap:.1f} percentage-point difference between the highest and lowest channels.", f"Channel association: chi-square({dof}) = {chi2:.2f}, p = {p:.3g}, Cramer's V = {v:.3f}."]),
        ("Growth adds active users", [f"August recorded {august_active:,} distinct users with a valid transaction.", f"The overall month-one rate was {baseline:.1%}. Blank cohort cells are future months.", "Transaction value is money moved through the platform."]),
        ("Pilot before shifting budget", ["Randomize the referral offer and measure repeat use and acquisition cost.", "A 3-point gain would give 30 additional month-one active users per 1,000 signups.", "Hold spend expansion until the cost and risk results justify it."]),
        ("Live code walkthrough", ["Minute 7–8: Show the quality audit and cleaning log in 01_cleaning.ipynb.", "Minute 8–9: Run the month-one JOIN query and verify SQLite against pandas.", "Minute 9–10: Explain the test, cohort denominator and synthetic-data limitation."]),
        ("Panel questions", ["Why use all signups? It keeps the denominator consistent across channels.", "Why no causal claim? Channel probabilities are synthetic, and acquisition channels were not randomized.", "What comes next? Validate the pattern in an experiment with real cost and risk data."]),
    ]
    with PdfPages(reports / "slides.pdf") as pdf:
        for title, lines in specs:
            fig = page(title, lines)
            pdf.savefig(fig, facecolor=fig.get_facecolor())
            plt.close(fig)
