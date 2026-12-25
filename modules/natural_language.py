import os
from tempfile import NamedTemporaryFile

import pandas as pd
import streamlit as st
from streamlit_pdf_viewer import pdf_viewer

from modules.styles import render_empty_state, render_footer, render_page_header
from modules.utils.document_parser import PDFExtractor
from modules.utils.security import sanitize_filename, sanitize_spreadsheet_df

NLP_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nlp_data")


def parse_document() -> None:
    render_page_header(
        title="Document Parsing",
        subtitle=(
            "Preview PDF documents side-by-side with per-page text extraction "
            "and automatic structured table detection powered by PyMuPDF."
        ),
        tags=["PyMuPDF", "PDF Preview", "Table Extraction"],
    )

    file_path = None
    file_label = "document"
    is_temp = False

    with st.card(label="Document Source", icon=":material/description:", border=True):
        c1, c2 = st.columns([1.1, 2], gap="medium")

        with c1:
            option = st.segmented_control(
                "Input source",
                options=["Example", "Upload"],
                default="Example",
                selection_mode="single",
                key="pdf_input_segmented",
            )
            if not option:
                option = "Example"

        with c2:
            if option == "Upload":
                uploaded_file = st.file_uploader("Upload a PDF file", type=["pdf"])
                if uploaded_file is not None:
                    with NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
                        temp_file.write(uploaded_file.getbuffer())
                        file_path = temp_file.name
                    file_label = sanitize_filename(os.path.splitext(uploaded_file.name)[0], default="document")
                    is_temp = True
            else:
                example_docs = sorted(
                    f for f in os.listdir(NLP_DATA_DIR) if f.lower().endswith(".pdf")
                )
                selected_doc = st.selectbox("Select sample PDF", options=example_docs)
                file_path = os.path.join(NLP_DATA_DIR, selected_doc)
                file_label = sanitize_filename(os.path.splitext(selected_doc)[0], default="document")

    if not file_path:
        render_empty_state(
            "No PDF loaded",
            "Upload a PDF file above or select an example document to extract text and tables.",
        )
        render_footer(left_text="Engine: PyMuPDF + streamlit-pdf-viewer")
        return

    try:
        with open(file_path, "rb") as f:
            pdf_binary = f.read()

        with PDFExtractor(file_path) as pdf_extractor:
            num_pages = pdf_extractor.total_pages
            if num_pages < 1:
                st.warning("This PDF document contains 0 pages.")
                return

            page_col, stat_col = st.columns([1, 3], vertical_alignment="center")
            with page_col:
                page_num = st.selectbox(
                    "Page to inspect",
                    options=list(range(1, num_pages + 1)),
                    format_func=lambda p: f"Page {p} of {num_pages}",
                    key="pdf_page_selector",
                )

            extracted_text = pdf_extractor.extract_text(page_num).get("extracted_text") or ""
            extracted_tables = pdf_extractor.extract_all_tables(page_num)

            with stat_col:
                m1, m2, m3 = st.columns(3)
                m1.metric("Total Pages", str(num_pages))
                m2.metric("Page Characters", f"{len(extracted_text):,}")
                m3.metric("Tables Detected", str(len(extracted_tables)))

            st.space("small")

            view_col, output_col = st.columns([1.05, 1], gap="large")
            with view_col:
                with st.card(label=f"PDF Preview · Page {page_num}", icon=":material/picture_as_pdf:", border=True):
                    pdf_viewer(
                        input=pdf_binary,
                        width=680,
                        height=540,
                        pages_to_render=[page_num],
                    )

            with output_col:
                tab_text, tab_tables = st.tabs([
                    ":material/notes: Extracted Text",
                    f":material/table_chart: Tables ({len(extracted_tables)})",
                ])

                with tab_text:
                    if extracted_text.strip():
                        st.text_area(
                            "Page text",
                            value=extracted_text,
                            height=430,
                            label_visibility="collapsed",
                        )
                        st.download_button(
                            label=f"Download Page {page_num} Text (.txt)",
                            data=extracted_text.encode("utf-8"),
                            file_name=f"{file_label}_page{page_num}.txt",
                            mime="text/plain",
                            icon=":material/download:",
                            type="primary",
                            width="stretch",
                        )
                    else:
                        render_empty_state(
                            "No embedded text found",
                            "This page may be a scanned image — try the Text Extraction (OCR) tool instead.",
                        )

                with tab_tables:
                    if extracted_tables:
                        for idx, raw_table in enumerate(extracted_tables, start=1):
                            if not raw_table:
                                continue
                            if len(raw_table) > 1 and all(
                                cell is not None and str(cell).strip() for cell in raw_table[0]
                            ):
                                cols = [str(c).strip() for c in raw_table[0]]
                                seen: dict[str, int] = {}
                                unique_cols = []
                                for c in cols:
                                    seen[c] = seen.get(c, 0) + 1
                                    unique_cols.append(f"{c}_{seen[c]}" if seen[c] > 1 else c)
                                table_df = pd.DataFrame(raw_table[1:], columns=unique_cols)
                            else:
                                table_df = pd.DataFrame(raw_table)

                            st.caption(f"Table {idx} · {len(table_df)} rows × {len(table_df.columns)} columns")
                            st.dataframe(table_df, width="stretch", hide_index=True)
                            safe_csv = sanitize_spreadsheet_df(table_df).to_csv(index=False).encode("utf-8")
                            st.download_button(
                                label=f"Download Table {idx} (CSV)",
                                data=safe_csv,
                                file_name=f"{file_label}_page{page_num}_table{idx}.csv",
                                mime="text/csv",
                                icon=":material/download:",
                                key=f"dl_table_{page_num}_{idx}",
                            )
                    else:
                        render_empty_state(
                            f"No tables on page {page_num}",
                            "Try selecting another page or uploading a PDF containing structured tables.",
                        )

    except Exception:
        st.error("Could not open or parse this PDF file. Please verify it is a valid, unencrypted PDF.")
    finally:
        if is_temp and file_path and os.path.exists(file_path):
            try:
                os.unlink(file_path)
            except OSError:
                pass

    render_footer(
        left_text="Engine: PyMuPDF 2.x + streamlit-pdf-viewer",
        source_label="PyMuPDF Docs",
        source_url="https://pymupdf.readthedocs.io/",
    )
