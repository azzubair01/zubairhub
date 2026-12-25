import json
import os
from io import BytesIO
from tempfile import NamedTemporaryFile

import pandas as pd
import streamlit as st
from PIL import Image

from modules.styles import render_empty_state, render_footer, render_page_header
from modules.utils.security import safe_load_image, sanitize_filename
from modules.utils.text_recognition import (
    CONFIG_MAP,
    OCRExtractor,
    is_tesseract_available,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OD_DATA_DIR = os.path.join(BASE_DIR, "od_data")
OCR_DATA_DIR = os.path.join(BASE_DIR, "ocr_data")


@st.cache_resource
def get_object_detector():
    from modules.utils.object_detection import DetrObjectDetection

    return DetrObjectDetection()


def detect_object() -> None:
    render_page_header(
        title="Object Detection",
        subtitle=(
            "Detect and label everyday objects in photos using Facebook's pretrained "
            "DETR ResNet-50 vision transformer with adjustable confidence thresholds."
        ),
        tags=["PyTorch", "DETR ResNet-50", "COCO 91 Classes"],
    )

    with st.card(label="Image & Detection Settings", icon=":material/tune:", border=True):
        c1, c2, c3 = st.columns([1.2, 1.8, 1.3], gap="medium")

        with c1:
            option = st.segmented_control(
                "Image source",
                options=["Example", "Upload"],
                default="Example",
                selection_mode="single",
            )
            if not option:
                option = "Example"

        uploaded_file = None
        image_label = "image"

        with c2:
            if option == "Upload":
                uploaded_file = st.file_uploader(
                    "Upload an image",
                    type=["jpg", "jpeg", "png", "webp"],
                )
                if uploaded_file is not None:
                    image_label = sanitize_filename(os.path.splitext(uploaded_file.name)[0], default="image")
            else:
                example_images = sorted(
                    f
                    for f in os.listdir(OD_DATA_DIR)
                    if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
                )
                selected_image = st.selectbox("Select sample image", options=example_images)
                uploaded_file = os.path.join(OD_DATA_DIR, selected_image)
                image_label = sanitize_filename(os.path.splitext(selected_image)[0], default="image")

        with c3:
            threshold = st.slider(
                "Confidence threshold",
                min_value=0.50,
                max_value=0.98,
                value=0.85,
                step=0.02,
                help="Only detections with confidence above this score are displayed.",
            )

    if uploaded_file is None:
        render_empty_state(
            "No image selected",
            "Upload a JPG/PNG image above or switch to Example mode to test DETR object detection.",
        )
        render_footer(left_text="Model: facebook/detr-resnet-50 (Hugging Face Transformers)")
        return

    try:
        img = safe_load_image(uploaded_file, max_dim=2048)
    except Exception:
        st.error("Could not decode the selected image. Please upload a valid JPG, PNG, or WEBP file.")
        return

    with st.status("Running DETR ResNet-50 object detection...", expanded=False) as status:
        detector = get_object_detector()
        labeled_image, detections = detector.detect_objects(img, threshold=threshold)
        status.update(
            label=f"Detected {len(detections)} object(s) above {threshold:.0%} confidence",
            state="complete",
        )

    # Metrics Strip
    unique_classes = len({d["label"] for d in detections}) if detections else 0
    avg_conf = (
        sum(d["confidence"] for d in detections) / len(detections)
        if detections
        else 0.0
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Objects Found", str(len(detections)))
    m2.metric("Unique Classes", str(unique_classes))
    m3.metric("Avg Confidence", f"{avg_conf:.1%}" if detections else "—")
    m4.metric("Image Size", f"{img.width} × {img.height}px")

    st.space("small")

    if detections:
        tab_compare, tab_annotated, tab_data = st.tabs([
            ":material/compare: Side-by-Side",
            ":material/image: Annotated Full View",
            ":material/list_alt: Detection Breakdown",
        ])

        with tab_compare:
            left_col, right_col = st.columns(2, gap="medium")
            with left_col:
                st.caption("Original")
                st.image(img, width="stretch")
            with right_col:
                st.caption(f"Annotated ({len(detections)} detections)")
                st.image(labeled_image, width="stretch")

        with tab_annotated:
            st.image(labeled_image, width="stretch")

        with tab_data:
            det_df = pd.DataFrame(detections)
            det_df["confidence_pct"] = (det_df["confidence"] * 100).round(1)
            det_df["box_str"] = det_df["box"].apply(lambda b: f"[{b[0]}, {b[1]}, {b[2]}, {b[3]}]")

            counts_df = (
                det_df.groupby("label", as_index=False)
                .agg(Count=("label", "count"), Top_Confidence=("confidence_pct", "max"))
                .sort_values("Count", ascending=False)
            )
            c_left, c_right = st.columns([1, 1.6], gap="large")
            with c_left:
                st.markdown("**Class Summary**")
                st.dataframe(
                    counts_df,
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "label": "Class",
                        "Top_Confidence": st.column_config.NumberColumn("Peak %", format="%.1f%%"),
                    },
                )
            with c_right:
                st.markdown("**All Detections**")
                st.dataframe(
                    det_df[["label", "confidence_pct", "box_str"]],
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "label": "Class",
                        "confidence_pct": st.column_config.ProgressColumn(
                            "Confidence",
                            format="%.1f%%",
                            min_value=0,
                            max_value=100,
                        ),
                        "box_str": "Bounding Box [x1, y1, x2, y2]",
                    },
                )

        # Downloads
        buf = BytesIO()
        labeled_image.save(buf, format="PNG")
        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                label="Download Annotated PNG",
                data=buf.getvalue(),
                file_name=f"{image_label}_detections.png",
                mime="image/png",
                type="primary",
                icon=":material/download:",
                width="stretch",
            )
        with dl2:
            st.download_button(
                label="Download Predictions JSON",
                data=json.dumps(detections, indent=2).encode("utf-8"),
                file_name=f"{image_label}_detections.json",
                mime="application/json",
                icon=":material/data_object:",
                width="stretch",
            )
    else:
        st.image(img, caption="Original image", width="stretch")
        st.warning(
            f"No objects detected above {threshold:.0%} confidence. "
            "Try lowering the confidence threshold slider."
        )

    render_footer(
        left_text="Model: facebook/detr-resnet-50",
        source_label="Hugging Face Model Card",
        source_url="https://huggingface.co/facebook/detr-resnet-50",
    )


