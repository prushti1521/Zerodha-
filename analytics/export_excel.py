"""Export six analytical workbooks from synthetic warehouse metrics."""
from pathlib import Path
import pandas as pd
from analytics.api import query

def export(folder="data/processed"):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    monthly=pd.DataFrame(query("monthly"))
    regions=pd.DataFrame(query("regions"))
    quality=pd.DataFrame(query("quality"))
    summary=pd.DataFrame(query("summary"))
    for name,frame in {"executive":summary,"monthly_activity":monthly,"regional_exposure":regions,"data_quality":quality,"fraud_monitor":monthly.reindex(columns=["month","transaction_count","synthetic_fraud_count"]),"customer_activity":monthly.reindex(columns=["month","active_accounts"])}.items():
        frame=frame.copy()
        for col in frame.columns:
            if isinstance(frame[col].dtype,pd.DatetimeTZDtype):
                frame[col]=frame[col].dt.tz_convert("UTC").dt.tz_localize(None)
        with pd.ExcelWriter(folder/f"{name}.xlsx",engine="openpyxl") as writer:
            frame.to_excel(writer,index=False,sheet_name="Synthetic metrics")
            sheet=writer.sheets["Synthetic metrics"]
            sheet.freeze_panes="A2"
            sheet.auto_filter.ref=sheet.dimensions
            for cells in sheet.columns:
                sheet.column_dimensions[cells[0].column_letter].width=min(45,max(14,max(len(str(c.value or "")) for c in cells)+2))
if __name__=="__main__":
    export()
