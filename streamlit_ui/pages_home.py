"""Home Dashboard page (1-to-1 parity with HomeDashboard.jsx)."""

import streamlit as st
from sqlalchemy import desc

from backend.models import CropListing, Order
from backend.schemas import ProfitComparisonRequest
from backend.services.market_price_service import get_market_prices
from backend.services.profit_service import compare_market_net_profit
from streamlit_ui.state import db_session, navigate_to


def render_home_page() -> None:
    user = st.session_state.user
    lang = st.session_state.lang

    with db_session() as db:
        price_bundle = get_market_prices(db=db, crop="Tomato")
        prices = (price_bundle.get("prices") or [])[:4]

        listings = (
            db.query(CropListing)
            .filter(CropListing.status == "active")
            .order_by(desc(CropListing.created_at))
            .limit(4)
            .all()
        )
        auctions_count = db.query(CropListing).filter(CropListing.is_auction == True).count()  # noqa: E712
        uid = user["id"]
        orders_count = (
            db.query(Order)
            .filter((Order.buyer_id == uid) | (Order.seller_id == uid))
            .count()
        )

        origin = (
            f"{user['farmer_profile']['district']}, {user['farmer_profile']['state']}"
            if user.get("farmer_profile")
            else "Sangli, Maharashtra"
        )
        profit_res = compare_market_net_profit(
            db,
            ProfitComparisonRequest(crop_name="Tomato", quantity_kg=500, origin_location=origin),
        )
        profit_rec = profit_res.get("best_market")

        listing_cards = [
            {
                "id": l.id,
                "crop_name": l.crop_name,
                "variety": l.variety,
                "quantity_kg": l.quantity_kg,
                "farmer_name": l.farmer.name if l.farmer else "Farmer",
                "location": l.location,
                "expected_price_per_kg": l.expected_price_per_kg,
                "is_auction": l.is_auction,
                "bid_count": len(l.bids),
            }
            for l in listings
        ]

    # Hero Banner
    st.markdown(
        f"""
        <div class="kv-hero">
            <div style="font-size:0.75rem;font-weight:700;opacity:0.85;">✨ Kisan Vigyaan + AgriMarket • {user['role'].upper()}</div>
            <h2 style="margin:0.3rem 0;">Welcome, {user['name']} {user.get('avatar', '👨‍🌾')}</h2>
            <p style="margin:0;font-size:0.88rem;opacity:0.9;">
                Speak in Tamil, English, Telugu, Malayalam, Kannada, or Hindi to check mandi rates, compare net profit,
                register produce, track orders, or check buyer bids.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    h_c1, h_c2 = st.columns(2)
    with h_c1:
        if st.button("🎙️ Launch Kisan Voice", type="primary", use_container_width=True, key="home_launch_voice"):
            navigate_to("voice")
            st.rerun()
    with h_c2:
        cta_label = "🛒 Browse Produce" if user["role"] == "buyer" else "🌾 Sell Produce"
        cta_target = "marketplace" if user["role"] == "buyer" else "sell"
        if st.button(cta_label, use_container_width=True, key="home_primary_cta"):
            navigate_to(cta_target)
            st.rerun()

    st.write("")

    # 4 KPI Summary Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric(
            "Top Tomato Mandi (DEMO)",
            f"₹{prices[0]['modal_price_kg']}/kg" if prices else "—",
            prices[0]["market_name"] if prices else "",
        )
        if st.button("View Prices →", key="kpi_prices", use_container_width=True):
            navigate_to("prices")
            st.rerun()
    with k2:
        st.metric(
            "Best Net Profit (500kg)",
            f"₹{round(profit_rec['estimated_net_profit']):,}" if profit_rec else "—",
            profit_rec["market_name"] if profit_rec else "",
        )
        if st.button("Profit Advisor →", key="kpi_profit", use_container_width=True):
            navigate_to("profit")
            st.rerun()
    with k3:
        st.metric("Active Reverse Auctions", auctions_count, "Live competitive bids")
        if st.button("Open Auctions →", key="kpi_auctions", use_container_width=True):
            navigate_to("auctions")
            st.rerun()
    with k4:
        st.metric("My Orders & Deliveries", orders_count, "Track dispatch & payments")
        if st.button("My Orders →", key="kpi_orders", use_container_width=True):
            navigate_to("orders")
            st.rerun()

    st.divider()

    # Main Two-Column Insights
    left_col, right_col = st.columns(2, gap="large")

    with left_col:
        sub_l, sub_r = st.columns([3, 1])
        with sub_l:
            st.subheader("📈 Market Price Highlights")
            st.markdown('<span class="kv-badge-demo">DEMO DATA</span>', unsafe_allow_html=True)
        with sub_r:
            if st.button("Compare All →", key="home_compare_all"):
                navigate_to("prices")
                st.rerun()

        for p in prices:
            st.markdown(
                f"""
                <div class="kv-card" style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div style="font-weight:800;font-size:0.88rem;">{p['crop_name']} — {p['market_name']}</div>
                        <div class="kv-muted">{p['location']} • Arrivals: {p['arrivals_qtl']} Qtl</div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-weight:800;color:#047857;font-size:1rem;">₹{p['modal_price_kg']}/kg</div>
                        <div class="kv-muted">₹{p['modal_price_qtl']}/Qtl</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with right_col:
        if profit_rec:
            st.subheader("🧮 Smart Net-Profit Recommendation")
            st.info(profit_rec["explanation"])
            if st.button("Customize Costs →", key="home_custom_costs"):
                navigate_to("profit")
                st.rerun()

        st.subheader("🛍️ Recent Marketplace Lots")
        for l in listing_cards[:3]:
            bid_badge = f" • {l['bid_count']} bids" if l["is_auction"] else ""
            st.markdown(
                f"""
                <div class="kv-card" style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div style="font-weight:800;font-size:0.88rem;">{l['crop_name']} ({l['variety']})</div>
                        <div class="kv-muted">{l['quantity_kg']} kg • {l['farmer_name']} • {l['location']}</div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-weight:800;color:#047857;">₹{l['expected_price_per_kg']}/kg</div>
                        <div class="kv-muted">{bid_badge}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        if st.button("Open Marketplace →", key="home_open_mkt"):
            navigate_to("marketplace")
            st.rerun()

    st.divider()
    s1, s2, s3 = st.columns(3)
    with s1:
        if st.button("👥 Collective Selling\nCombine lots for bulk buyers", use_container_width=True, key="short_sell"):
            navigate_to("sell")
            st.rerun()
    with s2:
        if st.button("🧪 Agri-Input Inventory\nSeeds, NPK, crates & bio-care", use_container_width=True, key="short_inv"):
            navigate_to("marketplace")
            st.rerun()
    with s3:
        if st.button("🎙️ Voice Command Hub\nFull screen Kisan Voice", use_container_width=True, key="short_voice"):
            navigate_to("voice")
            st.rerun()