def extract_text() -> None:
    render_page_header(
        title="Text Extraction (OCR)",
        subtitle=(
            "Extract copyable text from screenshots, receipts, and scanned images "
            "using OpenCV Otsu thresholding and Tesseract OCR."
        ),
        tags=["Tesseract OCR", "OpenCV Preprocessing", "Multi-Language"],
    )

    if not is_tesseract_available():
        st.warning(
            "**Tesseract OCR binary was not found on PATH.** On Streamlit Community Cloud, "
            "it is installed automatically via `packages.txt`. Locally, install `tesseract-ocr` to run OCR.",
            icon=":material/warning:",
        )

    with st.card(label="OCR Configuration", icon=":material/settings:", border=True):
        col1, col2, col3 = st.columns([1.2, 1.5, 1.3], gap="medium")

        with col1:
            image_option = st.segmented_control(
                "Image source",
                options=["Example", "Upload"],
                default="Example",
                selection_mode="single",
                key="ocr_source_segmented",
            )
            if not image_option:
                image_option = "Example"

        with col2:
            config_options = list(CONFIG_MAP.keys())
            config_option = st.selectbox(
                "Page Segmentation Mode (PSM)",
                options=config_options,
                index=1,
            )

        with col3:
            lang_options = ["eng", "msa", "ara"]
            selected_langs = st.pills(
                "Languages",
                options=lang_options,
                default=["eng"],
                selection_mode="multi",
                format_func=lambda x: {"eng": "English", "msa": "Malay", "ara": "Arabic"}[x],
            )
            lang_str = "+".join(selected_langs) if selected_langs else "eng"

        uploaded_file = None
        if image_option == "Upload":
            uploaded_file = st.file_uploader(
                "Upload an image to scan",
                type=["jpg", "jpeg", "png", "webp"],
                key="ocr_file_uploader",
            )
        else:
            example_images = sorted(
                f
                for f in os.listdir(OCR_DATA_DIR)
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
            )
            selected_image = st.selectbox(
                "Select sample scan",
                options=example_images,
                key="ocr_example_select",
            )
            uploaded_file = os.path.join(OCR_DATA_DIR, selected_image)

    if uploaded_file is None:
        render_empty_state(
            "Waiting for an image",
            "Upload a screenshot or photo above, or switch to Example mode to test OCR.",
        )
        render_footer(left_text="Engine: Tesseract OCR + OpenCV Otsu Binarization")
        return

    ocr = OCRExtractor(lang=lang_str)
    temp_file_path = None
    text = ""
    img = None

    try:
        if image_option == "Upload":
            img = safe_load_image(uploaded_file, max_dim=2048)
            with NamedTemporaryFile(delete=False, suffix=".png") as temp_file:
                img.save(temp_file, format="PNG")
                temp_file_path = temp_file.name
            target_path = temp_file_path
        else:
            target_path = uploaded_file
            img = safe_load_image(target_path, max_dim=2048)

        if is_tesseract_available():
            with st.spinner("Running Tesseract OCR..."):
                text = ocr.extract_text(target_path, config_option).strip()
        else:
            text = ""
    except Exception:
        st.error("Could not process this image for OCR. Please upload a valid JPG, PNG, or WEBP file.")
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except OSError:
                pass

    if img is not None:
        words = len(text.split()) if text else 0
        chars = len(text)
        lines = len([ln for ln in text.splitlines() if ln.strip()]) if text else 0

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Words Detected", f"{words:,}")
        m2.metric("Characters", f"{chars:,}")
        m3.metric("Text Lines", f"{lines:,}")
        m4.metric("Languages", lang_str.upper())

        st.space("small")
        left_col, right_col = st.columns([1, 1.15], gap="large")
        with left_col:
            with st.card(label="Source Image", icon=":material/image:", border=True):
                st.image(img, width="stretch")

        with right_col:
            with st.card(label="Extracted Text", icon=":material/subject:", border=True):
                if text:
                    st.code(text, language=None)
                    st.download_button(
                        label="Download as TXT",
                        data=text.encode("utf-8"),
                        file_name="extracted_text.txt",
                        mime="text/plain",
                        type="primary",
                        icon=":material/download:",
                        width="stretch",
                    )
                elif is_tesseract_available():
                    render_empty_state(
                        "No text detected",
                        "Try switching the Page Segmentation Mode (PSM) or adding another language.",
                    )
                else:
                    render_empty_state(
                        "Tesseract unavailable locally",
                        "Install tesseract-ocr locally or deploy on Streamlit Cloud (packages.txt included).",
                    )

    render_footer(
        left_text="Engine: Tesseract OCR + OpenCV",
        source_label="Tesseract Docs",
        source_url="https://github.com/tesseract-ocr/tesseract",
    )
