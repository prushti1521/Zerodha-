"""Export multi-sheet financial analysis workbooks from synthetic warehouse metrics and validate them."""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

from analytics.api import query

HEADER_FILL = PatternFill(start_color="14243B", end_color="14243B", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
TITLE_FONT = Font(size=14, bold=True, color="14243B")
WARN_FILL = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")


def _strip_tz(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if isinstance(out[col].dtype, pd.DatetimeTZDtype):
            out[col] = out[col].dt.tz_convert("UTC").dt.tz_localize(None)
    return out


def _autofit(ws):
    for col_cells in ws.columns:
        letter = get_column_letter(col_cells[0].column)
        max_len = max((len(str(c.value or "")) for c in col_cells), default=10)
        ws.column_dimensions[letter].width = min(42, max(13, max_len + 3))


def _write_table_sheet(wb: Workbook, title: str, df: pd.DataFrame, table_name: str):
    ws = wb.create_sheet(title=title)
    df = _strip_tz(df)
    if df.empty:
        ws.append(["No records"])
        return ws, 1, 1

    headers = list(df.columns)
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for row in df.itertuples(index=False, name=None):
        ws.append([float(v) if hasattr(v, "as_integer_ratio") and not isinstance(v, (int, bool)) else v for v in row])

    ws.freeze_panes = "A2"
    max_row = ws.max_row
    max_col = ws.max_column
    ref = f"A1:{get_column_letter(max_col)}{max_row}"
    tbl = Table(displayName=table_name, ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
    ws.add_table(tbl)
    _autofit(ws)
    return ws, max_row, max_col


def validate_workbook(path: Path) -> dict:
    wb = load_workbook(path, data_only=False)
    info = {
        "file": path.name,
        "sheets": wb.sheetnames,
        "tables": sum(len(ws.tables) for ws in wb.worksheets),
        "charts": sum(len(ws._charts) for ws in wb.worksheets),
        "formulas": 0,
    }
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            for val in row:
                if isinstance(val, str) and val.startswith("="):
                    info["formulas"] += 1
    assert len(info["sheets"]) >= 1, f"Workbook {path} has no sheets"
    assert info["tables"] >= 1, f"Workbook {path} has no Excel tables"
    return info


def build_executive_workbook(folder: Path) -> Path:
    summary = pd.DataFrame(query("summary"))
    monthly = pd.DataFrame(query("monthly"))
    regions = pd.DataFrame(query("regions"))
    channels = pd.DataFrame(query("channels"))
    fraud = pd.DataFrame(query("fraud"))
    quality = pd.DataFrame(query("quality"))
    cohorts = pd.DataFrame(query("cohorts"))

    wb = Workbook()
    # Remove default sheet after creating Executive_Summary
    exec_ws = wb.active
    exec_ws.title = "Executive_Summary"
    exec_ws["A1"] = "FinSight AI — Executive Financial Analysis (Synthetic Data Only)"
    exec_ws["A1"].font = TITLE_FONT
    exec_ws["A2"] = "All figures originate from the isolated PostgreSQL synthetic analytics warehouse."

    s = summary.iloc[0].to_dict() if not summary.empty else {}
    kpi_rows = [
        ("KPI Metric", "Value", "Notes"),
        ("Total Transactions", int(s.get("transactions", 0)), "Fact table row count"),
        ("Total Value (CAD)", float(s.get("value", 0)), "Sum of amount_cents / 100"),
        ("Average Ticket (CAD)", "=IFERROR(B6/B5, 0)", "Dynamic formula: Value / Transactions"),
        ("Active Accounts", int(s.get("active_accounts", 0)), "Distinct account_id"),
        ("Synthetic Fraud Count", int(s.get("synthetic_fraud_count", 0)), "Flagged synthetic_fraud = true"),
        ("Synthetic Fraud Rate", "=IFERROR(B9/B5, 0)", "Dynamic formula: Fraud / Transactions"),
    ]
    for r_idx, row in enumerate(kpi_rows, start=4):
        for c_idx, val in enumerate(row, start=1):
            cell = exec_ws.cell(row=r_idx, column=c_idx, value=val)
            if r_idx == 4:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
    exec_ws["B5"].number_format = "#,##0"
    exec_ws["B6"].number_format = "#,##0.00"
    exec_ws["B7"].number_format = "#,##0.00"
    exec_ws["B8"].number_format = "#,##0"
    exec_ws["B9"].number_format = "#,##0"
    exec_ws["B10"].number_format = "0.00%"

    kpi_tbl = Table(displayName="ExecutiveKPIs", ref="A4:C10")
    kpi_tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
    exec_ws.add_table(kpi_tbl)

    # Financial Reconciliation block
    m_end = max(2, len(monthly) + 1)
    r_end = max(2, len(regions) + 1)
    c_end = max(2, len(channels) + 1)
    recon_rows = [
        ("Reconciliation Check", "Amount (CAD)", "Status"),
        ("Monthly_Activity Sum", f"=SUM(Monthly_Activity!C2:C{m_end})", '=IF(ROUND(B13,2)=ROUND(B6,2),"MATCHED","MISMATCH")'),
        ("Regional_Exposure Sum", f"=SUM(Regional_Exposure!F2:F{r_end})", '=IF(ROUND(B14,2)=ROUND(B6,2),"MATCHED","MISMATCH")'),
        ("Channel_Mix Sum", f"=SUM(Channel_Mix!E2:E{c_end})", '=IF(ROUND(B15,2)=ROUND(B6,2),"MATCHED","MISMATCH")'),
    ]
    for r_idx, row in enumerate(recon_rows, start=12):
        for c_idx, val in enumerate(row, start=1):
            cell = exec_ws.cell(row=r_idx, column=c_idx, value=val)
            if r_idx == 12:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
    for r in (13, 14, 15):
        exec_ws[f"B{r}"].number_format = "#,##0.00"

    # Data sheets
    m_ws, m_max, _ = _write_table_sheet(wb, "Monthly_Activity", monthly, "MonthlyActivityTbl")
    if m_max > 2:
        m_ws["F1"] = "MoM_Growth_Pct"
        m_ws["F1"].fill = HEADER_FILL
        m_ws["F1"].font = HEADER_FONT
        for r in range(3, m_max + 1):
            m_ws[f"F{r}"] = f"=IFERROR((C{r}-C{r-1})/C{r-1}, 0)"
            m_ws[f"F{r}"].number_format = "0.00%"
        line = LineChart()
        line.title = "Monthly Transaction Value (CAD)"
        line.y_axis.title = "CAD"
        line.add_data(Reference(m_ws, min_col=3, min_row=1, max_row=m_max), titles_from_data=True)
        line.set_categories(Reference(m_ws, min_col=1, min_row=2, max_row=m_max))
        line.width = 18
        line.height = 10
        m_ws.add_chart(line, "H2")

    r_ws, r_max, _ = _write_table_sheet(wb, "Regional_Exposure", regions, "RegionalExposureTbl")
    if r_max > 1:
        r_ws.conditional_formatting.add(
            f"I2:I{r_max}",
            ColorScaleRule(start_type="min", start_color="E2EFDA", end_type="max", end_color="F8CBAD"),
        )
        bar = BarChart()
        bar.title = "Regional Transaction Value (CAD)"
        bar.add_data(Reference(r_ws, min_col=6, min_row=1, max_row=r_max), titles_from_data=True)
        bar.set_categories(Reference(r_ws, min_col=1, min_row=2, max_row=r_max))
        bar.width = 16
        bar.height = 9
        r_ws.add_chart(bar, "K2")

    c_ws, c_max, _ = _write_table_sheet(wb, "Channel_Mix", channels, "ChannelMixTbl")
    if c_max > 1:
        cbar = BarChart()
        cbar.title = "Channel Value (CAD)"
        cbar.add_data(Reference(c_ws, min_col=5, min_row=1, max_row=c_max), titles_from_data=True)
        cbar.set_categories(Reference(c_ws, min_col=1, min_row=2, max_row=c_max))
        cbar.width = 15
        cbar.height = 9
        c_ws.add_chart(cbar, "I2")

    f_ws, f_max, _ = _write_table_sheet(wb, "Fraud_Monitoring", fraud, "FraudMonitorTbl")
    if f_max > 1:
        f_ws.conditional_formatting.add(
            f"E2:E{f_max}",
            CellIsRule(operator="greaterThan", formula=["2.0"], fill=WARN_FILL),
        )

    q_ws, q_max, _ = _write_table_sheet(wb, "Data_Quality", quality, "DataQualityTbl")
    if q_max > 1:
        q_ws.conditional_formatting.add(
            f"D2:D{q_max}",
            CellIsRule(operator="greaterThan", formula=["0"], fill=WARN_FILL),
        )

    _write_table_sheet(wb, "Customer_Cohorts", cohorts, "CustomerCohortsTbl")

    doc_ws = wb.create_sheet(title="Documentation")
    doc_ws["A1"] = "FinSight AI Workbook Documentation"
    doc_ws["A1"].font = TITLE_FONT
    docs = [
        ("Dataset Scope", "100% synthetic Canadian banking transactions; isolated from Zerodha demo trading accounts."),
        ("PivotTables Note", "openpyxl does not natively author binary PivotTable caches; all tables are formatted as structured Excel Tables ready for one-click PivotTable insertion."),
        ("Review Status", "Approved"),
    ]
    for idx, (k, v) in enumerate(docs, start=3):
        doc_ws[f"A{idx}"] = k
        doc_ws[f"A{idx}"].font = Font(bold=True)
        doc_ws[f"B{idx}"] = v
    dv = DataValidation(type="list", formula1='"Draft,Reviewed,Approved"', allow_blank=False)
    doc_ws.add_data_validation(dv)
    dv.add(doc_ws["B5"])

    _autofit(exec_ws)
    _autofit(doc_ws)

    out_path = folder / "finsight_executive_workbook.xlsx"
    wb.save(out_path)
    return out_path


def export(folder="data/processed"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    monthly = pd.DataFrame(query("monthly"))
    regions = pd.DataFrame(query("regions"))
    quality = pd.DataFrame(query("quality"))
    summary = pd.DataFrame(query("summary"))

    generated = []
    exec_wb = build_executive_workbook(folder)
    generated.append(validate_workbook(exec_wb))

    domain_frames = {
        "executive": summary,
        "monthly_activity": monthly,
        "regional_exposure": regions,
        "data_quality": quality,
        "fraud_monitor": monthly.reindex(columns=["month", "transaction_count", "synthetic_fraud_count"]),
        "customer_activity": monthly.reindex(columns=["month", "active_accounts"]),
    }
    for name, frame in domain_frames.items():
        wb = Workbook()
        wb.remove(wb.active)
        _write_table_sheet(wb, "Synthetic metrics", frame, f"{name}_tbl")
        out_path = folder / f"{name}.xlsx"
        wb.save(out_path)
        generated.append(validate_workbook(out_path))

    return generated


if __name__ == "__main__":
    import json
    print(json.dumps(export(), indent=2))
