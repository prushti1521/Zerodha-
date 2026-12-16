import json
import os
import tempfile
import unittest
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from fastapi.testclient import TestClient

from analytics import credit, customer_models, export_excel, feedback, forecast, generate, models, pipeline
from analytics.api import app


class ExpandedPipelineAndAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dsn = os.environ.get("ANALYTICS_TEST_DATABASE_URL") or os.environ.get("ANALYTICS_DATABASE_URL", "")
        os.environ.setdefault("ANALYTICS_API_KEY", "test-key-local")

    def test_json_and_parquet_etl_with_quarantine_and_incremental(self):
        if not self.dsn:
            self.skipTest("ANALYTICS_DATABASE_URL not configured")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            generate.generate(p, customers=10, accounts=15, transactions=40, seed=7)
            df_c = pd.read_csv(p / "customers.csv")
            df_a = pd.read_csv(p / "accounts.csv")
            df_t = pd.read_csv(p / "transactions.csv")

            # Write JSON copy with 1 invalid row
            j_dir = p / "json_src"
            j_dir.mkdir()
            (j_dir / "customers.json").write_text(df_c.to_json(orient="records"), encoding="utf-8")
            (j_dir / "accounts.json").write_text(df_a.to_json(orient="records"), encoding="utf-8")
            tx_records = df_t.to_dict(orient="records")
            tx_records.append({"transaction_id": 99999, "account_id": 1, "date": "2024-01-01", "amount_cents": -50, "currency": "CAD", "channel": "WEB", "synthetic_fraud": 0})
            (j_dir / "transactions.json").write_text(json.dumps(tx_records), encoding="utf-8")

            res_json = pipeline.load(j_dir, self.dsn, fmt="json")
            self.assertEqual(res_json["accepted"], 40)
            self.assertEqual(res_json["rejected"], 1)
            self.assertEqual(res_json["reconciliation"], "MATCHED")
            self.assertEqual(res_json["source_format"], "JSON")

            # Write Parquet copy
            pq_dir = p / "pq_src"
            pq_dir.mkdir()
            pq.write_table(pa.Table.from_pandas(df_c), pq_dir / "customers.parquet")
            pq.write_table(pa.Table.from_pandas(df_a), pq_dir / "accounts.parquet")
            pq.write_table(pa.Table.from_pandas(df_t), pq_dir / "transactions.parquet")

            res_pq = pipeline.load(pq_dir, self.dsn, fmt="parquet")
            self.assertEqual(res_pq["accepted"], 40)
            self.assertEqual(res_pq["reconciliation"], "MATCHED")
            self.assertEqual(res_pq["source_format"], "PARQUET")

            # Incremental re-run of same file skips unchanged
            res_skip = pipeline.load(pq_dir, self.dsn, fmt="parquet", incremental=True)
            self.assertEqual(res_skip["status"], "SKIPPED_UNCHANGED")

    def test_ml_modules_return_baselines_and_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            generate.generate(p, customers=80, accounts=120, transactions=1500, seed=42)
            fraud_res = models.evaluate(str(p / "transactions.csv"))
            self.assertIn("baseline_majority", fraud_res["metrics"])
            self.assertIn("threshold", fraud_res["metrics"]["logistic"])
            self.assertIn("f1", fraud_res["metrics"]["forest"])

            seg_res = customer_models.evaluate_segmentation(str(p))
            self.assertIn("silhouette_score", seg_res)
            self.assertEqual(len(seg_res["cluster_profiles"]), 4)

            fc_res = forecast.evaluate(str(p / "transactions.csv"))
            self.assertIn("ridge_seasonal", fc_res["models"])

            fb_res = feedback.evaluate()
            self.assertGreater(fb_res["accuracy"], fb_res["baseline_accuracy"])

            cr_res = credit.evaluate(n=5000)
            self.assertTrue(cr_res["educational_only"])
            self.assertGreater(cr_res["pr_auc"], cr_res["baseline_pr_auc"])

    def test_api_endpoints_and_excel_export(self):
        if not self.dsn:
            self.skipTest("ANALYTICS_DATABASE_URL not configured")
        with tempfile.TemporaryDirectory() as seed_tmp:
            generate.generate(seed_tmp, customers=10, accounts=15, transactions=40, seed=11)
            pipeline.load(seed_tmp, self.dsn)
        client = TestClient(app)
        self.assertEqual(client.get("/health").status_code, 200)
        self.assertEqual(client.get("/metrics/summary").status_code, 401)

        headers = {"X-Analytics-Key": os.environ["ANALYTICS_API_KEY"]}
        for m in ("summary", "monthly", "growth", "regions", "channels", "fraud", "cohorts", "quality", "freshness", "lineage", "profiles"):
            r = client.get(f"/metrics/{m}", headers=headers)
            self.assertEqual(r.status_code, 200, f"Failed metric {m}: {r.text}")
            self.assertTrue(r.json()["synthetic"])

        ask_res = client.post("/ask", json={"question": "What is the regional exposure across provinces?"}, headers=headers)
        self.assertEqual(ask_res.status_code, 200)
        self.assertEqual(ask_res.json()["source"], "analytics.regions")

        with tempfile.TemporaryDirectory() as tmp:
            generated = export_excel.export(tmp)
            self.assertTrue(any(g["file"] == "finsight_executive_workbook.xlsx" and g["charts"] >= 3 for g in generated))


if __name__ == "__main__":
    unittest.main()
