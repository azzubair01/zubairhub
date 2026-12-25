import html
import json
import logging
import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

from modules.styles import (
    apply_plotly_theme,
    render_empty_state,
    render_footer,
    render_page_header,
)
from modules.utils.security import validate_hex_color

FUEL_COLORS = {
    "RON95": "#0F766E",
    "RON97": "#2563EB",
    "Diesel": "#D97706",
}


@st.cache_data(ttl=3600)
def fetch_fuel_data() -> list[dict]:
    """Fetch weekly Malaysian retail fuel price levels from DOSM Open API."""
    base_url = "https://api.data.gov.my"
    endpoint = "data-catalogue?meta=True&filter=level@series_type&id=fuelprice"
    full_url = f"{base_url}/{endpoint}"

    try:
        response = requests.get(full_url, timeout=15)
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data", []) if isinstance(payload, dict) else []
        return data if isinstance(data, list) else []
    except (requests.exceptions.RequestException, ValueError) as e:
        logging.error(f"Fuel API Error: {e}")
        return []


@st.cache_data
def load_fuel_events() -> list[dict]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    events_file = os.path.join(base_dir, "fuel_price_data", "events.json")
    if os.path.exists(events_file):
        try:
            with open(events_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Failed to load fuel events: {e}")
    return []


def fuel_price() -> None:
    render_page_header(
        title="Malaysia Fuel Price Trends",
        subtitle=(
            "Historical weekly retail prices for RON95, RON97, and Diesel from Malaysia's DOSM Open API, "
            "overlaid with key domestic policy milestones and global oil market shocks."
        ),
        tags=["DOSM Open API", "Historical Events", "Weekly Series"],
    )

    with st.spinner("Fetching fuel price data..."):
        fuel_data = fetch_fuel_data()

    if not fuel_data:
        st.error("Unable to fetch fuel price data from `api.data.gov.my` right now. Please try again later.")
        render_footer(
            left_text="Data last updated: N/A",
            source_label="DOSM Open API",
            source_url="https://api.data.gov.my/data-catalogue?meta=True&filter=level@series_type&id=fuelprice",
        )
        return

    df = pd.DataFrame(fuel_data)
    if "date" not in df.columns:
        st.error("Unexpected response format from the DOSM fuel price API.")
        return

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    if df.empty:
        st.error("No valid fuel price records were returned.")
        return

    available_fuels = [col for col in ["ron95", "ron97", "diesel"] if col in df.columns]
    for col in available_fuels:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Latest Prices KPI Strip with week-over-week delta
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else latest

    k1, k2, k3, k4 = st.columns(4)
    for col, key, label in [
        (k1, "ron95", "RON95 (MYR/L)"),
        (k2, "ron97", "RON97 (MYR/L)"),
        (k3, "diesel", "Diesel (MYR/L)"),
    ]:
        curr_val = pd.to_numeric(latest.get(key), errors="coerce")
        prev_val = pd.to_numeric(prev.get(key), errors="coerce")
        if pd.notna(curr_val):
            delta_str = None
            if pd.notna(prev_val):
                diff = curr_val - prev_val
                delta_str = f"{diff:+.2f} vs prev week"
            col.metric(label, f"RM {curr_val:.2f}", delta_str, delta_color="inverse")
        else:
            col.metric(label, "N/A")

    k4.metric(
        "Latest Release",
        latest["date"].strftime("%d %b %Y"),
        f"{len(df):,} weekly records",
        delta_color="off",
    )

    st.space("small")

    # Filter Controls inside a sleek card
    max_date = df["date"].max().date()
    min_date = df["date"].min().date()

    with st.card(label="Filters & Event Overlay", icon=":material/filter_alt:", border=True):
        f1, f2, f3 = st.columns([1.2, 1.3, 1.5], gap="medium")

        with f1:
            preset = st.pills(
                "Quick range",
                options=["1Y", "3Y", "5Y", "All"],
                default="All",
                selection_mode="single",
            )
            if preset == "1Y":
                preset_start = max(min_date, (pd.Timestamp(max_date) - pd.DateOffset(years=1)).date())
            elif preset == "3Y":
                preset_start = max(min_date, (pd.Timestamp(max_date) - pd.DateOffset(years=3)).date())
            elif preset == "5Y":
                preset_start = max(min_date, (pd.Timestamp(max_date) - pd.DateOffset(years=5)).date())
            else:
                preset_start = min_date

        with f2:
            date_range = st.date_input(
                "Date range",
                value=(preset_start, max_date),
                min_value=min_date,
                max_value=max_date,
            )
            if not isinstance(date_range, (list, tuple)) or len(date_range) < 2:
                st.info("Select both start and end dates to update the chart.")
                return
            start_d, end_d = date_range[0], date_range[1]

        with f3:
            selected_fuels = st.pills(
                "Fuel types",
                options=available_fuels,
                default=available_fuels,
                selection_mode="multi",
                format_func=lambda x: {"ron95": "RON95", "ron97": "RON97", "diesel": "Diesel"}.get(x, x),
            )

        ev_c1, ev_c2 = st.columns([1, 2.5], vertical_alignment="center")
        with ev_c1:
            show_events = st.toggle("Show historical events", value=True)
        with ev_c2:
            if show_events:
                selected_category = st.segmented_control(
                    "Event category",
                    options=["All Categories", "Domestic Policy", "Global Oil Shock"],
                    default="All Categories",
                    selection_mode="single",
                    label_visibility="collapsed",
                )
                if not selected_category:
                    selected_category = "All Categories"
            else:
                selected_category = "All Categories"

    # Filter active events
    events = load_fuel_events()
    active_events: list[dict] = []
    if show_events and events:
        for ev in events:
            ev_ts = pd.to_datetime(ev.get("date"), errors="coerce")
            if pd.isna(ev_ts):
                continue
            ev_d = ev_ts.date()
            if start_d <= ev_d <= end_d:
                if selected_category == "All Categories" or ev.get("category") == selected_category:
                    active_events.append(ev)

    # Filter dataframe
    filtered_df = df[(df["date"].dt.date >= start_d) & (df["date"].dt.date <= end_d)]

    if not selected_fuels or filtered_df.empty:
        render_empty_state(
            "No chart data selected",
            "Select at least one fuel type and a valid date range to view trends.",
        )
    else:
        df_melted = filtered_df.melt(
            id_vars=["date"],
            value_vars=selected_fuels,
            var_name="Fuel Type",
            value_name="Price",
        )
        df_melted["Fuel Type"] = df_melted["Fuel Type"].map(
            {"ron95": "RON95", "ron97": "RON97", "diesel": "Diesel"}
        )

        chart_title = (
            "Weekly Fuel Price Trends with Key Historical Events"
            if active_events
            else "Weekly Fuel Price Trends"
        )
        st.subheader(chart_title)

        fig = px.line(
            df_melted,
            x="date",
            y="Price",
            color="Fuel Type",
            labels={"date": "Date", "Price": "Price / Litre (MYR)", "Fuel Type": "Fuel Type"},
            color_discrete_map=FUEL_COLORS,
        )
        fig.update_traces(line=dict(width=2.4))

        # Native Plotly shapes + 3-tier staggered annotations anchored to paper coordinates
        yshifts = [2, 22, 42]
        for i, ev in enumerate(active_events):
            ev_color = validate_hex_color(ev.get("color"), fallback="#64748B")
            ev_badge = ev.get("badge", ev.get("title", ""))
            ev_title = ev.get("title", "")
            ev_date = ev.get("date")

            fig.add_shape(
                type="line",
                x0=ev_date,
                x1=ev_date,
                y0=0,
                y1=1,
                yref="paper",
                line=dict(color=ev_color, width=1.4, dash="dash"),
            )
            fig.add_annotation(
                x=ev_date,
                y=1,
                yref="paper",
                text=f" <b>{ev_badge}</b> ",
                hovertext=f"{ev_title} ({ev_date})",
                showarrow=False,
                yanchor="bottom",
                yshift=yshifts[i % len(yshifts)],
                font=dict(size=9, color="#FFFFFF"),
                bgcolor=ev_color,
                bordercolor=ev_color,
                borderwidth=1,
                borderpad=3,
            )

        apply_plotly_theme(fig, height=500)
        fig.update_layout(
            hovermode="x unified",
            margin=dict(t=76, b=72, l=45, r=25),
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.16,
                xanchor="center",
                x=0.5,
                title_text="",
            ),
        )
        st.plotly_chart(fig, width="stretch")

        # Event Timeline Expander
        if show_events:
            if active_events:
                with st.expander(
                    f"Key Historical Events in Selected Period ({len(active_events)})",
                    icon=":material/timeline:",
                    expanded=True,
                ):
                    for ev in active_events:
                        badge = html.escape(str(ev.get("badge", "")))
                        title = html.escape(str(ev.get("title", "")))
                        date_str = html.escape(str(ev.get("date", "")))
                        desc = html.escape(str(ev.get("description", "")))
                        color = validate_hex_color(ev.get("color"), fallback="#0F766E")
                        st.markdown(
                            f"""
                            <div class="zh-timeline-item" style="border-left-color: {color};">
                                <div class="zh-timeline-meta">
                                    <span class="zh-timeline-date">{date_str}</span>
                                    <span class="zh-timeline-badge" style="background: {color};">{badge}</span>
                                    <strong>{title}</strong>
                                </div>
                                <p class="zh-timeline-desc">{desc}</p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
            else:
                st.info(
                    "No key historical events recorded within the selected period. "
                    "Widen the date range or switch to 'All Categories'."
                )

    # Data table inside collapsible section or clean subheader
    st.space("small")
    with st.expander("View Raw Weekly Price Data", icon=":material/table_rows:", expanded=False):
        drop_cols = [c for c in ["diesel_eastmsia", "series_type"] if c in filtered_df.columns]
        table_df = filtered_df.drop(columns=drop_cols).sort_values(by="date", ascending=False)
        st.dataframe(
            data=table_df,
            width="stretch",
            column_config={"date": st.column_config.DateColumn("Date")},
            hide_index=True,
        )

    last_updated = df["date"].max().strftime("%Y-%m-%d")
    render_footer(
        left_text=f"Data last updated: {last_updated}",
        source_label="DOSM Open API",
        source_url="https://api.data.gov.my/data-catalogue?meta=True&filter=level@series_type&id=fuelprice",
    )