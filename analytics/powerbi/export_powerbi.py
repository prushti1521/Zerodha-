"""Export a sanitized Power BI import workbook from the synthetic analytics warehouse."""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "docs" / "powerbi" / "FinSight_AI_Analytics_Source.xlsx"
DEFAULT_EVALUATION = ROOT / "data" / "processed" / "evaluation.json"
DEFAULT_ASSISTANT_EVALUATION = ROOT / "data" / "processed" / "assistant_eval.json"

WAREHOUSE_QUERIES = (
    (
        "FactTransactions",
        "FactTransactions",
        """
        SELECT transaction_id, account_id, day, amount_cents, currency, channel,
               synthetic_fraud, source_format
        FROM analytics.fact_transactions
        ORDER BY transaction_id
        """,
    ),
    (
        "DimCustomer",
        "DimCustomer",
        """
        SELECT customer_id, region, segment, risk_tier
        FROM analytics.dim_customer
        ORDER BY customer_id
        """,
    ),
    (
        "DimAccount",
        "DimAccount",
        """
        SELECT account_id, customer_id, account_type, status
        FROM analytics.dim_account
        ORDER BY account_id
        """,
    ),
    (
        "DimRegion",
        "DimRegion",
        """
        SELECT region_code, region_name, country, timezone
        FROM analytics.dim_region
        ORDER BY region_code
        """,
    ),
    (
        "DimChannel",
        "DimChannel",
        """
        SELECT channel_code, channel_name, channel_group, is_digital
        FROM analytics.dim_channel
        ORDER BY channel_code
        """,
    ),
    (
        "DimDate",
        "DimDate",
        """
        SELECT day, year, quarter, month, month_name, day_of_week, is_weekend,
               date_trunc('month', day)::date AS month_start,
               year * 100 + month AS year_month_sort
        FROM analytics.dim_date
        ORDER BY day
        """,
    ),
    (
        "PipelineRuns",
        "PipelineRuns",
        """
        SELECT run_id, completed_at, accepted, rejected, duplicates_skipped,
               schema_version, duration_ms, status, incremental, source_format
        FROM analytics.pipeline_runs
        ORDER BY run_id
        """,
    ),
    (
        "Reconciliation",
        "Reconciliation",
        """
        SELECT reconciliation_id, run_id, source_total_cents, warehouse_total_cents,
               source_row_count, warehouse_row_count, status, checked_at
        FROM analytics.reconciliation_log
        ORDER BY reconciliation_id
        """,
    ),
    (
        "QuarantineReasons",
        "QuarantineReasons",
        """
        SELECT run_id, reason, count(*)::bigint AS rejected_records
        FROM analytics.quarantine
        GROUP BY run_id, reason
        ORDER BY run_id, reason
        """,
    ),
    (
        "FraudReviews",
        "FraudReviews",
        """
        SELECT transaction_id, status, reviewed_at
        FROM analytics.fraud_alert_reviews
        ORDER BY transaction_id
        """,
    ),
    (
        "DataLineage",
        "DataLineage",
        """
        SELECT lineage_id, run_id, source_format, target_table, records_read,
               records_loaded, records_quarantined, recorded_at
        FROM analytics.data_lineage
        ORDER BY lineage_id
        """,
    ),
    (
        "DataFreshness",
        "DataFreshness",
        """
        SELECT latest_transaction_day, latest_pipeline_run, hours_since_last_run,
               warehouse_transactions, total_quarantined_rows
        FROM analytics.data_freshness
        """,
    ),
    (
        "SchemaVersions",
        "SchemaVersions",
        """
        SELECT schema_version, applied_at, description
        FROM analytics.schema_versions
        ORDER BY applied_at
        """,
    ),
)

# Snapshot values from docs/BENCHMARK_1M.md; never combine them with demo facts.
BENCHMARK_ROWS = (
    ("Dataset scope", "Isolated finsight_benchmark database", "scope"),
    ("Synthetic transactions", 1_000_000, "transactions"),
    ("Customers", 25_000, "customers"),
    ("Accounts", 40_000, "accounts"),
    ("Transaction value", 284_497_064.12, "CAD"),
    ("Accepted records", 1_000_000, "records"),
    ("Rejected records", 0, "records"),
    ("Duplicates skipped", 0, "records"),
    ("Financial discrepancy", 0.00, "CAD"),
    ("End-to-end runtime", 53.7124875, "seconds"),
    ("Approximate throughput", 18_618, "records/second"),
    ("Schema version", "2.0.0", "version"),
)

