"""Net Profit & Smart Market Recommendation page (1-to-1 parity with ProfitAdvisorPage.jsx)."""

import pandas as pd
import streamlit as st

from backend.schemas import ProfitComparisonRequest
from backend.services.profit_service import compare_market_net_profit
from streamlit_ui.state import db_session

CROPS = ["Tomato", "Onion", "Rice", "Wheat", "Maize", "Cotton", "Groundnut", "Coconut"]
ORIGINS = [
    "Sangli, Maharashtra",
    "Kolhapur, Maharashtra",
    "Pune, Maharashtra",
    "Nashik, Maharashtra",
    "Coimbatore, Tamil Nadu",
    "Pollachi, Tamil Nadu",
    "Erode, Tamil Nadu",
]


def render_profit_page() -> None:
    st.subheader("🧮 Net Profit & Smart Market Recommendation Engine")
    st.caption(
        "Ranks mandis by **Estimated Net Profit = Gross Revenue − (Transport + Loading + Packaging + Commission + Spoilage)** — "
        "not just highest raw selling price."
    )

    user = st.session_state.user
    default_rate = float((user or {}).get("preferences", {}).get("transport_rate_per_km", 18.0) or 18.0)

    if "profit_crop_select" not in st.session_state:
        st.session_state.profit_crop_select = "Tomato"
    if "profit_qty_input" not in st.session_state:
        st.session_state.profit_qty_input = 500.0
    v_profit = st.session_state.get("voice_profit_params")
    if v_profit:
        if v_profit.get("crop_name") in CROPS:
            st.session_state.profit_crop_select = v_profit["crop_name"]
        if v_profit.get("quantity_kg"):
            st.session_state.profit_qty_input = float(v_profit["quantity_kg"])
        st.session_state.voice_profit_params = None

    with st.form("profit_calc_form"):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            crop_name = st.selectbox("Crop", CROPS, key="profit_crop_select")
            loading_cost = st.number_input("Loading / Unloading (₹)", min_value=0.0, value=250.0, step=50.0)
        with c2:
            quantity_kg = st.number_input("Produce Quantity (kg)", min_value=10.0, step=50.0, key="profit_qty_input")
            packaging_cost = st.number_input("Packaging Cost (₹)", min_value=0.0, value=300.0, step=50.0)
        with c3:
            origin_location = st.selectbox("Farm Origin Location", ORIGINS)
            spoilage_pct = st.number_input("Spoilage / Handling Loss (%)", min_value=0.0, max_value=50.0, value=2.0, step=0.5)
        with c4:
            transport_rate = st.number_input("Transport Cost (₹ / km)", min_value=0.0, value=default_rate, step=1.0)
            comm_override = st.number_input("Commission % (0 = Mandi Default)", min_value=0.0, max_value=25.0, value=0.0, step=0.5)

        other_expenses = st.number_input("Other Expenses (₹)", min_value=0.0, value=0.0, step=50.0)
        submitted = st.form_submit_button("Calculate Net Profit", type="primary", use_container_width=True)

    with db_session() as db:
        result = compare_market_net_profit(
            db,
            ProfitComparisonRequest(
                crop_name=crop_name,
                quantity_kg=float(quantity_kg),
                origin_location=origin_location,
                transport_cost_per_km=float(transport_rate),
                loading_unloading_cost=float(loading_cost),
                packaging_cost=float(packaging_cost),
                commission_percent=float(comm_override) if comm_override > 0 else None,
                other_expenses=float(other_expenses),
                spoilage_loss_percent=float(spoilage_pct),
            ),
        )

    best = result.get("best_market")
    if best:
        st.success(
            f"**Top Recommended Market:** {best['market_name']} ({best['distance_km']} km) — "
            f"**Estimated Net Profit: ₹{best['estimated_net_profit']:,.0f}** (₹{best['net_profit_per_kg']}/kg) • "
            f"Trend: **{result.get('trend_indicator', 'stable').upper()}**\n\n{best['explanation']}"
        )

    recs = result.get("recommendations", [])
    if recs:
        table_rows = [
            {
                "Market": r["market_name"],
                "Location": r["location"],
                "Distance (km)": r["distance_km"],
                "Selling Rate (₹/kg)": r["selling_price_per_kg"],
                "Highest Rate?": "Yes" if r["is_highest_selling_price"] else "",
                "Gross Revenue (₹)": round(r["gross_revenue"], 2),
                "Transport (₹)": round(r["expenses"]["transportation"], 2),
                "Commission (₹)": round(r["expenses"]["commission"], 2),
                "Total Expenses (₹)": round(r["expenses"]["total_expenses"], 2),
                "Est. Net Profit (₹)": round(r["estimated_net_profit"], 2),
                "Recommendation": "BEST PROFIT" if r["recommended"] else "Alternative",
            }
            for r in recs
        ]
        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    if result.get("disclaimer"):
        st.warning(result["disclaimer"])
