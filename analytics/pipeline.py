"""Load synthetic CSV, JSON, or Parquet data into PostgreSQL atomically with profiling, lineage, and checkpoints."""
import argparse
import csv
import hashlib
import json
import os
import time
from datetime import date
from pathlib import Path
import psycopg

SCHEMA_VERSION = "2.0.0"
VALID_CHANNELS = {"WEB", "BRANCH", "MOBILE"}
VALID_REGIONS = {"ON", "BC", "QC", "AB"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_file(folder: Path, stem: str, fmt: str = "auto") -> tuple[Path, str]:
    order = [fmt.lower()] if fmt != "auto" else ["csv", "parquet", "json"]
    for ext in order:
        candidate = folder / f"{stem}.{ext}"
        if candidate.exists():
            return candidate, ext.upper()
    raise FileNotFoundError(f"Missing {stem} file in {folder} for format={fmt}")


def read_records(folder: Path, stem: str, fmt: str = "auto"):
    path, detected = _resolve_file(folder, stem, fmt)
    if detected == "CSV":
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                yield row
    elif detected == "JSON":
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            return
        if text.startswith("["):
            for row in json.loads(text):
                yield row
        else:
            for line in text.splitlines():
                if line.strip():
                    yield json.loads(line)
    elif detected == "PARQUET":
        import pyarrow.parquet as pq

        table = pq.read_table(path)
        for row in table.to_pylist():
            yield row
    else:
        raise ValueError(f"Unsupported format: {detected}")


def validate(row, accounts):
    tid = int(row["transaction_id"])
    aid = int(row["account_id"])
    raw_date = row["date"]
    day = raw_date if isinstance(raw_date, date) else date.fromisoformat(str(raw_date)[:10])
    cents = int(row["amount_cents"])
    currency = str(row["currency"])
    channel = str(row["channel"])
    raw_fraud = row["synthetic_fraud"]
    if isinstance(raw_fraud, bool):
        fraud_str = "1" if raw_fraud else "0"
    elif isinstance(raw_fraud, int):
        fraud_str = str(raw_fraud) if raw_fraud in (0, 1) else ""
    else:
        fraud_str = str(raw_fraud).strip()
        if fraud_str.lower() in {"true", "false"}:
            fraud_str = "1" if fraud_str.lower() == "true" else "0"
    if (
        tid <= 0
        or aid not in accounts
        or cents <= 0
        or currency != "CAD"
        or channel not in VALID_CHANNELS
        or fraud_str not in {"0", "1"}
    ):
        raise ValueError("Business rule violation")
    return tid, aid, day, cents, currency, channel, fraud_str == "1"


def load(folder, dsn, fmt: str = "auto", incremental: bool = False):
    started = time.perf_counter()
    folder = Path(folder)
    tx_path, tx_fmt = _resolve_file(folder, "transactions", fmt)
    file_hash = _sha256(tx_path)

    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute((Path(__file__).parent / "warehouse/schema.sql").read_text())

        last_max_tid = 0
        if incremental:
            cur.execute(
                "SELECT last_file_hash, last_max_transaction_id FROM analytics.source_checkpoints WHERE source_name = %s",
                ("transactions",),
            )
            cp = cur.fetchone()
            if cp:
                if cp[0] == file_hash:
                    return {
                        "run_id": None,
                        "accepted": 0,
                        "rejected": 0,
                        "duplicates_skipped": 0,
                        "status": "SKIPPED_UNCHANGED",
                        "source_format": tx_fmt,
                    }
                last_max_tid = int(cp[1] or 0)

        customers = [
            (int(r["customer_id"]), str(r["region"]))
            for r in read_records(folder, "customers", fmt)
            if str(r.get("region")) in VALID_REGIONS
        ]
        accounts = [
            (int(r["account_id"]), int(r["customer_id"]))
            for r in read_records(folder, "accounts", fmt)
        ]
        cur.executemany(
            "INSERT INTO analytics.dim_customer(customer_id, region) VALUES (%s, %s) "
            "ON CONFLICT(customer_id) DO UPDATE SET region = excluded.region",
            customers,
        )
        cur.executemany(
            "INSERT INTO analytics.dim_account(account_id, customer_id) VALUES (%s, %s) "
            "ON CONFLICT(account_id) DO UPDATE SET customer_id = excluded.customer_id",
            accounts,
        )
        known = {a[0] for a in accounts}

        cur.execute(
            "CREATE TEMP TABLE incoming ("
            "transaction_id bigint, account_id bigint, day date, amount_cents bigint, "
            "currency text, channel text, synthetic_fraud boolean, source_format text"
            ") ON COMMIT DROP"
        )
        seen = set()
        rejected = []
        duplicates_skipped = 0
        total_read = 0
        accepted_cents = 0
        min_cents = None
        max_cents = None
        min_day = None
        max_day = None
        max_tid = last_max_tid

        with cur.copy("COPY incoming FROM STDIN") as copy:
            for number, row in enumerate(read_records(folder, "transactions", fmt), 2):
                total_read += 1
                try:
                    record = validate(row, known)
                    tid, aid, day, cents, currency, channel, is_fraud = record
                    if incremental and tid <= last_max_tid:
                        duplicates_skipped += 1
                        continue
                    if tid in seen:
                        duplicates_skipped += 1
                        raise ValueError("Duplicate transaction ID")
                    seen.add(tid)
                    accepted_cents += cents
                    min_cents = cents if min_cents is None else min(min_cents, cents)
                    max_cents = cents if max_cents is None else max(max_cents, cents)
                    min_day = day if min_day is None else min(min_day, day)
                    max_day = day if max_day is None else max(max_day, day)
                    max_tid = max(max_tid, tid)
                    copy.write_row((*record, tx_fmt))
                except (ValueError, KeyError, TypeError) as exc:
                    rejected.append((number, str(exc)[:200], json.dumps(row, default=str)[:500]))

        cur.execute(
            """
            INSERT INTO analytics.dim_date(day, year, quarter, month, month_name, day_of_week, is_weekend)
            SELECT DISTINCT
                day,
                extract(year FROM day)::integer,
                extract(quarter FROM day)::integer,
                extract(month FROM day)::integer,
                to_char(day, 'Mon'),
                extract(isodow FROM day)::integer,
                extract(isodow FROM day) IN (6, 7)
            FROM incoming
            ON CONFLICT(day) DO UPDATE SET
                year = excluded.year,
                quarter = excluded.quarter,
                month = excluded.month,
                month_name = excluded.month_name,
                day_of_week = excluded.day_of_week,
                is_weekend = excluded.is_weekend
            """
        )

        duration_ms = int((time.perf_counter() - started) * 1000)
        cur.execute(
            """
            INSERT INTO analytics.pipeline_runs(
                accepted, rejected, source_format, source_file, schema_version,
                duration_ms, status, incremental, duplicates_skipped
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING run_id
            """,
            (len(seen), len(rejected), tx_fmt, str(tx_path), SCHEMA_VERSION, duration_ms, "SUCCESS", incremental, duplicates_skipped),
        )
        run_id = cur.fetchone()[0]

        cur.execute(
            """
            INSERT INTO analytics.fact_transactions(
                transaction_id, account_id, day, amount_cents, currency, channel, synthetic_fraud, source_format, batch_id
            )
            SELECT transaction_id, account_id, day, amount_cents, currency, channel, synthetic_fraud, source_format, %s
            FROM incoming
            ON CONFLICT(transaction_id) DO UPDATE SET
                account_id = excluded.account_id,
                day = excluded.day,
                amount_cents = excluded.amount_cents,
                currency = excluded.currency,
                channel = excluded.channel,
                synthetic_fraud = excluded.synthetic_fraud,
                source_format = excluded.source_format,
                batch_id = excluded.batch_id,
                ingested_at = now()
            """,
            (run_id,),
        )

        if rejected:
            cur.executemany(
                "INSERT INTO analytics.quarantine(run_id, row_number, reason, raw_payload) VALUES (%s, %s, %s, %s)",
                [(run_id, n, reason, payload) for n, reason, payload in rejected],
            )

        avg_cents = round(accepted_cents / len(seen), 2) if seen else 0
        cur.execute(
            """
            INSERT INTO analytics.data_profiles(
                run_id, table_name, row_count, null_count, duplicate_count,
                min_amount_cents, max_amount_cents, avg_amount_cents, min_date, max_date
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (run_id, "fact_transactions", len(seen), 0, duplicates_skipped, min_cents, max_cents, avg_cents, min_day, max_day),
        )

        cur.execute(
            """
            INSERT INTO analytics.data_lineage(
                run_id, source_path, source_format, file_sha256, target_table,
                records_read, records_loaded, records_quarantined
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (run_id, str(tx_path), tx_fmt, file_hash, "analytics.fact_transactions", total_read, len(seen), len(rejected)),
        )

        cur.execute(
            "SELECT count(*), coalesce(sum(amount_cents), 0) FROM analytics.fact_transactions WHERE batch_id = %s",
            (run_id,),
        )
        wh_rows, wh_cents = cur.fetchone()
        recon_status = "MATCHED" if int(wh_rows) == len(seen) and int(wh_cents) == accepted_cents else "MISMATCH"
        cur.execute(
            """
            INSERT INTO analytics.reconciliation_log(
                run_id, source_total_cents, warehouse_total_cents, source_row_count, warehouse_row_count, status
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (run_id, accepted_cents, int(wh_cents), len(seen), int(wh_rows), recon_status),
        )

        cur.execute(
            """
            INSERT INTO analytics.source_checkpoints(
                source_name, source_format, last_file_hash, last_max_transaction_id, last_max_date, row_count
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT(source_name) DO UPDATE SET
                source_format = excluded.source_format,
                last_file_hash = excluded.last_file_hash,
                last_max_transaction_id = GREATEST(analytics.source_checkpoints.last_max_transaction_id, excluded.last_max_transaction_id),
                last_max_date = COALESCE(excluded.last_max_date, analytics.source_checkpoints.last_max_date),
                row_count = excluded.row_count,
                updated_at = now()
            """,
            ("transactions", tx_fmt, file_hash, max_tid, max_day, len(seen)),
        )

        return {
            "run_id": run_id,
            "accepted": len(seen),
            "rejected": len(rejected),
            "duplicates_skipped": duplicates_skipped,
            "reconciliation": recon_status,
            "source_format": tx_fmt,
            "duration_ms": duration_ms,
        }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="data/synthetic")
    p.add_argument("--format", choices=["auto", "csv", "json", "parquet"], default="auto")
    p.add_argument("--incremental", action="store_true")
    a = p.parse_args()
    print(load(a.input, os.environ["ANALYTICS_DATABASE_URL"], fmt=a.format, incremental=a.incremental))