METRIC_UNITS = {
    "accuracy": "ratio",
    "baseline_accuracy": "ratio",
    "baseline_pr_auc": "ratio",
    "brier_score": "ratio",
    "f1": "ratio",
    "macro_f1": "ratio",
    "mae_cad": "CAD",
    "mape_pct": "percent",
    "precision": "ratio",
    "pr_auc": "ratio",
    "recall": "ratio",
    "rmse_cad": "CAD",
    "roc_auc": "ratio",
    "silhouette_score": "score",
    "threshold": "model score",
}


def _evaluation_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add_metrics(
        domain: str,
        model: str,
        metrics: dict[str, Any],
        train_rows: int | None,
        test_rows: int | None,
        limitations: str,
    ) -> None:
        for metric, value in metrics.items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                rows.append(
                    {
                        "domain": domain,
                        "model": model,
                        "metric": metric,
                        "value": value,
                        "unit": METRIC_UNITS.get(metric, "value"),
                        "train_rows": train_rows,
                        "test_rows": test_rows,
                        "synthetic": True,
                        "limitations": limitations,
                    }
                )

    fraud = payload.get("fraud")
    if fraud:
        for model, metrics in fraud["metrics"].items():
            add_metrics(
                "Fraud detection",
                model,
                metrics,
                fraud.get("train_rows"),
                fraud.get("test_rows"),
                fraud["limitations"],
            )

    segmentation = payload.get("segmentation")
    if segmentation:
        add_metrics(
            "Customer segmentation",
            "RFM K-Means",
            {
                "silhouette_score": segmentation["silhouette_score"],
                "n_clusters": segmentation["n_clusters"],
                "customers_scored": segmentation["customers_scored"],
            },
            None,
            segmentation["customers_scored"],
            segmentation["limitations"],
        )

    churn = payload.get("churn")
    if churn and "error" not in churn:
        add_metrics(
            "Churn",
            "Majority baseline",
            {"pr_auc": churn["baseline_pr_auc"]},
            churn.get("train_rows"),
            churn.get("test_rows"),
            churn["limitations"],
        )
        add_metrics(
            "Churn",
            "Logistic regression",
            {
                "pr_auc": churn["pr_auc"],
                "roc_auc": churn["roc_auc"],
                "f1": churn["f1"],
            },
            churn.get("train_rows"),
            churn.get("test_rows"),
            churn["limitations"],
        )

    forecast = payload.get("forecast")
    if forecast:
        for model, metrics in forecast["models"].items():
            add_metrics(
                "Forecasting",
                model,
                metrics,
                forecast.get("train_days"),
                forecast.get("holdout_days"),
                forecast["limitations"],
            )

    feedback = payload.get("feedback")
    if feedback:
        add_metrics(
            "Feedback classification",
            "Majority baseline",
            {"accuracy": feedback["baseline_accuracy"]},
            feedback.get("train_rows"),
            feedback.get("test_rows"),
            feedback["limitations"],
        )
        add_metrics(
            "Feedback classification",
            "TF-IDF + logistic regression",
            {"accuracy": feedback["accuracy"], "macro_f1": feedback["macro_f1"]},
            feedback.get("train_rows"),
            feedback.get("test_rows"),
            feedback["limitations"],
        )

    credit = payload.get("credit")
    if credit:
        add_metrics(
            "Educational credit-risk simulation",
            "Majority baseline",
            {"pr_auc": credit["baseline_pr_auc"]},
            None,
            None,
            credit["limitations"],
        )
        add_metrics(
            "Educational credit-risk simulation",
            "Logistic regression",
            {
                "roc_auc": credit["roc_auc"],
                "pr_auc": credit["pr_auc"],
                "f1": credit["f1"],
                "brier_score": credit["brier_score"],
            },
            None,
            None,
            credit["limitations"],
        )

    if not rows:
        raise ValueError("No supported model evaluation metrics were found")
    return rows


def _ai_benchmark_row(path: Path) -> dict[str, Any]:
    result = json.loads(path.read_text(encoding="utf-8"))
    categories = (
        ("supported", result["supported_pass"], result["supported_total"]),
        ("blocked", result["blocked_pass"], result["blocked_total"]),
        ("ambiguous", result["ambiguous_pass"], result["ambiguous_total"]),
    )
    row: dict[str, Any] = {
        "total_questions": result["total"],
        "overall_pass_rate": result["overall_pass_rate"],
        "synthetic": True,
    }
    for name, passed, total in categories:
        row[f"{name}_pass"] = passed
        row[f"{name}_total"] = total
        row[f"{name}_rate"] = passed / total if total else 0.0
    return row


