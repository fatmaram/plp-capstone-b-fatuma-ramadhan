"""Validate and clean generated accounts and transactions."""
import hashlib
import sqlite3

import pandas as pd

OBSERVATION_END = pd.Timestamp("2026-08-31")


def clean_data(users, transactions):
    users, transactions = users.copy(), transactions.copy()
    log = []

    def drop(frame, mask, table, reason):
        log.append((table, reason, int(mask.sum())))
        return frame.loc[~mask].copy()

    for table, df, date, label in [
        ("users", users, "signup_date", "channel"),
        ("transactions", transactions, "txn_date", "product"),
    ]:
        normalized = df[label].str.strip().str.title()
        log.append((table, "Labels standardized", int(normalized.ne(df[label]).sum())))
        df[label] = normalized
        df[date] = pd.to_datetime(df[date], errors="coerce").dt.normalize()
    users = drop(users, users.duplicated(), "users", "Exact duplicate rows removed")
    transactions = drop(transactions, transactions.duplicated(), "transactions", "Exact duplicate rows removed")
    users = drop(users, users.isna().any(axis=1), "users", "Missing required value removed")
    users = drop(users, ~users.channel.isin(["Agent", "Referral", "Search", "Social"]) |
                 ~users.signup_date.between("2026-01-01", OBSERVATION_END),
                 "users", "Invalid signup date or channel removed")
    transactions = drop(transactions, transactions.isna().any(axis=1), "transactions", "Missing required value removed")
    transactions = drop(transactions, ~transactions.user_id.isin(users.user_id), "transactions", "Orphan transactions removed")
    transactions = drop(transactions, ~transactions.amount.gt(0) |
                        ~transactions["product"].isin(["Airtime", "Bill Pay", "Merchant Pay", "Send Money"]),
                        "transactions", "Nonpositive amount or invalid product removed")
    dates = transactions.user_id.map(users.set_index("user_id").signup_date)
    transactions = drop(transactions, transactions.txn_date.lt(dates) |
                        transactions.txn_date.gt(OBSERVATION_END),
                        "transactions", "Outside user observation window removed")
    if not users.user_id.is_unique or not transactions.txn_id.is_unique:
        raise ValueError("Conflicting primary keys require source review.")
    # Namespaced deterministic tokens apply only to synthetic source IDs.
    tokens = {key: hashlib.sha256(f"plp-capstone-b:{key}".encode()).hexdigest()[:20] for key in users.user_id}
    for frame in (users, transactions):
        frame["user_key"] = frame.pop("user_id").map(tokens)
    log.append(("both", "Synthetic account keys pseudonymised", len(tokens)))
    return users, transactions, pd.DataFrame(log, columns=["Table", "Action", "Rows affected"])


def load_sqlite(path, users, transactions):
    with sqlite3.connect(path) as conn:
        for name, data, dates in [("users", users, ["signup_date"]), ("transactions", transactions, ["txn_date"])]:
            data = data.copy()
            for column in dates:
                data[column] = data[column].dt.strftime("%Y-%m-%d")
            data.to_sql(name, conn, if_exists="replace", index=False)
        conn.execute("CREATE UNIQUE INDEX users_key ON users(user_key)")
        conn.execute("CREATE UNIQUE INDEX transactions_id ON transactions(txn_id)")
        conn.execute("CREATE INDEX transactions_user_date ON transactions(user_key, txn_date)")

