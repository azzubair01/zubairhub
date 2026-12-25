import io
import json
import os
import re

import pandas as pd
import plotly.express as px
import pymupdf
import streamlit as st
from PIL import Image

from modules.styles import (
    BRAND_PALETTE,
    apply_plotly_theme,
    render_empty_state,
    render_footer,
    render_page_header,
)
from modules.utils.generative_ai import (
    DEFAULT_MODEL,
    generate_response,
    is_api_key_configured,
)
from modules.utils.security import safe_load_image, sanitize_spreadsheet_df

MAX_PDF_PAGES = 15

SAMPLE_PDF_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "bank_data",
    "bank_statement_example.pdf",
)

ANALYSIS_PROMPT = """
You are an expert financial auditor. Carefully analyze the provided bank statement images.

TASK:
1. Identify EVERY SINGLE transaction across ALL provided pages. Do not skip any.
2. Extract the 'Opening Balance' or 'Previous Balance' from the start of the statement.
3. Classify if this is a 'credit' card statement or a 'debit' (checking/savings) account statement.
4. Extract details for: Date, Transaction Description, Credit, Debit, Amount, and Balance for each transaction.
5. Return the data as a JSON object.

JSON STRUCTURE:
{
  "statement_type": "credit" or "debit",
  "opening_balance": numeric_value_or_null,
  "transactions": [
    {
      "date": "YYYY-MM-DD",
      "transaction": "Full description here",
      "credit": numeric_value_or_null,
      "debit": numeric_value_or_null,
      "amount": numeric_value_or_null,
      "balance": numeric_value_or_null
    }
  ]
}

CONSTRAINTS:
- Return ONLY the JSON object. No other text, no markdown code blocks.
- Ensure all transactions from all pages are included in the 'transactions' array.
- Use null for missing numeric values.
- MANDATORY: Every transaction MUST have a valid date in YYYY-MM-DD format. Do not return null for date. If the date is missing for a transaction, infer it from surrounding transactions.
- Standardize dates to YYYY-MM-DD format.
""".strip()


def _pdf_bytes_to_images(pdf_bytes: bytes, max_pages: int = MAX_PDF_PAGES) -> tuple[list[Image.Image], int]:
    """
    Render up to max_pages of a PDF byte stream to bounded PIL images.
    Returns (images, total_pages_in_pdf).
    """
    images: list[Image.Image] = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        total_pages = len(doc)
        pages_to_render = min(total_pages, max_pages)
        for page_index in range(pages_to_render):
            page = doc.load_page(page_index)
            pix = page.get_pixmap(dpi=150)
            img = safe_load_image(io.BytesIO(pix.tobytes("png")), max_dim=1800)
            images.append(img)
    return images, total_pages


def _clean_numeric(val) -> float:
    if pd.isna(val):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    cleaned = re.sub(r"[^\d.-]", "", str(val))
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _validate_statement_payload(parsed_data) -> dict:
    """Validate and normalize untrusted AI JSON output before DataFrame construction."""
    if isinstance(parsed_data, list):
        if not all(isinstance(row, dict) for row in parsed_data):
            raise ValueError("Transactions list must contain JSON objects.")
        return {"statement_type": "debit", "opening_balance": 0, "transactions": parsed_data}

    if not isinstance(parsed_data, dict):
        raise ValueError("Expected a JSON object from the AI response.")

    txns = parsed_data.get("transactions")
    if not isinstance(txns, list) or not all(isinstance(row, dict) for row in txns):
        raise ValueError("AI response is missing a valid 'transactions' list of objects.")

    stmt_type = str(parsed_data.get("statement_type", "debit")).strip().lower()
    if stmt_type not in {"credit", "debit"}:
        stmt_type = "debit"

    return {
        "statement_type": stmt_type,
        "opening_balance": parsed_data.get("opening_balance", 0),
        "transactions": txns,
    }


