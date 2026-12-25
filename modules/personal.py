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
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        dataframe.to_excel(writer, sheet_name="Sheet1", index=False)
    return buffer.getvalue()


def _transform_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    df["Notification Date"] = pd.to_datetime(df["Notification Date"])
    df["Notification Time"] = pd.to_datetime(df["Notification Time"], format="%H:%M:%S")
    df["Call Log"] = df.apply(
        lambda x: datetime.strptime(
            f'{x["Notification Date"].strftime("%Y-%m-%d")} {x["Notification Time"].strftime("%H:%M:%S")}',
            "%Y-%m-%d %H:%M:%S",
        ),
        axis=1,
    )

    df["First OSR Start Time"] = df["First OSR Start Time"].astype(str)
    df["Last OSR Finish Date"] = df["Last OSR Finish Date"].astype(str)
    df["Last OSR Finish Time"] = df["Last OSR Finish Time"].astype(str)

    df["First OSR Start Date"] = df["First OSR Start Date"].apply(
        lambda x: "-" if str(x) == "Not Applicable" else datetime.strptime(str(x), "%d.%m.%Y")
    )
    df["First OSR Start Time"] = df["First OSR Start Time"].str.replace(
        "24:00:00", "00:00:00", regex=False
    )
    df["First OSR Start Time"] = df["First OSR Start Time"].apply(
        lambda x: "-" if x == "Not Applicable" else datetime.strptime(x, "%H:%M:%S")
    )

    df["Last OSR Finish Date"] = df["Last OSR Finish Date"].apply(
        lambda x: "-" if x == "Not Applicable" else datetime.strptime(x, "%d.%m.%Y")
    )
    df["Last OSR Finish Time"] = df["Last OSR Finish Time"].str.replace(
        "24:00:00", "00:00:00", regex=False
    )
    df["Last OSR Finish Time"] = df["Last OSR Finish Time"].apply(
        lambda x: "-" if x == "Not Applicable" else datetime.strptime(x, "%H:%M:%S")
    )

    df["CSE OSR"] = df.apply(
        lambda x: "-"
        if x["First OSR Start Date"] == "-"
        else datetime.strptime(
            f'{x["First OSR Start Date"].strftime("%Y-%m-%d")} {x["First OSR Start Time"].strftime("%H:%M:%S")}',
            "%Y-%m-%d %H:%M:%S",
        ),
        axis=1,
    )
    df["Job Done"] = df.apply(
        lambda x: "-"
        if x["Last OSR Finish Date"] == "-"
        else datetime.strptime(
            f'{x["Last OSR Finish Date"].strftime("%Y-%m-%d")} {x["Last OSR Finish Time"].strftime("%H:%M:%S")}',
            "%Y-%m-%d %H:%M:%S",
        ),
        axis=1,
    )

    df["Customer Name1"] = df["Customer Name1"].fillna("")
    df["Customer Name1"] = df.apply(
        lambda x: x["Functional Location Description"]
        if x["Customer Name1"] == ""
        else x["Customer Name1"],
        axis=1,
    )
    df["Customer Name1"] = df["Customer Name1"].str.replace("Hosp Kemaman", "Hospital Kemaman")
    df["Customer Name1"] = df["Customer Name1"].str.replace(
        "Universiti Putra Malaysia-Serdang", "Hospital Pengajar UPM Serdang"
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

            df_clean = _transform_dataframe(df_raw)
            status.update(
                label=f"Processed {len(df_clean):,} notifications successfully",
                state="complete",
            )
    except Exception as e:
        st.error(f"Could not process SAP workbook: {e}")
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

        # Build a single convenience ZIP of all hospital workbooks
        zip_buf = io.BytesIO()
        hospital_files: dict[str, bytes] = {}
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for hospital in hospital_list:
                df_temp = (
                    df_clean[df_clean["Customer Name1"] == hospital]
                    .sort_values(by="Notification", ascending=True)
                    .reset_index(drop=True)[cols_to_export]
                    .rename(columns=renamed_cols)
                )
                xlsx_bytes = _dataframe_to_excel_bytes(df_temp)
                hospital_files[hospital] = xlsx_bytes
                safe_name = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in str(hospital)).strip()
                zf.writestr(f"{safe_name or 'site'}.xlsx", xlsx_bytes)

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
            label_visibility="collapsed",
        )
        visible_hospitals = [
            h for h in hospital_list if not filter_site or filter_site.lower() in str(h).lower()
        ]

        for row_start in range(0, len(visible_hospitals), 2):
            row_cols = st.columns(2, gap="medium")
            for col, hospital in zip(row_cols, visible_hospitals[row_start : row_start + 2]):
                count = int(df_agg.loc[df_agg["Customer Name1"] == hospital, "Notification"].iloc[0])
                with col:
                    st.download_button(
                        label=f"{hospital} ({count})",
                        data=hospital_files[hospital],
                        file_name=f"{hospital}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        icon=":material/download:",
                        width="stretch",
                        key=f"sap_dl_{hospital}",
                    )

    render_footer(left_text="Excel ETL powered by pandas + xlsxwriter")