def _write_sheet(
    workbook: Workbook,
    sheet_name: str,
    table_name: str,
    rows: list[dict[str, Any]],
    headers: list[str] | None = None,
) -> None:
    sheet = workbook.create_sheet(sheet_name)
    if not rows and not headers:
        raise ValueError(f"Refusing to export a table without columns: {sheet_name}")
    headers = headers or list(rows[0])
    sheet.append(headers)
    for row in rows:
        sheet.append([_excel_safe(row.get(header)) for header in headers])

    for cell in sheet[1]:
        cell.fill = PatternFill(fill_type="solid", fgColor="14243B")
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center")

    sheet.freeze_panes = "A2"
    for column in sheet.columns:
        values = [str(cell.value or "") for cell in column]
        width = min(42, max(12, max(map(len, values), default=12) + 2))
        sheet.column_dimensions[column[0].column_letter].width = width

    table = Table(displayName=table_name, ref=sheet.dimensions)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium9", showRowStripes=True, showColumnStripes=False
    )
    sheet.add_table(table)


def _excel_safe(value: Any) -> Any:
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _read_table_rows(workbook: Workbook, sheet_name: str) -> list[dict[str, Any]]:
    values = iter(workbook[sheet_name].values)
    headers = next(values)
    return [dict(zip(headers, row, strict=True)) for row in values]


def _validate_workbook(workbook: Workbook) -> dict[str, Any]:
    facts = _read_table_rows(workbook, "FactTransactions")
    customers = _read_table_rows(workbook, "DimCustomer")
    accounts = _read_table_rows(workbook, "DimAccount")
    regions = _read_table_rows(workbook, "DimRegion")
    channels = _read_table_rows(workbook, "DimChannel")
    dates = _read_table_rows(workbook, "DimDate")
    reconciliations = _read_table_rows(workbook, "Reconciliation")

    account_customers = {row["account_id"]: row["customer_id"] for row in accounts}
    customer_regions = {row["customer_id"]: row["region"] for row in customers}
    region_codes = {row["region_code"] for row in regions}
    channel_codes = {row["channel_code"] for row in channels}
    date_values = {row["day"] for row in dates}
    if len(account_customers) != len(accounts):
        raise AssertionError("DimAccount.account_id is not unique")
    if len(customer_regions) != len(customers):
        raise AssertionError("DimCustomer.customer_id is not unique")
    if len(region_codes) != len(regions):
        raise AssertionError("DimRegion.region_code is not unique")
    if len(channel_codes) != len(channels):
        raise AssertionError("DimChannel.channel_code is not unique")
    if len(date_values) != len(dates):
        raise AssertionError("DimDate.day is not unique")
    if any(row["region"] not in region_codes for row in customers):
        raise AssertionError("DimCustomer contains an unknown region key")
    if any(row["customer_id"] not in customer_regions for row in accounts):
        raise AssertionError("DimAccount contains an unknown customer key")
    if any(row["day"] not in date_values for row in facts):
        raise AssertionError("FactTransactions contains an unknown date key")
    if any(row["account_id"] not in account_customers for row in facts):
        raise AssertionError("FactTransactions contains an unknown account key")
    if any(row["channel"] not in channel_codes for row in facts):
        raise AssertionError("FactTransactions contains an unknown channel key")

    total_cents = sum(row["amount_cents"] for row in facts)
    account_count = len({row["account_id"] for row in facts})
    fraud_count = sum(row["synthetic_fraud"] is True for row in facts)
    monthly_cents: dict[tuple[int, int], int] = {}
    regional_cents: dict[str, int] = {}
    channel_cents: dict[str, int] = {}
    for row in facts:
        day = row["day"]
        month = (day.year, day.month)
        monthly_cents[month] = monthly_cents.get(month, 0) + row["amount_cents"]
        region = customer_regions[account_customers[row["account_id"]]]
        regional_cents[region] = regional_cents.get(region, 0) + row["amount_cents"]
        channel = row["channel"]
        channel_cents[channel] = channel_cents.get(channel, 0) + row["amount_cents"]

    if not reconciliations:
        raise AssertionError("No warehouse reconciliation record is available")
    latest = max(reconciliations, key=lambda row: row["checked_at"])
    if total_cents != latest["warehouse_total_cents"]:
        raise AssertionError("Exported fact value differs from warehouse reconciliation")
    if len(facts) != latest["warehouse_row_count"]:
        raise AssertionError("Exported fact count differs from warehouse reconciliation")
    if latest["status"] != "MATCHED" or latest["source_total_cents"] != total_cents:
        raise AssertionError("Source-to-warehouse reconciliation is not MATCHED")
    if any(sum(values for values in groups.values()) != total_cents
           for groups in (monthly_cents, regional_cents, channel_cents)):
        raise AssertionError("Monthly, regional, or channel totals do not reconcile")

    return {
        "transactions": len(facts),
        "transaction_value_cad": f"{total_cents / 100:.2f}",
        "active_accounts": account_count,
        "synthetic_fraud_count": fraud_count,
        "synthetic_fraud_rate_pct": round(100 * fraud_count / len(facts), 3),
        "monthly_difference_cents": 0,
        "regional_difference_cents": 0,
        "channel_difference_cents": 0,
        "source_warehouse_status": latest["status"],
    }


