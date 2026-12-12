"""Market Price Discovery page (1-to-1 parity with MarketPricesPage.jsx + mandi map)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from backend.services.market_price_service import get_market_prices, get_price_trends
from backend.services.profit_service import ORIGIN_PRESETS
from streamlit_ui.state import db_session

QUICK_CROPS = [
    "Tomato",
    "Onion",
    "Rice",
    "Wheat",
    "Maize",
    "Cotton",
    "Groundnut",
    "Coconut",
    "Potato",
    "Brinjal",
    "Chilli",
]


def _select_quick_crop(crop_name: str) -> None:
    st.session_state.prices_crop_query = crop_name
    st.session_state.prices_search_input = crop_name


def render_prices_page() -> None:
    if "prices_crop_query" not in st.session_state:
        st.session_state.prices_crop_query = "Tomato"
    if "prices_search_input" not in st.session_state:
        st.session_state.prices_search_input = st.session_state.prices_crop_query
    if st.session_state.get("voice_market_crop"):
        st.session_state.prices_crop_query = st.session_state.voice_market_crop
        st.session_state.prices_search_input = st.session_state.voice_market_crop
        st.session_state.voice_market_crop = ""
    if "prices_location_preset" not in st.session_state:
        st.session_state.prices_location_preset = "None"

    st.subheader("📈 Agricultural Market Price Discovery")
    st.caption(
        "Search in English or regional names (e.g., thakkali, vengayam, arisi, टमाटर, प्याज). "
        "Official AGMARKNET (data.gov.in) & e-NAM APIs are supported via environment/Streamlit secrets."
    )

    f1, f2, f3, f4 = st.columns([4, 2, 2, 1])
    with f1:
        crop_query = st.text_input(
            "Search Crop",
            placeholder="Tomato, Onion, Thakkali, Vengayam, Rice...",
            key="prices_search_input",
        )
        st.session_state.prices_crop_query = crop_query
    with f2:
        state_filter = st.selectbox("State Filter", ["All States", "Maharashtra", "Tamil Nadu"], key="prices_state_select")
    with f3:
        origin_options = ["None"] + [k.title() for k in ORIGIN_PRESETS.keys()]
        chosen_origin = st.selectbox("Your Location (Distance)", origin_options, key="prices_origin_select")
    with f4:
        st.write("")
        st.write("")
        st.button("Refresh", key="prices_refresh_btn", use_container_width=True)

    # Quick crop chips
    chip_cols = st.columns(len(QUICK_CROPS))
    for i, c in enumerate(QUICK_CROPS):
        with chip_cols[i]:
            btn_type = "primary" if (crop_query or "").strip().lower() == c.lower() else "secondary"
            st.button(
                c,
                key=f"crop_chip_{c}",
                type=btn_type,
                use_container_width=True,
                on_click=_select_quick_crop,
                args=(c,),
            )

    lat, lon = (None, None)
    if chosen_origin != "None":
        lat, lon = ORIGIN_PRESETS.get(chosen_origin.lower(), (None, None))

    with db_session() as db:
        bundle = get_market_prices(
            db=db,
            crop=st.session_state.prices_crop_query or None,
            state=None if state_filter == "All States" else state_filter,
            user_lat=lat,
            user_lon=lon,
        )
        prices = bundle.get("prices", [])
        period = st.radio("Trend Interval", ["daily", "weekly", "monthly"], horizontal=True, key="prices_period_radio")
        trends = get_price_trends(db=db, crop=st.session_state.prices_crop_query or "Tomato", period=period)

    badge = "DEMO DATA" if bundle.get("is_demo") else "LIVE API"
    st.info(f"**Source [{badge}]:** {bundle.get('source')}  \n**Last updated:** {bundle.get('last_updated')}")

    if not prices:
        st.warning(f"No markets found matching '{crop_query}'. Try Tomato, Onion, Rice, Wheat, Cotton, Groundnut, or Coconut.")
        return

    # Price Cards Grid (3 columns)
    cols = st.columns(3)
    for idx, p in enumerate(prices):
        with cols[idx % 3]:
            dist_txt = f" ({p['distance_km']} km)" if p.get("distance_km") is not None else ""
            trend_icon = "▲" if p["trend_direction"] == "up" else ("▼" if p["trend_direction"] == "down" else "—")
            pct_txt = f"{p['change_pct']:+.2f}%" if p.get("change_pct") else "Stable"
            st.markdown(
                f"""
                <div class="kv-card">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                        <div>
                            <div style="font-size:0.72rem;font-weight:800;color:#047857;text-transform:uppercase;">{p['crop_name']} • {p['variety']}</div>
                            <div style="font-weight:800;font-size:1rem;">{p['market_name']}</div>
                            <div class="kv-muted">📍 {p['location']}{dist_txt}</div>
                        </div>
                        <span style="font-size:0.75rem;font-weight:800;">{trend_icon} {pct_txt}</span>
                    </div>
                    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:0.75rem;text-align:center;padding:0.5rem;border-radius:0.65rem;background:rgba(148,163,184,0.1);">
                        <div><div class="kv-muted">MIN</div><b>₹{p['min_price_qtl']}/q</b><div class="kv-muted">₹{p['min_price_kg']}/kg</div></div>
                        <div><div style="font-size:0.7rem;color:#047857;font-weight:800;">MODAL</div><b style="color:#047857;">₹{p['modal_price_qtl']}/q</b><div style="font-size:0.75rem;color:#047857;font-weight:700;">₹{p['modal_price_kg']}/kg</div></div>
                        <div><div class="kv-muted">MAX</div><b>₹{p['max_price_qtl']}/q</b><div class="kv-muted">₹{p['max_price_kg']}/kg</div></div>
                    </div>
                    <div class="kv-muted" style="margin-top:0.5rem;display:flex;justify-content:space-between;">
                        <span>Arrivals: <b>{p.get('arrivals_qtl') or 'N/A'} Qtl</b></span>
                        <span>Date: {p['price_date']}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    c_chart1, c_chart2 = st.columns(2, gap="large")
    with c_chart1:
        st.subheader(f"Historical Price Trends ({trends.get('crop')})")
        st.caption(f"Trend indicator: **{trends.get('trend_summary', 'stable').upper()}** (DEMO DATA)")
        series = trends.get("series", [])
        if series:
            df_trend = pd.DataFrame(series)
            fig = px.area(
                df_trend,
                x="label",
                y=["modal_price_qtl", "max_price_qtl"],
                labels={"value": "₹ / Quintal", "label": "Period", "variable": "Metric"},
            )
            fig.update_layout(height=310, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig, use_container_width=True)

    with c_chart2:
        st.subheader("Multi-Mandi Modal Price Comparison")
        st.caption("Compare ₹/Quintal across markets (check Profit Advisor for net profit after transport)")
        df_bar = pd.DataFrame(
            [{"Market": p.get("district") or p["market_name"], "Modal ₹/Qtl": p["modal_price_qtl"]} for p in prices[:8]]
        )
        fig_bar = px.bar(df_bar, x="Market", y="Modal ₹/Qtl", color_discrete_sequence=["#1B4332"])
        fig_bar.update_layout(height=310, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_bar, use_container_width=True)

    # Interactive Mandi Locations Map
    map_rows = [
        {"lat": p["latitude"], "lon": p["longitude"], "Market": p["market_name"]}
        for p in prices
        if p.get("latitude") is not None and p.get("longitude") is not None
    ]
    if map_rows:
        st.subheader("🗺️ Nearby Mandi Locations Map")
        st.map(pd.DataFrame(map_rows))
