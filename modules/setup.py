import streamlit as st
from modules.styles import inject_global_styles


def initialise_page(
    page_title: str = "ZubairHub · Azzubair Azeman",
    page_icon: str = "🧭",
    layout: str = "wide",
    initial_sidebar_state: str = "expanded",
) -> None:
    """Configure Streamlit page metadata and inject the global design system."""
    st.set_page_config(
        page_title=page_title,
        page_icon=page_icon,
        layout=layout,
        initial_sidebar_state=initial_sidebar_state,
        menu_items={
            "Get Help": "https://github.com/azzubair01/zubairhub",
            "Report a bug": "https://github.com/azzubair01/zubairhub/issues",
            "About": (
                "**ZubairHub** — Personal data science, computer vision, "
                "and AI toolbox built by Azzubair Azeman with Streamlit."
            ),
        },
    )
    inject_global_styles()


def render_sidebar_profile() -> None:
    """Render a compact, theme-aware profile card in the sidebar."""
    st.sidebar.markdown(
        """
        <div class="zh-profile-card">
            <img
                src="https://avatars.githubusercontent.com/u/52235533?s=400&u=933b82feeb4ec3f9278f6b66cf02d9d5ad351a72&v=4"
                alt="Azzubair Azeman"
                class="zh-profile-avatar"
            />
            <div class="zh-profile-name">Azzubair Azeman</div>
            <div class="zh-profile-role">Data Scientist · AI &amp; Analytics</div>
            <div class="zh-profile-loc">Cheras, Selangor, Malaysia</div>
            <div class="zh-profile-links">
                <a class="zh-profile-link" href="https://github.com/azzubair01" target="_blank" rel="noopener noreferrer">GitHub</a>
                <a class="zh-profile-link" href="https://www.linkedin.com/in/azzubair-azeman-b96222142/" target="_blank" rel="noopener noreferrer">LinkedIn</a>
                <a class="zh-profile-link" href="mailto:azzubairazeman@gmail.com">Email</a>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def reset_session(soft: bool = False) -> None:
    if not soft:
        for key in list(st.session_state.keys()):
            del st.session_state[key]
    st.cache_data.clear()
    st.rerun()


def setup_session_state() -> None:
    if "tasklisting_sheet" not in st.session_state:
        st.session_state["tasklisting_sheet"] = None