def export_workbook(
    output: Path = DEFAULT_OUTPUT,
    evaluation_file: Path = DEFAULT_EVALUATION,
    assistant_evaluation_file: Path = DEFAULT_ASSISTANT_EVALUATION,
) -> dict[str, Any]:
    load_dotenv(ROOT / ".env")
    dsn = os.environ.get("ANALYTICS_DATABASE_URL")
    if not dsn:
        raise RuntimeError(
            "Set ANALYTICS_DATABASE_URL in the environment or project .env file"
        )
    if not evaluation_file.is_file():
        raise FileNotFoundError(f"Evaluation artifact not found: {evaluation_file}")
    if not assistant_evaluation_file.is_file():
        raise FileNotFoundError(
            f"AI Analyst evaluation artifact not found: {assistant_evaluation_file}"
        )

    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    workbook.remove(workbook.active)
    row_counts: dict[str, int] = {}

    with psycopg.connect(dsn, row_factory=dict_row) as connection:
        connection.execute("SET TRANSACTION READ ONLY")
        for sheet_name, table_name, query in WAREHOUSE_QUERIES:
            cursor = connection.execute(query)
            headers = [column.name for column in cursor.description]
            records = cursor.fetchall()
            if not records and sheet_name not in {"QuarantineReasons", "FraudReviews"}:
                raise ValueError(f"Required warehouse table is empty: {sheet_name}")
            _write_sheet(
                workbook,
                sheet_name,
                table_name,
                [dict(record) for record in records],
                headers,
            )
            row_counts[sheet_name] = len(records)

    evaluation = json.loads(evaluation_file.read_text(encoding="utf-8"))
    _write_sheet(
        workbook,
        "AI_Benchmark",
        "AI_Benchmark",
        [_ai_benchmark_row(assistant_evaluation_file)],
    )
    model_rows = _evaluation_rows(evaluation)
    _write_sheet(workbook, "ModelEvaluation", "ModelEvaluation", model_rows)
    _write_sheet(
        workbook,
        "BenchmarkSummary",
        "BenchmarkSummary",
        [
            {"metric": name, "value": value, "unit": unit}
            for name, value, unit in BENCHMARK_ROWS
        ],
    )
    workbook.save(output)

    saved = load_workbook(output, read_only=False, data_only=True)
    expected_sheets = {
        name for name, _, _ in WAREHOUSE_QUERIES
    } | {"AI_Benchmark", "ModelEvaluation", "BenchmarkSummary"}
    if set(saved.sheetnames) != expected_sheets:
        raise AssertionError("Export workbook is missing one or more required sheets")
    if sum(len(sheet.tables) for sheet in saved.worksheets) != len(expected_sheets):
        raise AssertionError("Export workbook is missing one or more structured tables")
    validation = _validate_workbook(saved)

    return {
        "output": str(output),
        "sheets": len(saved.sheetnames),
        "tables": sum(len(sheet.tables) for sheet in saved.worksheets),
        "warehouse_rows": row_counts,
        "model_evaluation_rows": len(model_rows),
        "dataset_scope": "Operational synthetic demo plus separately labeled benchmark",
        "validation": validation,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--evaluation-file", type=Path, default=DEFAULT_EVALUATION)
    parser.add_argument(
        "--assistant-evaluation-file",
        type=Path,
        default=DEFAULT_ASSISTANT_EVALUATION,
    )
    args = parser.parse_args()
    result = export_workbook(
        args.output, args.evaluation_file, args.assistant_evaluation_file
    )
    print(json.dumps(result, indent=2, default=_json_default))


def _json_default(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Cannot serialize {type(value).__name__}")


if __name__ == "__main__":
    main()
