"""Main Streamlit Entry Point for Kisan Vigyaan + AgriMarket (Streamlit Community Cloud Ready)."""

import streamlit as st

st.set_page_config(
    page_title="KISAN VIGYAAN + AgriMarket",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

from streamlit_ui.state import (  # noqa: E402
    LANGUAGES,
    NAV_KEYS,
    apply_custom_theme_css,
    consume_toast,
    get_nav_label,
    get_unread_notifications,
    init_session_state,
    logout_user,
    mark_all_notifications_read,
    navigate_to,
    refresh_current_user,
    set_language_pref,
)
from streamlit_ui.pages_auth import render_login_page  # noqa: E402
from streamlit_ui.pages_home import render_home_page  # noqa: E402
from streamlit_ui.pages_prices import render_prices_page  # noqa: E402
from streamlit_ui.pages_profit import render_profit_page  # noqa: E402
from streamlit_ui.pages_market import render_marketplace_page  # noqa: E402
from streamlit_ui.pages_sell import render_sell_page  # noqa: E402
from streamlit_ui.pages_auctions_orders import render_auctions_page, render_orders_page  # noqa: E402
from streamlit_ui.pages_voice_profile import (  # noqa: E402
    _render_tts_player,
    render_profile_page,
    render_voice_page,
    run_voice_command_and_apply,
)

NAV_ICONS = {
    "home": "🏠",
    "prices": "📈",
    "profit": "🧮",
    "marketplace": "🛒",
    "sell": "🌾",
    "auctions": "🔨",
    "orders": "📦",
    "voice": "🎙️",
    "profile": "👤",
}


def main() -> None:
    init_session_state()
    apply_custom_theme_css()

    if st.session_state.get("auth_token") and not st.session_state.get("user"):
        refresh_current_user()

    consume_toast()

    user = st.session_state.get("user")
    if not user:
        render_login_page()
        return

    lang = st.session_state.get("lang", "en")
    active_tab = st.session_state.get("active_tab", "home")
    notifs = get_unread_notifications(user["id"])
    unread_cnt = sum(1 for n in notifs if not n["is_read"])
    cart_cnt = sum(i["quantity"] for i in st.session_state.get("cart", []))

    # Left Sidebar Navigation (AppShell.jsx parity)
    with st.sidebar:
        st.markdown(f"### 🌱 KISAN VIGYAAN")
        st.caption(get_nav_label(lang, "subtitle"))
        st.divider()

        for nav_key in NAV_KEYS:
            label = f"{NAV_ICONS[nav_key]} {get_nav_label(lang, nav_key)}"
            btn_type = "primary" if active_tab == nav_key else "secondary"
            if st.button(label, key=f"nav_{nav_key}", type=btn_type, use_container_width=True):
                navigate_to(nav_key)
                st.rerun()

        st.divider()
        st.markdown(f"**{user.get('avatar', '👨‍🌾')} {user['name']}**  \n`{user['role'].upper()}`")
        if st.button("🚪 Sign Out", key="sidebar_logout", use_container_width=True):
            logout_user()
            st.rerun()

    # Top Header Bar (Language, Theme, Notifications, Cart, Back)
    t_title, t_back, t_lang, t_theme, t_notif, t_cart = st.columns([4, 1, 1.5, 1, 1.3, 1])
    with t_title:
        st.markdown(f"## {NAV_ICONS.get(active_tab, '')} {get_nav_label(lang, active_tab)}")
    with t_back:
        if len(st.session_state.get("nav_history", ["home"])) > 1:
            if st.button("⬅ Back", key="hdr_back", use_container_width=True):
                navigate_to("__back__")
                st.rerun()
    with t_lang:
        lang_keys = list(LANGUAGES.keys())
        cur_idx = lang_keys.index(lang) if lang in lang_keys else 0
        sel_lang = st.selectbox(
            "Lang",
            lang_keys,
            index=cur_idx,
            format_func=lambda k: f"{LANGUAGES[k]['flag']} {LANGUAGES[k]['nativeName']}",
            key="hdr_lang",
            label_visibility="collapsed",
        )
        if sel_lang != lang:
            set_language_pref(sel_lang)
            st.rerun()
    with t_theme:
        t_icon = "☀️ Light" if st.session_state.theme == "dark" else "🌙 Dark"
        if st.button(t_icon, key="hdr_theme", use_container_width=True):
            st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"
            st.rerun()
    with t_notif:
        with st.popover(f"🔔 ({unread_cnt})", use_container_width=True):
            st.markdown(f"**Notifications ({len(notifs)})**")
            if unread_cnt > 0 and st.button("Mark all read", key="mark_notif_read"):
                mark_all_notifications_read(user["id"])
                st.rerun()
            if not notifs:
                st.caption("No notifications yet.")
            for n in notifs[:8]:
                st.markdown(f"**{n['title']}**  \n{n['message']}")
                st.divider()
    with t_cart:
        if st.button(f"🛍️ ({cart_cnt})", key="hdr_cart", use_container_width=True):
            navigate_to("marketplace")
            st.rerun()

    # Persistent Global Kisan Voice Quick Bar (accessible from every page)
    if active_tab != "voice":
        with st.expander("🎙️ Kisan Voice Quick Command (Navigate, Check Prices, Sell Produce, Profit, Orders)", expanded=False):
            vc1, vc2, vc3 = st.columns([5, 1.2, 1.5])
            with vc1:
                quick_cmd = st.text_input(
                    "Voice command",
                    placeholder="Try: 'Enakku tomato vilai sollu' or 'En kitta 500 kilo tomato irukku. Sell pannanum.'",
                    key="global_voice_input",
                    label_visibility="collapsed",
                )
            with vc2:
                if st.button("▶ Run Voice", key="global_voice_run", type="primary", use_container_width=True) and quick_cmd.strip():
                    run_voice_command_and_apply(quick_cmd.strip(), redirect_now=True)
                    st.rerun()
            with vc3:
                if st.button("🎙️ Full Voice Hub", key="global_voice_hub", use_container_width=True):
                    navigate_to("voice")
                    st.rerun()

        if st.session_state.get("voice_banner_active") and st.session_state.get("voice_last_result"):
            vres = st.session_state.voice_last_result
            with st.container(border=True):
                vb_l, vb_r = st.columns([6, 1])
                with vb_l:
                    st.success(
                        f"🎙️ **Kisan Voice (`{vres['action']}` • {vres['detected_language'].upper()}):** "
                        f"{vres['response_text']}"
                    )
                    if vres.get("requires_confirmation"):
                        st.warning(vres.get("confirmation_prompt") or "Confirmation required before publishing.")
                    if st.session_state.get("voice_auto_speak", True) and vres.get("response_text"):
                        _render_tts_player(vres["response_text"], vres.get("detected_language") or lang)
                with vb_r:
                    if st.button("✖ Dismiss", key="dismiss_voice_banner", use_container_width=True):
                        st.session_state.voice_banner_active = False
                        st.rerun()

    # Page Router
    if active_tab == "home":
        render_home_page()
    elif active_tab == "prices":
        render_prices_page()
    elif active_tab == "profit":
        render_profit_page()
    elif active_tab == "marketplace":
        render_marketplace_page()
    elif active_tab == "sell":
        render_sell_page()
    elif active_tab == "auctions":
        render_auctions_page()
    elif active_tab == "orders":
        render_orders_page()
    elif active_tab == "voice":
        render_voice_page()
    elif active_tab == "profile":
        render_profile_page()


if __name__ == "__main__":
    main()
