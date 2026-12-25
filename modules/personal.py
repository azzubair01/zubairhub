import io
import zipfile
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.styles import (
    BRAND_PALETTE,
    apply_plotly_theme,
    render_empty_state,
    render_footer,
    render_page_header,
)
from modules.utils.security import sanitize_filename, sanitize_spreadsheet_df

REQUIRED_COLUMNS = [
    "Notification Date",
    "Notification Time",
    "First OSR Start Date",
    "First OSR Start Time",
    "Last OSR Finish Date",
    "Last OSR Finish Time",
    "Customer Name1",
    "Functional Location Description",
    "Notification",
    "Notification Type",
    "Effect Code Text",
    "Equipment Description",
    "Serial Number",
    "Notification Text",
    "Resolution Type",
]


def _dataframe_to_excel_bytes(dataframe: pd.DataFrame) -> bytes:
    buffer = io.BytesIO()
    safe_df = sanitize_spreadsheet_df(dataframe)
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        safe_df.to_excel(writer, sheet_name="Sheet1", index=False)
    return buffer.getvalue()


def _parse_date_safe(val, fmt: str = "%d.%m.%Y"):
    """Parse a SAP date value safely; return '-' on missing/Not Applicable/malformed cells."""
    if pd.isna(val):
        return "-"
    if isinstance(val, (datetime, pd.Timestamp)):
        return val
    raw = str(val).strip()
    if not raw or raw.lower() in {"not applicable", "nan", "nat", "-"}:
        return "-"
    try:
        return datetime.strptime(raw, fmt)
    except ValueError:
        parsed = pd.to_datetime(raw, dayfirst=True, errors="coerce")
        return "-" if pd.isna(parsed) else parsed.to_pydatetime()


def _parse_time_safe(val):
    """Parse a SAP HH:MM:SS time value safely; normalize 24:00:00 and handle blanks."""
    if pd.isna(val):
        return "-"
    if isinstance(val, (datetime, pd.Timestamp)):
        return val
    raw = str(val).strip().replace("24:00:00", "00:00:00")
    if not raw or raw.lower() in {"not applicable", "nan", "nat", "-"}:
        return "-"
    try:
        return datetime.strptime(raw, "%H:%M:%S")
    except ValueError:
        parsed = pd.to_datetime(raw, errors="coerce")
        return "-" if pd.isna(parsed) else parsed.to_pydatetime()


def _combine_dt(date_val, time_val):
    if date_val == "-" or time_val == "-" or pd.isna(date_val) or pd.isna(time_val):
        return "-"
    try:
        return datetime.strptime(
            f"{date_val.strftime('%Y-%m-%d')} {time_val.strftime('%H:%M:%S')}",
            "%Y-%m-%d %H:%M:%S",
        )
    except Exception:
        return "-"


def _transform_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    df["Notification Date"] = pd.to_datetime(df["Notification Date"], errors="coerce")
    df["Notification Time"] = df["Notification Time"].apply(_parse_time_safe)
    df["Call Log"] = df.apply(
        lambda x: _combine_dt(x["Notification Date"], x["Notification Time"]),
        axis=1,
    )

    df["First OSR Start Date"] = df["First OSR Start Date"].apply(_parse_date_safe)
    df["First OSR Start Time"] = df["First OSR Start Time"].apply(_parse_time_safe)
    df["Last OSR Finish Date"] = df["Last OSR Finish Date"].apply(_parse_date_safe)
    df["Last OSR Finish Time"] = df["Last OSR Finish Time"].apply(_parse_time_safe)

    df["CSE OSR"] = df.apply(
        lambda x: _combine_dt(x["First OSR Start Date"], x["First OSR Start Time"]),
        axis=1,
    )
    df["Job Done"] = df.apply(
        lambda x: _combine_dt(x["Last OSR Finish Date"], x["Last OSR Finish Time"]),
        axis=1,
    )

    df["Customer Name1"] = df["Customer Name1"].fillna("").astype(str)
    df["Functional Location Description"] = df["Functional Location Description"].fillna("").astype(str)
    df["Customer Name1"] = df.apply(
        lambda x: x["Functional Location Description"]
        if x["Customer Name1"].strip() == ""
        else x["Customer Name1"],
        axis=1,
    )
    df["Customer Name1"] = df["Customer Name1"].str.replace("Hosp Kemaman", "Hospital Kemaman", regex=False)
    df["Customer Name1"] = df["Customer Name1"].str.replace(
        "Universiti Putra Malaysia-Serdang", "Hospital Pengajar UPM Serdang", regex=False
    )
    df["Scanning Affected, (x)"] = ""
    df["Downtime, hr (D-A)"] = 0
    df["Comments / Remarks"] = "Refer FSR"
    return df


