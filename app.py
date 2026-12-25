import streamlit as st
from modules.auth import render_auth_sidebar_controls, require_auth
from modules.setup import initialise_page, render_sidebar_profile
from modules.utils.generative_ai import (
    AVAILABLE_MODELS,
    DEFAULT_MODEL,
    get_effective_quota,
    initialise_quotas,
    is_api_key_configured,
    using_custom_api_key,
)

initialise_page(
    page_title="ZubairHub · Azzubair Azeman",
    page_icon="🧭",
    layout="wide",
)

# Enforce Google OIDC authentication + strict email allowlist before loading navigation or pages
authenticated_user = require_auth()

# Initialize Gemini session quotas and default model
initialise_quotas()
if "selected_model" not in st.session_state:
    st.session_state.selected_model = DEFAULT_MODEL


# Lazy page loaders keep initial boot fast by deferring heavy ML/CV imports
def render_intro():
    from modules.introduction import intro
    intro()


def render_generative_ai():
    from modules.artificial_intelligence import generative_ai
    generative_ai()


def render_bank_statement_parser():
    from modules.bank_parser import bank_statement_parser
    bank_statement_parser()


def render_detect_object():
    from modules.computer_vision import detect_object
    detect_object()


def render_extract_text():
    from modules.computer_vision import extract_text
    extract_text()


def render_parse_document():
    from modules.natural_language import parse_document
    parse_document()


def render_fuel_price():
    from modules.fuel_price import fuel_price
    fuel_price()


def render_weather_forecast():
    from modules.weather_forecast import weather_forecast
    weather_forecast()


def render_family_graph():
    from modules.social_graph import family_graph
    family_graph()


def render_transform_sap_data():
    from modules.personal import transform_sap_data
    transform_sap_data()


# Grouped multipage navigation with clean URL routes and Material icons
PAGES = {
    "Overview": [
        st.Page(
            render_intro,
            title="Introduction",
            icon=":material/home:",
            url_path="introduction",
            default=True,
        ),
    ],
    "AI & Vision": [
        st.Page(
            render_generative_ai,
            title="Generative AI",
            icon=":material/auto_awesome:",
            url_path="generative-ai",
        ),
        st.Page(
            render_bank_statement_parser,
            title="Bank Statement Parser",
            icon=":material/account_balance:",
            url_path="bank-statement-parser",
        ),
        st.Page(
            render_detect_object,
            title="Object Detection",
            icon=":material/center_focus_strong:",
            url_path="object-detection",
        ),
        st.Page(
            render_extract_text,
            title="Text Extraction (OCR)",
            icon=":material/document_scanner:",
            url_path="text-extraction",
        ),
        st.Page(
            render_parse_document,
            title="Document Parsing",
            icon=":material/description:",
            url_path="document-parsing",
        ),
    ],
    "Malaysia Open Data": [
        st.Page(
            render_fuel_price,
            title="Fuel Price Trends",
            icon=":material/local_gas_station:",
            url_path="fuel-price",
        ),
        st.Page(
            render_weather_forecast,
            title="Weather Forecast",
            icon=":material/partly_cloudy_day:",
            url_path="weather-forecast",
        ),
    ],
    "Tools & Graph": [
        st.Page(
            render_family_graph,
            title="Family Graph",
            icon=":material/hub:",
            url_path="family-graph",
        ),
        st.Page(
            render_transform_sap_data,
            title="SAP Data Transformer",
            icon=":material/table_chart:",
            url_path="sap-transformer",
        ),
    ],
}

# Expose page objects for direct quick-launch links from the Home page
st.session_state["zh_pages"] = {
    page.url_path: page
    for group in PAGES.values()
    for page in group
}

active_page = st.navigation(PAGES, position="sidebar", expanded=True)

# Sidebar profile card, auth controls & contextual AI model configuration
with st.sidebar:
    render_sidebar_profile()
    render_auth_sidebar_controls(authenticated_user)

    if active_page.url_path in {"generative-ai", "bank-statement-parser"}:
        st.divider()
        st.caption("GEMINI MODEL")
        model_names = list(AVAILABLE_MODELS.keys())
        current_id = st.session_state.get("selected_model", DEFAULT_MODEL)
        current_index = next(
            (i for i, k in enumerate(model_names) if AVAILABLE_MODELS[k] == current_id),
            0,
        )
        selected_display = st.selectbox(
            "Model",
            options=model_names,
            index=current_index,
            label_visibility="collapsed",
        )
        selected_model_id = AVAILABLE_MODELS[selected_display]
        st.session_state.selected_model = selected_model_id

        if using_custom_api_key():
            st.badge("Custom key active", icon=":material/key:", color="primary")
        elif is_api_key_configured():
            st.badge("API key ready", icon=":material/check_circle:", color="green")
        else:
            st.badge("API key missing", icon=":material/warning:", color="orange")

        remaining_rpd, total_rpd = get_effective_quota(selected_model_id)
        pct = (remaining_rpd / total_rpd) * 100 if total_rpd else 0.0
        st.metric(
            "Quota Left (RPD)" if not using_custom_api_key() else "Custom Key Quota",
            f"{remaining_rpd} / {total_rpd}" if not using_custom_api_key() else "Own key",
            f"{pct:.0f}% shared pool" if not using_custom_api_key() else "Session-only",
            delta_color="off",
        )

        with st.popover("Use your own API key", icon=":material/key:", width="stretch"):
            st.caption("Stored only in your current browser session — never written to disk or shared.")
            st.text_input(
                "Gemini API Key",
                type="password",
                key="user_gemini_api_key",
                placeholder="AIza...",
                help="Overrides the shared app key for this session only.",
            )

active_page.run()
