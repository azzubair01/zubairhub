import html
import streamlit as st
from modules.styles import render_footer, render_page_header


TOOLBOX_ITEMS = [
    {
        "url_path": "generative-ai",
        "title": "Generative AI",
        "icon": ":material/auto_awesome:",
        "caption": "Gemini chat & RACE prompt builder",
        "desc": "Chat with Google Gemini using text or images, or craft structured prompts with the RACE framework.",
    },
    {
        "url_path": "bank-statement-parser",
        "title": "Bank Statement Parser",
        "icon": ":material/account_balance:",
        "caption": "AI extraction & balance trends",
        "desc": "Upload a PDF/image statement or try the masked sample to extract transactions, KPIs, and daily trends.",
    },
    {
        "url_path": "fuel-price",
        "title": "Fuel Price Trends",
        "icon": ":material/local_gas_station:",
        "caption": "DOSM open data & policy overlay",
        "desc": "Track Malaysian RON95, RON97, and Diesel history overlaid with domestic policy shifts and oil shocks.",
    },
    {
        "url_path": "weather-forecast",
        "title": "Weather Forecast",
        "icon": ":material/partly_cloudy_day:",
        "caption": "Live 7-day district forecasts",
        "desc": "Browse real-time temperature ranges and daily weather conditions across 160+ districts from data.gov.my.",
    },
    {
        "url_path": "object-detection",
        "title": "Object Detection",
        "icon": ":material/center_focus_strong:",
        "caption": "DETR ResNet-50 bounding boxes",
        "desc": "Detect and label objects with adjustable confidence thresholds, detection metrics, and PNG downloads.",
    },
    {
        "url_path": "document-parsing",
        "title": "Document & OCR Tools",
        "icon": ":material/description:",
        "caption": "PDF tables & Tesseract OCR",
        "desc": "Inspect PDF pages with live previews, extract structured tables, or run multi-language OCR on scans.",
    },
]

EXPERIENCE_ITEMS = [
    {
        "period": "Sept 2022 – Present",
        "role": "Data Scientist II",
        "company": "Asia Digital Engineering Sdn Bhd",
        "color": "#0F766E",
        "highlights": [
            "Enable digital innovation initiatives to enhance operational efficiency across AirAsia engineering departments.",
            "Develop and optimize scalable ETL data pipelines for reliable analytics and downstream automation.",
            "Conduct advanced data analysis to surface actionable insights for aviation engineering operations.",
            "Integrate AI-driven automation to streamline workflows and accelerate aviation digitalization.",
        ],
    },
    {
        "period": "July 2020 – Sept 2022",
        "role": "Junior Data Scientist",
        "company": "DataMicron Systems Sdn Bhd",
        "color": "#2563EB",
        "highlights": [
            "Delivered Big Data consulting and proof-of-concept (POC) projects to drive business intelligence adoption.",
            "Engineered data transformation workflows using EzData and Python for scalable analytics.",
            "Built and deployed predictive analytics models for demand forecasting and trend analysis.",
            "Designed interactive Business Intelligence dashboards for real-time operational visibility.",
        ],
    },
]

SKILLS = [
    ("Data Visualization (Looker Studio & Plotly)", 85),
    ("Python & SQL", 80),
    ("Data Orchestration (Apache Airflow)", 60),
    ("Machine Learning & AI (Vertex AI & GenAI)", 55),
    ("Big Data (MongoDB & Google BigQuery)", 50),
]


def intro() -> None:
    render_page_header(
        title="Welcome to ZubairHub",
        subtitle=(
            "Azzubair Azeman's interactive portfolio and digital toolbox — explore live data science, "
            "computer vision, Malaysian open data, and generative AI experiments right in your browser."
        ),
        tags=["Data Science", "Computer Vision", "Generative AI", "Malaysia Open Data"],
    )

    # Top quick-glance metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Interactive Tools", "9", "Ready to run", delta_color="off")
    m2.metric("Experience", "6+ yrs", "Data & AI", delta_color="off")
    m3.metric("Open Data APIs", "2", "DOSM Live", delta_color="off")
    m4.metric("Runtime", "Python 3.14", "Streamlit 1.69", delta_color="off")

    st.space("small")

    # Quick-Launch Toolbox Grid
    st.subheader("Explore the Toolbox")
    st.caption("Jump straight into any tool below or browse all sections from the sidebar.")

    pages = st.session_state.get("zh_pages", {})
    for row_start in range(0, len(TOOLBOX_ITEMS), 3):
        cols = st.columns(3, gap="medium")
        for col, item in zip(cols, TOOLBOX_ITEMS[row_start : row_start + 3]):
            with col:
                with st.card(
                    label=item["title"],
                    icon=item["icon"],
                    caption=item["caption"],
                    border=True,
                ):
                    st.write(item["desc"])
                    target_page = pages.get(item["url_path"])
                    if target_page is not None:
                        st.page_link(
                            target_page,
                            label="Open tool",
                            icon=":material/arrow_forward:",
                        )

    st.space("medium")

    # About & Skills two-column layout
    col_about, col_skills = st.columns([1.25, 1], gap="large")

    with col_about:
        with st.card(
            label="About Me",
            icon=":material/person:",
            caption="Background & engineering philosophy",
            border=True,
        ):
            st.markdown(
                """
                - **Data Scientist** specializing in analytics, machine learning, and process automation.
                - Focused on building **end-to-end data pipelines** and practical AI workflows that improve operational efficiency.
                - Strong advocate for continuous learning and an **experiment-driven approach** to solving real-world problems.
                - Passionate about translating complex datasets into clear, interactive visual narratives.
                """
            )

    with col_skills:
        with st.card(
            label="Technical Skills",
            icon=":material/code:",
            caption="Core toolkit & focus areas",
            border=True,
        ):
            bars_html = []
            for skill_name, level in SKILLS:
                bars_html.append(
                    f"""
                    <div class="zh-skill-row">
                        <div class="zh-skill-header">
                            <span>{html.escape(skill_name)}</span>
                            <span class="zh-skill-pct">{level}%</span>
                        </div>
                        <div class="zh-skill-track">
                            <div class="zh-skill-fill" style="width: {level}%;"></div>
                        </div>
                    </div>
                    """
                )
            st.markdown("".join(bars_html), unsafe_allow_html=True)

    st.space("medium")

    # Career Experience Timeline
    st.subheader("Work Experience")
    for exp in EXPERIENCE_ITEMS:
        bullets = "".join(f"<li>{html.escape(h)}</li>" for h in exp["highlights"])
        st.markdown(
            f"""
            <div class="zh-timeline-item" style="border-left-color: {exp['color']};">
                <div class="zh-timeline-meta">
                    <span class="zh-timeline-badge" style="background: {exp['color']};">{html.escape(exp['period'])}</span>
                    <strong>{html.escape(exp['role'])}</strong>
                    <span>· {html.escape(exp['company'])}</span>
                </div>
                <ul style="margin: 0.45rem 0 0.15rem 1.15rem; padding: 0; line-height: 1.55; font-size: 0.91rem;">
                    {bullets}
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_footer(
        left_text="© 2026 Muhammad Azzubair Azeman · Built with Streamlit",
        source_label="GitHub Repository",
        source_url="https://github.com/azzubair01/zubairhub",
    )