def transform_sap_data() -> None:
    render_page_header(
        title="SAP Data Transformer",
        subtitle=(
            "Upload a raw SAP notification Excel export (`Sheet1`) to normalize date/time stamps, "
            "visualize volume by hospital, and export clean per-site spreadsheets."
        ),
        tags=["Excel ETL", "SAP Notifications", "Batch Export"],
    )

    with st.expander("Expected Excel Columns (`Sheet1`)", icon=":material/info:", expanded=False):
        st.markdown(", ".join(f"`{col}`" for col in REQUIRED_COLUMNS))

    uploaded_file = st.file_uploader(
        label="Upload SAP Excel export (.xlsx)",
        type=["xlsx", "xls"],
        key="sap_excel_uploader",
    )

    if uploaded_file is None:
        render_empty_state(
            "Ready for SAP Excel upload",
            "Drop a `.xlsx` file exported from SAP above to automatically clean dates, aggregate counts, and generate hospital workbooks.",
        )
        render_footer(left_text="Excel processing powered by pandas, openpyxl, and xlsxwriter")
        return

    try:
        with st.status("Cleaning and reshaping SAP workbook...", expanded=False) as status:
            df_raw = pd.read_excel(uploaded_file, sheet_name="Sheet1")
            missing_cols = [c for c in REQUIRED_COLUMNS if c not in df_raw.columns]
            if missing_cols:
                status.update(label="Missing expected columns", state="error", expanded=True)
                st.error(
                    "The uploaded workbook is missing required column(s): "
                    + ", ".join(f"`{c}`" for c in missing_cols)
                )
                return

            if df_raw.empty:
                status.update(label="Workbook is empty", state="error", expanded=True)
                st.warning("The uploaded `Sheet1` contains 0 rows.")
                return

            df_clean = _transform_dataframe(df_raw)
            status.update(
                label=f"Processed {len(df_clean):,} notifications successfully",
                state="complete",
            )
    except Exception:
        st.error("Could not process this SAP Excel file. Ensure `Sheet1` exists and is a valid workbook.")
        return

    df_agg = (
        df_clean.groupby("Customer Name1", as_index=False)
        .agg({"Notification": "count"})
        .sort_values("Notification", ascending=False)
        .reset_index(drop=True)
    )

    # KPI Strip
    k1, k2, k3 = st.columns(3)
    k1.metric("Total Notifications", f"{len(df_clean):,}")
    k2.metric("Sites / Hospitals", f"{len(df_agg):,}")
    top_site = df_agg.iloc[0]["Customer Name1"] if not df_agg.empty else "—"
    k3.metric("Highest Volume Site", str(top_site))

    st.space("small")

    cols_to_export = [
        "Notification Type",
        "Call Log",
        "Effect Code Text",
        "Notification",
        "Equipment Description",
        "Serial Number",
        "Notification Text",
        "Resolution Type",
        "Scanning Affected, (x)",
        "CSE OSR",
        "Job Done",
        "Downtime, hr (D-A)",
        "Comments / Remarks",
    ]
    renamed_cols = {
        "Effect Code Text": "Effect",
        "Equipment Description": "System Name",
        "Notification Text": "Description",
        "Resolution Type": "Support Type",
    }

    tab_chart, tab_exports = st.tabs([
        ":material/bar_chart: Volume by Site",
        f":material/folder_zip: Export Workbooks ({len(df_agg)})",
    ])

    with tab_chart:
        fig = px.bar(
            df_agg.sort_values("Notification", ascending=True),
            x="Notification",
            y="Customer Name1",
            orientation="h",
            text="Notification",
            title="Notifications per Hospital / Customer Site",
            color_discrete_sequence=[BRAND_PALETTE[0]],
        )
        fig.update_traces(textposition="outside")
        fig.update_layout(
            showlegend=False,
            xaxis_title="Notification Count",
            yaxis_title="",
            margin=dict(t=55, b=35, l=20, r=40),
        )
        apply_plotly_theme(fig, height=max(360, min(720, len(df_agg) * 34 + 100)))
        st.plotly_chart(fig, width="stretch")

    with tab_exports:
        hospital_list = df_agg["Customer Name1"].tolist()

        # Build a single convenience ZIP of all hospital workbooks with sanitized filenames
        zip_buf = io.BytesIO()
        hospital_files: dict[str, tuple[str, bytes]] = {}
        used_names: dict[str, int] = {}
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for hospital in hospital_list:
                df_temp = (
                    df_clean[df_clean["Customer Name1"] == hospital]
                    .sort_values(by="Notification", ascending=True)
                    .reset_index(drop=True)[cols_to_export]
                    .rename(columns=renamed_cols)
                )
                xlsx_bytes = _dataframe_to_excel_bytes(df_temp)
                stem = sanitize_filename(str(hospital), default="site")
                used_names[stem] = used_names.get(stem, 0) + 1
                unique_stem = f"{stem}_{used_names[stem]}" if used_names[stem] > 1 else stem
                filename = f"{unique_stem}.xlsx"
                hospital_files[hospital] = (filename, xlsx_bytes)
                zf.writestr(filename, xlsx_bytes)

        st.download_button(
            label=f"Download All {len(hospital_list)} Workbooks (.zip)",
            data=zip_buf.getvalue(),
            file_name="sap_hospital_exports.zip",
            mime="application/zip",
            type="primary",
            icon=":material/folder_zip:",
            width="stretch",
        )

        st.space("small")
        filter_site = st.text_input(
            "Filter sites",
            placeholder="Search hospital or customer name...",
            max_chars=120,
            label_visibility="collapsed",
        )
        visible_hospitals = [
            h for h in hospital_list if not filter_site or filter_site.lower() in str(h).lower()
        ]

        for row_start in range(0, len(visible_hospitals), 2):
            row_cols = st.columns(2, gap="medium")
            for idx, (col, hospital) in enumerate(
                zip(row_cols, visible_hospitals[row_start : row_start + 2])
            ):
                count = int(df_agg.loc[df_agg["Customer Name1"] == hospital, "Notification"].iloc[0])
                safe_fname, data_bytes = hospital_files[hospital]
                with col:
                    st.download_button(
                        label=f"{hospital} ({count})",
                        data=data_bytes,
                        file_name=safe_fname,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        icon=":material/download:",
                        width="stretch",
                        key=f"sap_dl_{row_start + idx}_{safe_fname}",
                    )

    render_footer(left_text="Excel ETL powered by pandas + xlsxwriter")
