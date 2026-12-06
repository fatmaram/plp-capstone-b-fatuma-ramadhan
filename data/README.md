# Dataset and privacy

**Source.** Extended synthetic PesaPap simulation, adapted from the schema and seed-77 example in [PLP Week 5](https://academy.powerlearnprojectafrica.org/module/6a19f6b39f479a63ded07f73?study=true&week=6adbabb1cca13c8d34b88716&assignment=6afc984b76527c989eab3e8a). Track eligibility is described in the [Week 6 overview](https://academy.powerlearnprojectafrica.org/module/6a19f6b39f479a63ded07f73?study=true&week=6adbac86cca13c8d34b88717&lesson=6adf868dc71546fe11fe7dd5). Accessed 6 December 2026. This project adds a full observation window, channel-linked engagement assumptions and known data-quality defects. PLP did not display an explicit source licence. The original PLP materials are referenced. This repository's new generator is included for reproducibility and generates all records locally.

| Table | Grain | Fields |
| --- | --- | --- |
| users | One synthetic signup | user_id (raw key), signup_date, county, channel |
| transactions | One synthetic payment | txn_id (key), user_id (raw foreign key), txn_date, product, amount (KES) |

Run `python data/generate_data.py` to export both raw CSVs. The first notebook also generates them in memory.

## Ethics and Privacy Statement

Every account and payment is simulated. Account keys, signup dates, county and transaction dates and amounts would be potentially personal or sensitive when linked to real users. There are no names, phone numbers, addresses, identity numbers or bank details. The cleaning pipeline replaces sequential synthetic account IDs with deterministic namespaced tokens for joins, and removes the raw identifiers from the clean tables. Those tokens are not suitable as an anonymisation method for real data. Git ignores all raw CSVs and the SQLite database. Published tables and charts contain aggregates only, with no user-level drill-down. Results demonstrate an analytical method and do not describe real customers.
