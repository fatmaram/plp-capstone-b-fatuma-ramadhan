"""Generate the synthetic Track B dataset. No source records belong to real people."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent
CHANNELS = ["Agent", "Referral", "Search", "Social"]
COUNTIES = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret"]


def generate():
    rng = np.random.default_rng(77)
    periods = pd.period_range("2026-01", "2026-08", freq="M")
    users = []
    transactions = []
    for cohort in periods[:-1]:
        for _ in range(600):
            user_id = len(users) + 1
            channel = rng.choice(CHANNELS)
            county = rng.choice(COUNTIES)
            signup = cohort.start_time + pd.Timedelta(days=int(rng.integers(0, cohort.days_in_month)))
            users.append((user_id, signup, county, channel))
            activity = {"Agent": .59, "Referral": .70, "Search": .54, "Social": .47}[channel]
            engagement = rng.beta(7, 5)
            for age in range(len(periods) - periods.get_loc(cohort)):
                month = cohort + age
                if rng.random() > min(.95, (activity + engagement - .58) * .90 ** age):
                    continue
                start = max(signup, month.start_time)
                days = (month.end_time.normalize() - start).days + 1
                for _ in range(1 + rng.poisson(2.4)):
                    day = start + pd.Timedelta(days=int(rng.integers(days)))
                    product = rng.choice(["Airtime", "Bill Pay", "Merchant Pay", "Send Money"])
                    amount = max(1, round(rng.lognormal(6.8, .9)))
                    transactions.append((len(transactions) + 1, user_id, day, product, amount))
    accounts = pd.DataFrame(users, columns=["user_id", "signup_date", "county", "channel"])
    tx = pd.DataFrame(transactions, columns=["txn_id", "user_id", "txn_date", "product", "amount"])
    # Inject independent, deterministic quality issues for the audit.
    tx.loc[0:9, "amount"] = -5
    tx.loc[10:19, "user_id"] = 999999
    tx.loc[20:29, "txn_date"] = pd.Timestamp("2025-12-31")
    tx.loc[30:39, "product"] = " airtime "
    tx.loc[40:49, "amount"] = np.nan
    accounts.loc[0:9, "channel"] = " referral "
    return pd.concat([accounts, accounts.iloc[:5]], ignore_index=True), pd.concat([tx, tx.iloc[:20]], ignore_index=True)


if __name__ == "__main__":
    users, transactions = generate()
    users.to_csv(DATA / "users.csv", index=False)
    transactions.to_csv(DATA / "transactions.csv", index=False)
