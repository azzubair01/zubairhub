import html
import streamlit as st

BRAND_PALETTE = [
    "#0F766E",  # Teal
    "#2563EB",  # Blue
    "#D97706",  # Amber
    "#DC2626",  # Crimson
    "#059669",  # Emerald
    "#4F46E5",  # Indigo
]


def _is_dark_theme() -> bool:
    """Safely detect whether the active Streamlit theme is dark."""
    try:
        return getattr(st.context.theme, "type", "light") == "dark"
    except Exception:
        return False


def inject_global_styles() -> None:
    """Inject modern CSS transitions, entrance animations, and theme-aware polish."""
    is_dark = _is_dark_theme()

    if is_dark:
        tokens = {
            "primary": "#14B8A6",
            "primary_soft": "rgba(20, 184, 166, 0.14)",
            "primary_hover": "rgba(20, 184, 166, 0.24)",
            "primary_border": "rgba(45, 212, 191, 0.32)",
            "bg": "#0B1120",
            "surface": "#111827",
            "card_bg": "#111827",
            "text": "#F1F5F9",
            "muted": "#94A3B8",
            "border": "#1E293B",
            "border_strong": "#334155",
            "track": "#1E293B",
            "link_bg": "rgba(148, 163, 184, 0.12)",
            "shadow_sm": "0 1px 2px rgba(0, 0, 0, 0.25)",
            "shadow_md": "0 6px 18px -4px rgba(0, 0, 0, 0.4)",
            "shadow_hover": "0 12px 26px -6px rgba(0, 0, 0, 0.5)",
        }
    else:
        tokens = {
            "primary": "#0F766E",
            "primary_soft": "rgba(15, 118, 110, 0.09)",
            "primary_hover": "rgba(15, 118, 110, 0.16)",
            "primary_border": "rgba(15, 118, 110, 0.22)",
            "bg": "#FFFFFF",
            "surface": "#F8FAFC",
            "card_bg": "#FFFFFF",
            "text": "#0F172A",
            "muted": "#475569",
            "border": "#E2E8F0",
            "border_strong": "#CBD5E1",
            "track": "#E2E8F0",
            "link_bg": "#F1F5F9",
            "shadow_sm": "0 1px 2px rgba(15, 23, 42, 0.05), 0 1px 3px rgba(15, 23, 42, 0.04)",
            "shadow_md": "0 6px 18px -4px rgba(15, 23, 42, 0.08), 0 2px 6px -2px rgba(15, 23, 42, 0.04)",
            "shadow_hover": "0 12px 26px -6px rgba(15, 23, 42, 0.12), 0 4px 10px -4px rgba(15, 23, 42, 0.05)",
        }

    st.markdown(
        f"""
        <style>
        /* =========================================================
           ZubairHub Motion & Design Token Layer (Streamlit 1.69+)
           ========================================================= */
        :root {{
            --zh-primary: {tokens['primary']};
            --zh-primary-soft: {tokens['primary_soft']};
            --zh-primary-hover: {tokens['primary_hover']};
            --zh-primary-border: {tokens['primary_border']};
            --zh-bg: {tokens['bg']};
            --zh-surface: {tokens['surface']};
            --zh-card-bg: {tokens['card_bg']};
            --zh-text: {tokens['text']};
            --zh-muted: {tokens['muted']};
            --zh-border: {tokens['border']};
            --zh-border-strong: {tokens['border_strong']};
            --zh-track: {tokens['track']};
            --zh-link-bg: {tokens['link_bg']};
            --zh-ease: cubic-bezier(0.22, 1, 0.36, 1);
            --zh-fast: 160ms;
            --zh-med: 280ms;
            --zh-slow: 420ms;
            --zh-shadow-sm: {tokens['shadow_sm']};
            --zh-shadow-md: {tokens['shadow_md']};
            --zh-shadow-hover: {tokens['shadow_hover']};
        }}

        /* --- Keyframe Animations --- */
        @keyframes zhFadeUp {{
            from {{
                opacity: 0;
                transform: translateY(10px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        @keyframes zhFadeIn {{
            from {{ opacity: 0; }}
            to {{ opacity: 1; }}
        }}

        @keyframes zhBarGrow {{
            from {{
                transform: scaleX(0);
                transform-origin: left;
            }}
            to {{
                transform: scaleX(1);
                transform-origin: left;
            }}
        }}

        /* Smooth page transition when switching routes */
        [data-testid="stMainBlockContainer"] {{
            animation: zhFadeUp var(--zh-slow) var(--zh-ease) both;
        }}

        /* Heading typography polish */
        h1, h2, h3 {{
            letter-spacing: -0.025em !important;
        }}

        /* --- Page Header Component --- */
        .zh-page-header {{
            padding: 0.25rem 0 1.2rem 0;
            margin-bottom: 1.25rem;
            border-bottom: 1px solid var(--zh-border);
            animation: zhFadeUp 340ms var(--zh-ease) both;
        }}
        .zh-page-header-top {{
            display: flex;
            align-items: center;
            gap: 0.65rem;
            flex-wrap: wrap;
        }}
        .zh-page-title {{
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-size: clamp(1.65rem, 2.5vw, 2.15rem);
            font-weight: 800;
            letter-spacing: -0.03em;
            line-height: 1.15;
            margin: 0;
            color: var(--zh-text);
        }}
        .zh-page-subtitle {{
            margin: 0.45rem 0 0 0;
            font-size: 0.97rem;
            line-height: 1.55;
            color: var(--zh-muted);
            max-width: 74ch;
        }}
        .zh-tag-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-top: 0.8rem;
        }}
        .zh-tag {{
            display: inline-flex;
            align-items: center;
            gap: 0.3rem;
            padding: 0.2rem 0.68rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: 0.01em;
            background: var(--zh-primary-soft);
            color: var(--zh-primary);
            border: 1px solid var(--zh-primary-border);
            transition: background var(--zh-fast) var(--zh-ease), transform var(--zh-fast) var(--zh-ease);
        }}
        .zh-tag:hover {{
            background: var(--zh-primary-hover);
            transform: translateY(-1px);
        }}

        /* --- Tactile Button Transitions --- */
        [data-testid="stButton"] button,
        [data-testid="stDownloadButton"] button,
        [data-testid="stFormSubmitButton"] button,
        [data-testid="stLinkButton"] a {{
            transition:
                transform var(--zh-fast) var(--zh-ease),
                box-shadow var(--zh-fast) var(--zh-ease),
                border-color var(--zh-fast) var(--zh-ease),
                background-color var(--zh-fast) var(--zh-ease) !important;
        }}
        [data-testid="stButton"] button:hover:not(:disabled),
        [data-testid="stDownloadButton"] button:hover:not(:disabled),
        [data-testid="stFormSubmitButton"] button:hover:not(:disabled),
        [data-testid="stLinkButton"] a:hover {{
            transform: translateY(-1.5px);
            box-shadow: var(--zh-shadow-md);
        }}
        [data-testid="stButton"] button:active:not(:disabled),
        [data-testid="stDownloadButton"] button:active:not(:disabled),
        [data-testid="stFormSubmitButton"] button:active:not(:disabled) {{
            transform: translateY(0) scale(0.985);
            box-shadow: var(--zh-shadow-sm);
        }}

        /* --- Metric Cards & Bordered Containers --- */
        [data-testid="stMetric"] {{
            background: var(--zh-surface);
            border: 1px solid var(--zh-border);
            border-radius: 0.75rem;
            padding: 0.9rem 1.05rem;
            box-shadow: var(--zh-shadow-sm);
            transition:
                transform var(--zh-med) var(--zh-ease),
                box-shadow var(--zh-med) var(--zh-ease),
                border-color var(--zh-med) var(--zh-ease);
            animation: zhFadeUp 360ms var(--zh-ease) both;
        }}
        [data-testid="stMetric"]:hover {{
            transform: translateY(-2px);
            box-shadow: var(--zh-shadow-hover);
            border-color: var(--zh-primary-border);
        }}

        /* Smooth hover elevation on Streamlit bordered containers / cards */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            transition:
                transform var(--zh-med) var(--zh-ease),
                box-shadow var(--zh-med) var(--zh-ease),
                border-color var(--zh-med) var(--zh-ease);
        }}

        /* --- Sidebar Navigation Polish --- */
        [data-testid="stSidebarNavLink"] {{
            border-radius: 0.5rem !important;
            transition:
                background-color var(--zh-fast) var(--zh-ease),
                transform var(--zh-fast) var(--zh-ease),
                color var(--zh-fast) var(--zh-ease) !important;
        }}
        [data-testid="stSidebarNavLink"]:hover {{
            transform: translateX(3px);
        }}

        /* --- File Uploader Dropzone Hover --- */
        [data-testid="stFileUploaderDropzone"] {{
            transition:
                border-color var(--zh-med) var(--zh-ease),
                background-color var(--zh-med) var(--zh-ease),
                box-shadow var(--zh-med) var(--zh-ease) !important;
        }}
        [data-testid="stFileUploaderDropzone"]:hover {{
            border-color: var(--zh-primary) !important;
            box-shadow: var(--zh-shadow-sm);
        }}

        /* --- Expander & Tab Transitions --- */
        [data-testid="stExpander"] {{
            border-radius: 0.75rem !important;
            overflow: hidden;
            transition: border-color var(--zh-fast) var(--zh-ease), box-shadow var(--zh-fast) var(--zh-ease);
        }}
        [data-testid="stExpander"]:hover {{
            border-color: var(--zh-primary-border);
        }}

        [data-testid="stTabs"] button[role="tab"] {{
            transition: color var(--zh-fast) var(--zh-ease), background-color var(--zh-fast) var(--zh-ease) !important;
        }}

        /* --- Sidebar Profile Card (Theme-Aware) --- */
        .zh-profile-card {{
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            padding: 1.05rem 0.9rem;
            border-radius: 0.85rem;
            background: var(--zh-card-bg);
            border: 1px solid var(--zh-border);
            box-shadow: var(--zh-shadow-sm);
            transition:
                transform var(--zh-med) var(--zh-ease),
                box-shadow var(--zh-med) var(--zh-ease),
                border-color var(--zh-med) var(--zh-ease);
            animation: zhFadeIn 400ms var(--zh-ease) both;
        }}
        .zh-profile-card:hover {{
            transform: translateY(-2px);
            box-shadow: var(--zh-shadow-md);
            border-color: var(--zh-primary-border);
        }}
        .zh-profile-avatar {{
            width: 72px;
            height: 72px;
            border-radius: 50%;
            object-fit: cover;
            border: 2.5px solid var(--zh-primary-border);
            padding: 2px;
            margin-bottom: 0.65rem;
            transition: transform var(--zh-med) var(--zh-ease), border-color var(--zh-med) var(--zh-ease);
        }}
        .zh-profile-card:hover .zh-profile-avatar {{
            transform: scale(1.04);
            border-color: var(--zh-primary);
        }}
        .zh-profile-name {{
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-size: 0.98rem;
            font-weight: 700;
            color: var(--zh-text);
            letter-spacing: -0.015em;
            line-height: 1.25;
        }}
        .zh-profile-role {{
            font-size: 0.8rem;
            font-weight: 600;
            color: var(--zh-primary);
            margin-top: 0.15rem;
        }}
        .zh-profile-loc {{
            font-size: 0.77rem;
            color: var(--zh-muted);
            margin-top: 0.25rem;
        }}
        .zh-profile-links {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.45rem;
            margin-top: 0.7rem;
            flex-wrap: wrap;
        }}
        .zh-profile-link {{
            display: inline-flex;
            align-items: center;
            padding: 0.24rem 0.62rem;
            border-radius: 0.45rem;
            font-size: 0.75rem;
            font-weight: 600;
            text-decoration: none !important;
            color: var(--zh-text) !important;
            background: var(--zh-link-bg);
            border: 1px solid var(--zh-border);
            transition:
                background var(--zh-fast) var(--zh-ease),
                color var(--zh-fast) var(--zh-ease),
                border-color var(--zh-fast) var(--zh-ease),
                transform var(--zh-fast) var(--zh-ease);
        }}
        .zh-profile-link:hover {{
            background: var(--zh-primary);
            color: #FFFFFF !important;
            border-color: var(--zh-primary);
            transform: translateY(-1px);
        }}

        /* --- Animated Skill Bars --- */
        .zh-skill-row {{
            margin-bottom: 0.9rem;
        }}
        .zh-skill-row:last-child {{
            margin-bottom: 0.15rem;
        }}
        .zh-skill-header {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            font-size: 0.88rem;
            font-weight: 600;
            color: var(--zh-text);
            margin-bottom: 0.38rem;
        }}
        .zh-skill-pct {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.78rem;
            color: var(--zh-primary);
            font-weight: 600;
        }}
        .zh-skill-track {{
            width: 100%;
            height: 8px;
            border-radius: 999px;
            background: var(--zh-track);
            overflow: hidden;
        }}
        .zh-skill-fill {{
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, var(--zh-primary) 0%, #14B8A6 100%);
            animation: zhBarGrow 720ms var(--zh-ease) both;
        }}

        /* --- Timeline Cards (Experience & Historical Events) --- */
        .zh-timeline-item {{
            padding: 0.95rem 1.1rem;
            margin-bottom: 0.75rem;
            border-radius: 0.65rem;
            background: var(--zh-surface);
            border: 1px solid var(--zh-border);
            border-left-width: 3.5px;
            transition:
                transform var(--zh-fast) var(--zh-ease),
                box-shadow var(--zh-fast) var(--zh-ease);
            animation: zhFadeUp 340ms var(--zh-ease) both;
        }}
        .zh-timeline-item:hover {{
            transform: translateX(3px);
            box-shadow: var(--zh-shadow-sm);
        }}
        .zh-timeline-meta {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            flex-wrap: wrap;
            font-size: 0.85rem;
            color: var(--zh-text);
            margin-bottom: 0.3rem;
        }}
        .zh-timeline-date {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.78rem;
            font-weight: 600;
            color: var(--zh-muted);
        }}
        .zh-timeline-badge {{
            display: inline-block;
            color: #FFFFFF;
            padding: 0.12rem 0.52rem;
            border-radius: 999px;
            font-size: 0.73rem;
            font-weight: 600;
        }}
        .zh-timeline-desc {{
            margin: 0.25rem 0 0 0;
            font-size: 0.89rem;
            line-height: 1.5;
            color: var(--zh-muted);
        }}

        /* --- Weather Hero Banner --- */
        .zh-weather-hero {{
            position: relative;
            width: 100%;
            height: 200px;
            border-radius: 0.85rem;
            overflow: hidden;
            margin-bottom: 1.15rem;
            box-shadow: var(--zh-shadow-md);
            animation: zhFadeUp 360ms var(--zh-ease) both;
        }}
        .zh-weather-hero img {{
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
            transition: transform 600ms var(--zh-ease);
        }}
        .zh-weather-hero:hover img {{
            transform: scale(1.03);
        }}
        .zh-weather-overlay {{
            position: absolute;
            inset: 0;
            background: linear-gradient(
                to top,
                rgba(15, 23, 42, 0.84) 0%,
                rgba(15, 23, 42, 0.38) 55%,
                rgba(15, 23, 42, 0.12) 100%
            );
            display: flex;
            flex-direction: column;
            justify-content: flex-end;
            padding: 1.25rem 1.5rem;
            color: #FFFFFF;
        }}
        .zh-weather-city {{
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-size: 1.55rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.15;
        }}
        .zh-weather-summary {{
            font-size: 0.95rem;
            opacity: 0.92;
            margin-top: 0.25rem;
        }}

        /* --- Empty State Card --- */
        .zh-empty-state {{
            text-align: center;
            padding: 2.15rem 1.5rem;
            border-radius: 0.85rem;
            border: 1.5px dashed var(--zh-border-strong);
            background: var(--zh-surface);
            color: var(--zh-muted);
            margin: 1rem 0;
            animation: zhFadeIn 320ms var(--zh-ease) both;
        }}
        .zh-empty-state-title {{
            font-weight: 700;
            font-size: 1rem;
            color: var(--zh-text);
            margin-bottom: 0.3rem;
        }}

        /* --- Footer --- */
        .zh-footer {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.5rem;
            padding-top: 0.95rem;
            margin-top: 2rem;
            border-top: 1px solid var(--zh-border);
            font-size: 0.82rem;
            color: var(--zh-muted);
        }}
        .zh-footer a {{
            color: var(--zh-primary);
            text-decoration: none;
            font-weight: 600;
        }}
        .zh-footer a:hover {{
            text-decoration: underline;
        }}

        /* --- Respect Reduced Motion Preferences --- */
        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.01ms !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(
    title: str,
    subtitle: str,
    tags: list[str] | None = None,
) -> None:
    """Render a consistent, animated editorial header at the top of a page."""
    safe_title = html.escape(title)
    safe_subtitle = html.escape(subtitle)
    tags_html = ""
    if tags:
        chips = "".join(f'<span class="zh-tag">{html.escape(tag)}</span>' for tag in tags)
        tags_html = f'<div class="zh-tag-row">{chips}</div>'

    st.markdown(
        f"""
        <div class="zh-page-header">
            <div class="zh-page-header-top">
                <h1 class="zh-page-title">{safe_title}</h1>
            </div>
            <p class="zh-page-subtitle">{safe_subtitle}</p>
            {tags_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, description: str) -> None:
    """Render a clean dashed empty-state placeholder."""
    st.markdown(
        f"""
        <div class="zh-empty-state">
            <div class="zh-empty-state-title">{html.escape(title)}</div>
            <div>{html.escape(description)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer(
    left_text: str = "© 2026 Muhammad Azzubair Azeman · ZubairHub",
    source_label: str | None = None,
    source_url: str | None = None,
) -> None:
    """Render a clean, consistent page footer."""
    right_html = ""
    if source_label and source_url:
        right_html = (
            f'<div>Source: <a href="{html.escape(source_url)}" '
            f'target="_blank" rel="noopener noreferrer">{html.escape(source_label)}</a></div>'
        )
    elif source_label:
        right_html = f"<div>{html.escape(source_label)}</div>"

    st.markdown(
        f"""
        <div class="zh-footer">
            <div>{html.escape(left_text)}</div>
            {right_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig, height: int | None = None):
    """Apply clean transparent styling and refined typography to Plotly figures."""
    layout_kwargs = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", size=12),
        title_font=dict(family="Plus Jakarta Sans, Inter, sans-serif", size=16),
        hoverlabel=dict(
            font_family="Inter, sans-serif",
            font_size=12,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(148, 163, 184, 0.18)",
            zeroline=False,
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(148, 163, 184, 0.18)",
            zeroline=False,
        ),
    )
    if height is not None:
        layout_kwargs["height"] = height
    fig.update_layout(**layout_kwargs)
    return fig