def _clear_data_source() -> None:
    st.session_state.bank_images = []
    st.session_state.analysis_result = None
    st.session_state.pop("last_uploaded_file_key", None)


def bank_statement_parser() -> None:
    """Streamlit interface for parsing bank statements using Google Gemini."""
    render_page_header(
        title="Bank Statement Parser",
        subtitle=(
            "Convert multi-page PDF or image statements into structured transactions, "
            "cashflow metrics, and interactive balance visualizations with Gemini Vision."
        ),
        tags=["Gemini Vision", "PDF to JSON", "Financial Analytics"],
    )

    if not is_api_key_configured():
        st.warning(
            "**GEMINI_API_KEY is not configured.** You can preview statements now, "
            "and add `GEMINI_API_KEY` to Streamlit Cloud **App Settings → Secrets** or the sidebar to run AI extraction.",
            icon=":material/key:",
        )

    if "bank_images" not in st.session_state:
        st.session_state.bank_images = []
    if "analysis_result" not in st.session_state:
        st.session_state.analysis_result = None

    # Top control card
    with st.card(label="Statement Source", icon=":material/upload_file:", border=True):
        ctrl_left, ctrl_right = st.columns([2, 1], vertical_alignment="center")
        with ctrl_left:
            data_source = st.segmented_control(
                "Choose data source",
                options=["Use Masked Sample", "Upload Statement"],
                default="Use Masked Sample",
                selection_mode="single",
                on_change=_clear_data_source,
                label_visibility="collapsed",
            )
            if not data_source:
                data_source = "Use Masked Sample"

        if data_source == "Upload Statement":
            uploaded_file = st.file_uploader(
                f"Upload PDF (up to {MAX_PDF_PAGES} pages) or image statement",
                type=["png", "jpg", "jpeg", "pdf"],
            )
            if uploaded_file is not None:
                file_key = f"{uploaded_file.name}_{uploaded_file.size}"
                if st.session_state.get("last_uploaded_file_key") != file_key:
                    st.session_state.bank_images = []
                    st.session_state.analysis_result = None
                    st.session_state.last_uploaded_file_key = file_key
                    try:
                        if uploaded_file.type.startswith("image"):
                            st.session_state.bank_images = [safe_load_image(uploaded_file, max_dim=1800)]
                        elif uploaded_file.type == "application/pdf":
                            with st.spinner("Rendering PDF pages..."):
                                imgs, total_pages = _pdf_bytes_to_images(uploaded_file.read())
                                st.session_state.bank_images = imgs
                                if total_pages > MAX_PDF_PAGES:
                                    st.warning(
                                        f"PDF has {total_pages} pages; capped to the first {MAX_PDF_PAGES} pages "
                                        "to protect server memory and API payload limits."
                                    )
                        else:
                            st.error("Unsupported file type.")
                    except Exception:
                        st.error("Could not decode the uploaded statement. Please verify the file is valid.")
        else:
            # Automatically load masked sample on selection for zero-friction demoing
            if not st.session_state.bank_images:
                if os.path.exists(SAMPLE_PDF_PATH):
                    try:
                        with open(SAMPLE_PDF_PATH, "rb") as f:
                            imgs, _ = _pdf_bytes_to_images(f.read())
                            st.session_state.bank_images = imgs
                    except Exception:
                        st.error("Error loading masked sample PDF.")
                else:
                    st.error("Sample PDF not found at `modules/bank_data/bank_statement_example.pdf`.")
            st.caption("Privacy-safe synthetic statement loaded automatically (60 transactions across May–June).")

        with ctrl_right:
            analyze_clicked = st.button(
                "Analyze Statement",
                type="primary",
                icon=":material/analytics:",
                width="stretch",
                disabled=not st.session_state.bank_images,
            )

    # Run Gemini analysis (never cache uploaded user financial statements!)
    if analyze_clicked:
        images = st.session_state.get("bank_images", [])
        if not images:
            st.warning("Please upload a statement or select the masked sample first.")
        else:
            selected_model = st.session_state.get("selected_model", DEFAULT_MODEL)
            is_sample = data_source == "Use Masked Sample"
            with st.status(f"Analyzing {len(images)} page(s) with {selected_model}...", expanded=True) as status:
                st.write("Sending rendered statement pages to Gemini Vision...")
                result = generate_response(
                    ANALYSIS_PROMPT,
                    images,
                    model_name=selected_model,
                    use_cache=is_sample,
                )

                if result.startswith("Error:"):
                    status.update(label="Analysis failed", state="error", expanded=True)
                    st.error(result)
                else:
                    json_str = result.strip()
                    if json_str.startswith("```json"):
                        json_str = json_str[7:]
                    elif json_str.startswith("```"):
                        json_str = json_str[3:]
                    if json_str.endswith("```"):
                        json_str = json_str[:-3]
                    json_str = json_str.strip()

                    try:
                        parsed_raw = json.loads(json_str)
                        validated = _validate_statement_payload(parsed_raw)
                        st.session_state.analysis_result = validated
                        status.update(label="Extraction complete", state="complete", expanded=False)
                        st.toast("Bank statement analyzed!", icon=":material/check_circle:")
                    except (json.JSONDecodeError, ValueError) as e:
                        status.update(label="Could not parse structured JSON", state="error", expanded=True)
                        st.error(f"AI response did not match the expected transaction schema: {e}")

    # Display results or preview
    if st.session_state.analysis_result:
        try:
            normalized = _validate_statement_payload(st.session_state.analysis_result)
        except ValueError as e:
            st.error(f"Invalid analysis data: {e}")
            st.session_state.analysis_result = None
            return

        df = pd.DataFrame(normalized["transactions"])
        opening_balance_val = normalized["opening_balance"]
        statement_type = normalized["statement_type"]

        if df.empty:
            st.warning("No transactions were detected in this statement.")
            return

        display_df = df.rename(
            columns={
                "date": "Date",
                "transaction": "Transaction Description",
                "credit": "Credit",
                "debit": "Debit",
                "amount": "Amount",
                "balance": "Balance",
            }
        )

        for required_col in ["Date", "Transaction Description", "Credit", "Debit", "Balance"]:
            if required_col not in display_df.columns:
                display_df[required_col] = None

        display_df["Date"] = pd.to_datetime(display_df["Date"], errors="coerce").dt.date
        display_df["Credit"] = display_df["Credit"].apply(_clean_numeric)
        display_df["Debit"] = display_df["Debit"].apply(_clean_numeric)

        opening_balance = _clean_numeric(opening_balance_val)
        opening_sign = -1 if statement_type == "credit" else 1

        if display_df["Balance"].isnull().all():
            net_change = display_df["Credit"] - display_df["Debit"]
            display_df["Balance"] = (opening_balance * opening_sign) + net_change.cumsum()
        else:
            display_df["Balance"] = display_df["Balance"].apply(_clean_numeric)

        total_credit = float(display_df["Credit"].sum())
        total_debit = float(display_df["Debit"].sum())
        net_flow = total_credit - total_debit
        ending_balance = float(display_df["Balance"].iloc[-1])

        # KPI Row
        st.space("small")
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Statement Type", statement_type.title(), f"{len(display_df)} txns", delta_color="off")
        k2.metric("Opening Balance", f"{opening_balance * opening_sign:,.2f}")
        k3.metric("Total Inflow", f"+{total_credit:,.2f}")
        k4.metric("Total Outflow", f"-{total_debit:,.2f}")
        k5.metric("Ending Balance", f"{ending_balance:,.2f}", f"{net_flow:+,.2f} net")

        st.space("small")
        tab_charts, tab_table, tab_pages = st.tabs([
            ":material/show_chart: Analytics & Trends",
            ":material/receipt_long: Transactions",
            f":material/preview: Pages ({len(st.session_state.bank_images)})",
        ])

        with tab_charts:
            try:
                plot_df = display_df.copy()
                plot_df["Date"] = pd.to_datetime(plot_df["Date"], errors="coerce")
                plot_df = plot_df.dropna(subset=["Date"])

                if not plot_df.empty:
                    plot_df["original_order"] = range(len(plot_df))
                    plot_df = plot_df.sort_values(["Date", "original_order"])

                    all_dates = pd.date_range(
                        start=plot_df["Date"].min(),
                        end=plot_df["Date"].max(),
                        freq="D",
                    )
                    daily_balance = plot_df.groupby("Date")["Balance"].last().reset_index()
                    merged_df = pd.merge(pd.DataFrame({"Date": all_dates}), daily_balance, on="Date", how="left")
                    merged_df["Balance"] = merged_df["Balance"].ffill()

                    fig_bal = px.area(
                        merged_df,
                        x="Date",
                        y="Balance",
                        title="Account Balance Trend (Daily End-of-Day)",
                        markers=True,
                        color_discrete_sequence=[BRAND_PALETTE[0]],
                    )
                    fig_bal.update_layout(
                        xaxis_title="Date",
                        yaxis_title="Balance",
                        hovermode="x unified",
                    )
                    apply_plotly_theme(fig_bal, height=380)
                    st.plotly_chart(fig_bal, width="stretch")

                    daily_flow = (
                        plot_df.groupby("Date")[["Credit", "Debit"]]
                        .sum()
                        .reset_index()
                        .melt(id_vars="Date", value_vars=["Credit", "Debit"], var_name="Type", value_name="Amount")
                    )
                    daily_flow = daily_flow[daily_flow["Amount"] > 0]
                    if not daily_flow.empty:
                        fig_flow = px.bar(
                            daily_flow,
                            x="Date",
                            y="Amount",
                            color="Type",
                            barmode="group",
                            title="Daily Inflow vs Outflow",
                            color_discrete_map={"Credit": "#059669", "Debit": "#DC2626"},
                        )
                        apply_plotly_theme(fig_flow, height=320)
                        st.plotly_chart(fig_flow, width="stretch")
                else:
                    render_empty_state("No valid dates", "Transactions did not contain parseable dates for plotting.")
            except Exception:
                st.warning("Could not generate chart for the extracted dates.")

        with tab_table:
            search_query = st.text_input(
                "Filter transactions",
                placeholder="Search by description (e.g., Salary, Grocery, Transfer)...",
                max_chars=120,
                label_visibility="collapsed",
            )
            filtered_view = display_df
            if search_query:
                mask = filtered_view["Transaction Description"].astype(str).str.contains(
                    re.escape(search_query), case=False, na=False
                )
                filtered_view = filtered_view[mask]

            st.dataframe(filtered_view, width="stretch", hide_index=True)

            # Neutralize spreadsheet formula prefixes before exporting untrusted AI text to CSV
            safe_csv = sanitize_spreadsheet_df(filtered_view).to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Transactions (CSV)",
                data=safe_csv,
                file_name="bank_statement_analysis.csv",
                mime="text/csv",
                icon=":material/download:",
                type="primary",
            )

        with tab_pages:
            for idx, img in enumerate(st.session_state.bank_images, start=1):
                st.image(img, caption=f"Page {idx}", width="stretch")
    else:
        if st.session_state.bank_images:
            with st.expander(
                f"Preview loaded statement ({len(st.session_state.bank_images)} page(s))",
                expanded=False,
            ):
                for idx, img in enumerate(st.session_state.bank_images, start=1):
                    st.image(img, caption=f"Page {idx}", width="stretch")

        render_empty_state(
            "Ready to extract transactions",
            "Click 'Analyze Statement' above to parse all pages into KPIs, charts, and a downloadable CSV.",
        )

    render_footer(
        left_text="AI extraction powered by Google Gemini · Uploaded statements are never cached to disk",
        source_label="Sample Generator",
        source_url="https://github.com/azzubair01/zubairhub/blob/main/generate_masked_pdf.py",
    )
