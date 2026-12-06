"""Export synthetic dashboard figures at month × acquisition channel × county grain."""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

QUERY = """
WITH transaction_totals AS (
    SELECT substr(t.txn_date, 1, 7) || '-01' AS month, u.channel, u.county,
           COUNT(DISTINCT t.user_key) AS active_users, COUNT(*) AS transactions,
           SUM(t.amount) AS value_kes
    FROM transactions t JOIN users u USING (user_key)
    GROUP BY month, u.channel, u.county
), next_month_activity AS (
    SELECT DISTINCT t.user_key
    FROM transactions t JOIN users u USING (user_key)
    WHERE date(t.txn_date, 'start of month') = date(u.signup_date, 'start of month', '+1 month')
), signup_totals AS (
    SELECT date(u.signup_date, 'start of month') AS month, u.channel, u.county,
           COUNT(*) AS signups, COUNT(a.user_key) AS month_one_active
    FROM users u LEFT JOIN next_month_activity a USING (user_key)
    GROUP BY month, u.channel, u.county
), groups AS (
    SELECT month, channel, county FROM transaction_totals
    UNION SELECT month, channel, county FROM signup_totals
)
SELECT g.month, g.channel, g.county, COALESCE(t.active_users, 0) AS active_users,
       COALESCE(t.transactions, 0) AS transactions, COALESCE(t.value_kes, 0) AS value_kes,
       COALESCE(s.signups, 0) AS signups, COALESCE(s.month_one_active, 0) AS month_one_active
FROM groups g LEFT JOIN transaction_totals t USING (month, channel, county)
LEFT JOIN signup_totals s USING (month, channel, county)
ORDER BY month, channel, county
"""

if __name__ == "__main__":
    with sqlite3.connect(ROOT / "data/pesapap.db") as conn:
        report = pd.read_sql(QUERY, conn)
        assert report.signups.sum() == conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        assert report.transactions.sum() == conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    report.to_csv(ROOT / "reports/dashboard_source.csv", index=False)
