"""Authentication & Registration page (1-to-1 parity with LoginPage.jsx)."""

import streamlit as st

from backend.models import User
from streamlit_ui.state import (
    LANGUAGES,
    db_session,
    login_user,
    set_language_pref,
    show_toast,
    signup_user,
)


def _fetch_demo_accounts():
    with db_session() as db:
        users = db.query(User).order_by(User.id.asc()).limit(6).all()
        return [
            {
                "id": u.id,
                "role": u.role,
                "name": u.name,
                "username": u.username,
                "avatar": u.avatar,
            }
            for u in users
        ]


def render_login_page() -> None:
    col_brand, col_form = st.columns([5, 7], gap="large")

    with col_brand:
        st.markdown(
            """
            <div class="kv-hero">
                <div style="font-size:0.85rem;font-weight:700;opacity:0.85;">🌱 KISAN VIGYAAN • AgriMarket & Voice AI</div>
                <h2 style="margin:0.4rem 0 0.6rem 0;">Smart Market Prices, Direct Buyers & Multilingual Kisan Voice</h2>
                <p style="font-size:0.88rem;line-height:1.5;opacity:0.9;">
                    Compare mandi rates, calculate true net profit after transport, run reverse auctions,
                    pool produce with nearby farmers, and control the entire app by speaking in Tamil,
                    Hindi, Telugu, Malayalam, Kannada, Marathi, or English.
                </p>
                <div style="font-size:0.8rem;margin-top:0.8rem;opacity:0.9;">
                    ✔ Role-based Farmer & Buyer accounts persisted in SQLite<br/>
                    ✔ Voice-to-Action navigation, crop listing & profit advisor
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("**Quick Demo Sign-In**")
        demos = _fetch_demo_accounts()[:4]
        d_cols = st.columns(2)
        for idx, u in enumerate(demos):
            with d_cols[idx % 2]:
                if st.button(
                    f"{u['avatar']} {u['name']}\n({u['role'].upper()} • {u['username']})",
                    key=f"demo_login_{u['id']}",
                    use_container_width=True,
                ):
                    try:
                        pw = "buyer123" if u["role"] == "buyer" else "kisan123"
                        logged = login_user(u["username"], pw)
                        show_toast(f"Signed in as {logged['name']} ({logged['role']})")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

    with col_form:
        top_l, top_theme, top_r = st.columns([3, 1, 1.2])
        with top_l:
            auth_mode = st.radio(
                "Account Access",
                ["Sign In", "Create Account"],
                horizontal=True,
                label_visibility="collapsed",
            )
        with top_theme:
            t_lbl = "☀️ Light" if st.session_state.theme == "dark" else "🌙 Dark"
            if st.button(t_lbl, key="login_theme_btn", use_container_width=True):
                st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"
                st.rerun()
        with top_r:
            lang_keys = list(LANGUAGES.keys())
            cur_idx = lang_keys.index(st.session_state.lang) if st.session_state.lang in lang_keys else 0
            chosen_lang = st.selectbox(
                "Language",
                lang_keys,
                index=cur_idx,
                format_func=lambda k: f"{LANGUAGES[k]['flag']} {LANGUAGES[k]['nativeName']}",
                key="login_lang_select",
                label_visibility="collapsed",
            )
            if chosen_lang != st.session_state.lang:
                set_language_pref(chosen_lang)
                st.rerun()

        if auth_mode == "Sign In":
            with st.form("login_form"):
                identifier = st.text_input(
                    "Username, Mobile Number, or Email",
                    value="ramesh_patil",
                    placeholder="e.g. ramesh_patil or 9822455120 or suresh_buyer",
                )
                password = st.text_input(
                    "Password",
                    value="kisan123",
                    type="password",
                    help="Demo passwords: kisan123 (farmer) or buyer123 (buyer)",
                )
                submitted = st.form_submit_button("Sign In to Kisan AgriMarket", type="primary", use_container_width=True)
                if submitted:
                    try:
                        u = login_user(identifier, password)
                        show_toast(f"Welcome back, {u['name']}!")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
        else:
            role = st.radio(
                "Account Role",
                ["farmer", "buyer"],
                horizontal=True,
                format_func=lambda r: "🌾 Farmer Account (Sell crops, auctions & prices)" if r == "farmer" else "🏢 Buyer / Trader (Bid, enquire & buy bulk lots)",
            )
            with st.form("signup_form"):
                c1, c2 = st.columns(2)
                with c1:
                    name = st.text_input("Full Name *")
                    username = st.text_input("Username (Optional)")
                    state = st.text_input("State", value="Tamil Nadu")
                with c2:
                    phone = st.text_input("10-Digit Mobile *", placeholder="9876543210")
                    password = st.text_input("Password *", type="password")
                    district = st.text_input("District", value="Coimbatore")

                if role == "farmer":
                    fc1, fc2 = st.columns(2)
                    with fc1:
                        primary_crops = st.text_input("Primary Crops", value="Tomato, Onion")
                    with fc2:
                        acreage = st.text_input("Farm Acreage", value="4.5 Acres")
                    business_name = None
                    preferred_crops = ""
                else:
                    bc1, bc2 = st.columns(2)
                    with bc1:
                        business_name = st.text_input("Business Name *", placeholder="e.g. Cauvery Agro Traders")
                    with bc2:
                        preferred_crops = st.text_input("Preferred Crops", value="Tomato, Onion, Rice")
                    primary_crops = ""
                    acreage = ""

                submit_reg = st.form_submit_button(
                    f"Register as {'Farmer' if role == 'farmer' else 'Buyer'}",
                    type="primary",
                    use_container_width=True,
                )
                if submit_reg:
                    try:
                        u = signup_user({
                            "role": role,
                            "name": name,
                            "username": username or None,
                            "phone": phone,
                            "password": password,
                            "state": state,
                            "district": district,
                            "primary_crops": primary_crops,
                            "acreage": acreage,
                            "business_name": business_name,
                            "preferred_crops": preferred_crops,
                            "preferred_language": st.session_state.lang,
                        })
                        show_toast(f"Account created for {u['name']}!")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
