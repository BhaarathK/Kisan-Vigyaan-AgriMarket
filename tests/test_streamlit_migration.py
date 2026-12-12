"""Comprehensive end-to-end Streamlit migration audit covering all 9 modules, buttons, DB persistence, and voice navigation."""

import os
import tempfile
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "streamlit_app.py"


def _click_btn(at: AppTest, key: str):
    btn = next(b for b in at.button if b.key == key)
    return btn.click().run()


def test_streamlit_comprehensive_audit_and_persistence():
    tmp_db = Path(tempfile.gettempdir()) / "kisan_market_audit_test.db"
    if tmp_db.exists():
        tmp_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db.as_posix()}"

    try:
        # ------------------------------------------------------------------
        # SESSION 1: Farmer Signup, All Modules, Voice Nav, Listing, Collective
        # ------------------------------------------------------------------
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        assert not at.exception

        # Quick Demo Login as Farmer (ramesh_patil)
        demo_btns = [b for b in at.button if b.key and b.key.startswith("demo_login_")]
        assert len(demo_btns) >= 4
        demo_btns[0].click().run()
        assert not at.exception
        assert at.session_state["user"]["username"] == "ramesh_patil"

        # Test Market Prices: regional Tamil search ("thakkali") + quick chip + location distance
        _click_btn(at, "nav_prices")
        assert not at.exception
        at.text_input(key="prices_search_input").set_value("thakkali").run()
        assert not at.exception
        at.selectbox(key="prices_origin_select").set_value("Sangli").run()
        assert not at.exception
        _click_btn(at, "crop_chip_Onion")
        assert not at.exception
        assert at.session_state["prices_search_input"] == "Onion"

        # Test Profit Advisor
        _click_btn(at, "nav_profit")
        assert not at.exception
        assert len(at.dataframe) >= 1

        # Test Kisan Voice: Tamil-English price query -> auto-navigates to Market Prices with Tomato synced!
        _click_btn(at, "nav_voice")
        assert not at.exception
        _click_btn(at, "sample_v_0")  # "Enakku tomato vilai sollu"
        assert not at.exception
        assert at.session_state["active_tab"] == "prices"
        assert at.session_state["prices_search_input"] == "Tomato"
        assert at.session_state["voice_banner_active"] is True

        # Test Back button
        _click_btn(at, "hdr_back")
        assert at.session_state["active_tab"] == "voice"

        # Test Kisan Voice: crop registration slot filling -> auto-navigates to Sell Produce with 500 kg Tomato synced!
        _click_btn(at, "sample_v_1")  # "En kitta 500 kilo tomato irukku. Sell pannanum."
        assert not at.exception
        assert at.session_state["active_tab"] == "sell"
        assert at.session_state["sell_crop_name"] == "Tomato"
        assert at.session_state["sell_qty_kg"] == 500.0
        assert at.session_state["voice_last_result"]["requires_confirmation"] is True

        # Publish listing with explicit confirmation gate
        pub_review_btn = next(b for b in at.button if b.label == "Review & Publish Listing")
        pub_review_btn.click().run()
        assert not at.exception
        assert at.session_state["pending_listing_review"]["quantity_kg"] == 500.0
        _click_btn(at, "confirm_pub_btn")
        assert not at.exception

        # Test Marketplace Agri-Input Inventory -> Add to Cart -> Checkout
        _click_btn(at, "nav_marketplace")
        assert not at.exception
        add_btn = next(b for b in at.button if b.key and b.key.startswith("add_cart_"))
        add_btn.click().run()
        assert not at.exception
        assert len(at.session_state["cart"]) == 1

        # Test Auctions, Orders, Profile
        for nav_key in ["auctions", "orders", "profile", "home"]:
            _click_btn(at, f"nav_{nav_key}")
            assert not at.exception, f"Error on {nav_key}: {at.exception}"

        # Sign out
        _click_btn(at, "sidebar_logout")
        assert at.session_state["user"] is None

        # ------------------------------------------------------------------
        # SESSION 2 (Fresh AppTest simulating App Restart): Verify Persistence + Buyer Flow
        # ------------------------------------------------------------------
        at2 = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at2.run()
        assert not at2.exception

        # Log in as Buyer (suresh_buyer)
        buyer_btns = [b for b in at2.button if b.key and b.key.startswith("demo_login_")]
        buyer_btns[3].click().run()
        assert not at2.exception
        assert at2.session_state["user"]["role"] == "buyer"

        # Verify Marketplace shows the persisted 500 kg Tomato listing created in Session 1
        _click_btn(at2, "nav_marketplace")
        assert not at2.exception
        all_md = "\n".join(m.value for m in at2.markdown)
        assert "500.0 kg" in all_md

        # Verify Auctions & Orders load cleanly for buyer
        _click_btn(at2, "nav_auctions")
        assert not at2.exception
        _click_btn(at2, "nav_orders")
        assert not at2.exception
    finally:
        if tmp_db.exists():
            try:
                tmp_db.unlink()
            except OSError:
                pass
