import base64
import datetime
import html
import logging
import os

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

from modules.styles import (
    apply_plotly_theme,
    render_empty_state,
    render_footer,
    render_page_header,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEATHER_IMAGES = {
    "sunny": os.path.join(BASE_DIR, "images", "sunny.jpg"),
    "rainy": os.path.join(BASE_DIR, "images", "rainy.jpg"),
    "storm": os.path.join(BASE_DIR, "images", "storm.jpg"),
    "default": os.path.join(BASE_DIR, "images", "default.jpg"),
}

API_BASE_URL = "https://api.data.gov.my/weather/forecast"

LOCATION_LIST = [
    "Kuala Lumpur", "Kota Bharu", "Jasin", "Alor Gajah", "Asajaya",
    "Bachok", "Bagan Datuk", "Baling", "Bandar Baharu", "Barat Daya",
    "Batang Padang", "Batu Pahat", "Bau", "Beaufort", "Belaga",
    "Beluran", "Beluru", "Bentong", "Bera", "Besut",
    "Betong", "Bintulu", "Bukit Mabong", "Dalat", "Daro",
    "Dungun", "FP Labuan", "Gombak", "Gua Musang", "Hilir Perak",
    "Hulu Langat", "Hulu Perak", "Hulu Selangor", "Hulu Terengganu", "Jelebu",
    "Jeli", "Jempol", "Jerantut", "Johor Bahru", "Julau",
    "Kabong", "Kampar", "Kanowit", "Kapit", "Kemaman",
    "Keningau", "Kerian", "Kinabatangan", "Kinta", "Klang",
    "Kluang", "Kota Belud", "Kota Kinabalu", "Kota Marudu", "Kota Setar",
    "Kota Tinggi", "Kuala Kangsar", "Kuala Krai", "Kuala Langat", "Kuala Muda",
    "Kuala Nerus", "Kuala Penyu", "Kuala Pilah", "Kuala Selangor", "Kuala Terengganu",
    "Kuantan", "Kubang Pasu", "Kuching", "Kudat", "Kulai",
    "Kulim", "Kunak", "Lahad Datu", "Langkawi", "Larut, Matang Dan Selama",
    "Lawas", "Limbang", "Lipis", "Lubok Antu", "Lundu",
    "Machang", "Manjung", "Maran", "Marang", "Marudi",
    "Matu", "Melaka Tengah", "Meradong", "Mersing", "Miri",
    "Muallim", "Muar", "Mukah", "Nabawan", "Padang Terap",
    "Pakan", "Papar", "Pasir Mas", "Pasir Puteh", "Pekan",
    "Penampang", "Pendang", "Perak Tengah", "Perlis", "Petaling",
    "Pitas", "Pokok Sena", "Pontian", "Port Dickson", "Pusa",
    "Putatan", "Putrajaya", "Ranau", "Raub", "Rembau",
    "Rompin", "Sabak Bernam", "Samarahan", "Sandakan", "Saratok",
    "Sarikei", "Sebauh", "Seberang Perai Selatan", "Seberang Perai Tengah", "Seberang Perai Utara",
    "Segamat", "Selangau", "Semporna", "Sepang", "Seremban",
    "Serian", "Setiu", "Sibu", "Sik", "Simunjan",
    "Sipitang", "Song", "Sri Aman", "Subis", "Tambunan",
    "Tampin", "Tanah Merah", "Tanah Tinggi Cameron", "Tangkak", "Tanjung Manis",
    "Tatau", "Tawau", "Tebedu", "Telang Usan", "Telupid",
    "Temerloh", "Tenom", "Timur Laut", "Tongod", "Tuaran",
    "Tumpat", "Yan",
]


@st.cache_data(ttl=1800)
def fetch_weather_data(location: str) -> list[dict]:
    """Fetch 7-day weather forecast data for the selected Malaysian district."""
    params = {
        "filter": f"{location}@location__location_name",
        "contains": "Ds@location__location_id",
    }
    try:
        response = requests.get(API_BASE_URL, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, list) else []
    except requests.RequestException as e:
        logging.error(f"Failed to fetch weather data: {e}")
        return []


def get_weather_image(weather_status: str | None) -> str | None:
    """Return the appropriate weather banner image path based on the forecast."""
    status_lower = str(weather_status or "default").lower()

    if any(k in status_lower for k in ["ribut", "thunder", "storm"]):
        img_path = WEATHER_IMAGES.get("storm")
    elif "tiada hujan" in status_lower or "no rain" in status_lower:
        img_path = WEATHER_IMAGES.get("default")
    elif any(k in status_lower for k in ["hujan", "rain", "shower"]):
        img_path = WEATHER_IMAGES.get("rainy")
    elif any(k in status_lower for k in ["cerah", "panas", "clear", "sun", "fair"]):
        img_path = WEATHER_IMAGES.get("sunny")
    else:
        img_path = WEATHER_IMAGES.get("default")

    if img_path and os.path.exists(img_path):
        return img_path
    return None


@st.cache_data
def _image_to_data_uri(path: str) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def weather_forecast() -> None:
    render_page_header(
        title="Malaysia Weather Forecast",
        subtitle=(
            "Live 7-day district weather summaries and temperature ranges across Malaysia "
            "powered by MET Malaysia via data.gov.my."
        ),
        tags=["MET Malaysia", "DOSM Open API", "160+ Districts"],
    )

    sel_col, refresh_col = st.columns([3, 1], vertical_alignment="bottom")
    with sel_col:
        location = st.selectbox("Select district", LOCATION_LIST, index=0)
    with refresh_col:
        if st.button("Refresh forecast", icon=":material/refresh:", width="stretch"):
            fetch_weather_data.clear()
            st.toast(f"Refreshing {location}...", icon=":material/cloud_sync:")

    with st.spinner(f"Loading forecast for {location}..."):
        weather_data = fetch_weather_data(location)

    if not weather_data:
        render_empty_state(
            "Forecast unavailable",
            f"Could not retrieve weather forecast data for {location} right now. Try another district or refresh.",
        )
        render_footer(
            left_text="Weather data by MET Malaysia",
            source_label="DOSM Open API",
            source_url="https://api.data.gov.my/weather/forecast",
        )
        return

    df = pd.DataFrame(weather_data)
    if "date" not in df.columns:
        st.error("Unexpected response format from the DOSM weather forecast API.")
        return

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values(by="date").reset_index(drop=True)
    if df.empty:
        st.error("No valid forecast dates were returned for this district.")
        return

    for temp_col in ("min_temp", "max_temp"):
        if temp_col in df.columns:
            df[temp_col] = pd.to_numeric(df[temp_col], errors="coerce")

    today_str = datetime.date.today().strftime("%Y-%m-%d")
    today_rows = df[df["date"].dt.strftime("%Y-%m-%d") == today_str]
    spotlight = today_rows.iloc[0] if not today_rows.empty else df.iloc[0]

    summary_text = str(spotlight.get("summary_forecast", "Forecast available"))
    weather_img_path = get_weather_image(summary_text)

    # Cropped Hero Weather Banner with smooth hover zoom
    if weather_img_path:
        data_uri = _image_to_data_uri(weather_img_path)
        st.markdown(
            f"""
            <div class="zh-weather-hero">
                <img src="{data_uri}" alt="{html.escape(location)} weather" />
                <div class="zh-weather-overlay">
                    <div class="zh-weather-city">{html.escape(location)}</div>
                    <div class="zh-weather-summary">
                        {html.escape(summary_text)} · {spotlight['date'].strftime('%A, %d %b %Y')}
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # KPI Row (consistent heights across all 4 tiles)
    k1, k2, k3, k4 = st.columns(4)
    min_t = spotlight.get("min_temp")
    max_t = spotlight.get("max_temp")
    peak_val = df["max_temp"].max() if "max_temp" in df.columns else float("nan")
    trough_val = df["min_temp"].min() if "min_temp" in df.columns else float("nan")

    k1.metric("Today Low", f"{min_t:.0f}°C" if pd.notna(min_t) else "N/A", "Daily min", delta_color="off")
    k2.metric("Today High", f"{max_t:.0f}°C" if pd.notna(max_t) else "N/A", "Daily max", delta_color="off")
    k3.metric(
        "7-Day Peak",
        f"{peak_val:.0f}°C" if pd.notna(peak_val) else "N/A",
        f"Low {trough_val:.0f}°C" if pd.notna(trough_val) else "Range N/A",
        delta_color="off",
    )
    k4.metric("Forecast Days", str(len(df)), "Daily breakdown", delta_color="off")

    st.space("small")

    # Temperature Range Chart (smooth dual line with shaded range band)
    if "max_temp" in df.columns and "min_temp" in df.columns and df[["min_temp", "max_temp"]].notna().any().any():
        fig_temp = go.Figure()
        fig_temp.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["max_temp"],
                name="Max Temp (°C)",
                mode="lines+markers",
                line=dict(color="#DC2626", width=2.5),
                marker=dict(size=7),
            )
        )
        fig_temp.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["min_temp"],
                name="Min Temp (°C)",
                mode="lines+markers",
                fill="tonexty",
                fillcolor="rgba(15, 118, 110, 0.12)",
                line=dict(color="#0F766E", width=2.5),
                marker=dict(size=7),
            )
        )

        if not today_rows.empty:
            fig_temp.add_shape(
                type="line",
                x0=today_str,
                x1=today_str,
                y0=0,
                y1=1,
                yref="paper",
                line=dict(color="#2563EB", width=1.5, dash="dash"),
            )
            fig_temp.add_annotation(
                x=today_str,
                y=1,
                yref="paper",
                text=" Today ",
                showarrow=False,
                yanchor="bottom",
                font=dict(size=10, color="#FFFFFF"),
                bgcolor="#2563EB",
                borderpad=3,
            )

        fig_temp.update_layout(
            title=f"Temperature Range — {location}",
            xaxis_title="Date",
            yaxis_title="Temperature (°C)",
            hovermode="x unified",
            margin=dict(t=65, b=40, l=45, r=25),
        )
        apply_plotly_theme(fig_temp, height=380)
        st.plotly_chart(fig_temp, width="stretch")

    # Daily Forecast Breakdown Table (compact widths prevent horizontal clipping)
    st.subheader("Daily Forecast Details")
    display_cols = [
        c
        for c in [
            "date",
            "min_temp",
            "max_temp",
            "morning_forecast",
            "afternoon_forecast",
            "night_forecast",
            "summary_forecast",
        ]
        if c in df.columns
    ]
    st.dataframe(
        data=df[display_cols],
        column_config={
            "date": st.column_config.DateColumn("Date", format="DD MMM", width=85),
            "min_temp": st.column_config.NumberColumn("Low", format="%d°C", width=65),
            "max_temp": st.column_config.NumberColumn("High", format="%d°C", width=65),
            "morning_forecast": st.column_config.TextColumn("Morning", width=140),
            "afternoon_forecast": st.column_config.TextColumn("Afternoon", width=140),
            "night_forecast": st.column_config.TextColumn("Night", width=140),
            "summary_forecast": st.column_config.TextColumn("Summary", width=165),
        },
        hide_index=True,
        width="stretch",
    )

    render_footer(
        left_text=f"Forecast checked: {today_str}",
        source_label="DOSM Open API",
        source_url="https://api.data.gov.my/weather/forecast",
    )