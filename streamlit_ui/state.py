"""Shared session state, theme/i18n helpers, and backend service bridge for Streamlit UI."""

import os
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

import streamlit as st


def _sync_streamlit_secrets_to_env() -> None:
    """Propagate Streamlit Community Cloud secrets into os.environ before importing backend.config."""
    try:
        secrets_obj = st.secrets
        for key in (
            "AUTH_SECRET_KEY",
            "DATABASE_URL",
            "GROQ_API_KEY",
            "GROQ_BASE_URL",
            "GROQ_WHISPER_MODEL",
            "GROQ_CHAT_MODEL",
            "DATA_GOV_IN_API_KEY",
            "AGMARKNET_RESOURCE_ID",
            "ENAM_API_URL",
            "ENAM_API_KEY",
            "MAX_UPLOAD_SIZE_MB",
        ):
            if key in secrets_obj and not os.environ.get(key):
                os.environ[key] = str(secrets_obj[key])
    except Exception:
        # st.secrets raises if no secrets.toml exists locally; .env handles local config.
        pass


_sync_streamlit_secrets_to_env()

from backend.auth import create_access_token, decode_access_token, hash_password, verify_password  # noqa: E402
from backend.database import SessionLocal, init_db  # noqa: E402
from backend.models import (  # noqa: E402
    FarmerPreferences,
    FarmerProfile,
    BuyerProfile,
    Notification,
    User,
)
from backend.seed import seed_database  # noqa: E402
from backend.main import _serialize_user  # noqa: E402

LANGUAGES: Dict[str, Dict[str, str]] = {
    "en": {"id": "en", "bcp47": "en-IN", "name": "English", "nativeName": "English", "flag": "🌐"},
    "ta": {"id": "ta", "bcp47": "ta-IN", "name": "Tamil", "nativeName": "தமிழ்", "flag": "🌴"},
    "hi": {"id": "hi", "bcp47": "hi-IN", "name": "Hindi", "nativeName": "हिन्दी", "flag": "🇮🇳"},
    "te": {"id": "te", "bcp47": "te-IN", "name": "Telugu", "nativeName": "తెలుగు", "flag": "🌾"},
    "ml": {"id": "ml", "bcp47": "ml-IN", "name": "Malayalam", "nativeName": "മലയാളം", "flag": "🌴"},
    "kn": {"id": "kn", "bcp47": "kn-IN", "name": "Kannada", "nativeName": "ಕನ್ನಡ", "flag": "🌻"},
    "mr": {"id": "mr", "bcp47": "mr-IN", "name": "Marathi", "nativeName": "मराठी", "flag": "🚩"},
}

UI_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "home": "Home",
        "prices": "Market Prices",
        "profit": "Profit Advisor",
        "marketplace": "Marketplace & Inventory",
        "sell": "Sell Produce",
        "auctions": "Auctions",
        "orders": "My Orders",
        "voice": "Kisan Voice",
        "profile": "Profile & Settings",
        "subtitle": "AgriMarket & Voice AI Platform",
    },
    "ta": {
        "home": "முகப்பு",
        "prices": "சந்தை விலைகள்",
        "profit": "லாப ஆலோசகர்",
        "marketplace": "சந்தை & சரக்குகள்",
        "sell": "பயிர் விற்பனை",
        "auctions": "ஏல சந்தை",
        "orders": "என் ஆர்டர்கள்",
        "voice": "கிசான் குரல்",
        "profile": "சுயவிவரம் & அமைப்புகள்",
        "subtitle": "வேளாண் சந்தை & AI குரல் தளம்",
    },
    "hi": {
        "home": "होम",
        "prices": "मंडी भाव",
        "profit": "मुनाफा सलाहकार",
        "marketplace": "बाजार व इन्वेंटरी",
        "sell": "फसल बेचें",
        "auctions": "नीलामी",
        "orders": "मेरे ऑर्डर",
        "voice": "किसान वॉइस",
        "profile": "प्रोफाइल व सेटिंग्स",
        "subtitle": "एग्रीमार्केट व वॉइस एआई प्लेटफॉर्म",
    },
    "te": {
        "home": "హోమ్",
        "prices": "మార్కెట్ ధరలు",
        "profit": "లాభ సలహాదారు",
        "marketplace": "మార్కెట్ & ఇన్వెంటరీ",
        "sell": "పంట అమ్మకం",
        "auctions": "వేలం",
        "orders": "నా ఆర్డర్లు",
        "voice": "కిసాన్ వాయిస్",
        "profile": "ప్రొఫైల్ & సెట్టింగ్స్",
        "subtitle": "అగ్రిమార్కెట్ & వాయిస్ AI",
    },
    "kn": {
        "home": "ಮುಖಪುಟ",
        "prices": "ಮಾರುಕಟ್ಟೆ ದರ",
        "profit": "ಲಾಭ ಸಲಹೆಗಾರ",
        "marketplace": "ಮಾರುಕಟ್ಟೆ & ದಾಸ್ತಾನು",
        "sell": "ಬೆಳೆ ಮಾರಾಟ",
        "auctions": "ಹರಾಜು",
        "orders": "ನನ್ನ ಆರ್ಡರ್‌ಗಳು",
        "voice": "ಕಿಸಾನ್ ವಾಯ್ಸ್",
        "profile": "ಪ್ರೊಫೈಲ್ & ಸೆట్టిಂಗ್ಸ್",
        "subtitle": "ಅಗ್ರಿಮಾರ್ಕೆಟ್ ಮತ್ತು ವಾಯ್ಸ್ AI",
    },
    "ml": {
        "home": "ഹോം",
        "prices": "മാർക്കറ്റ് വില",
        "profit": "ലാഭ ഉപദേഷ്ടാവ്",
        "marketplace": "മാർക്കറ്റ് & ഇൻവെന്ററി",
        "sell": "വിള വിൽപന",
        "auctions": "ലേലം",
        "orders": "എന്റെ ഓർഡറുകൾ",
        "voice": "കിസാൻ വോയ്സ്",
        "profile": "പ്രൊഫൈൽ & ക്രമീകരണങ്ങൾ",
        "subtitle": "അഗ്രിമാർക്കറ്റ് & വോയ്സ് AI",
    },
    "mr": {
        "home": "होम",
        "prices": "बाजार भाव",
        "profit": "नफा सल्लागार",
        "marketplace": "बाजारपेठ व साठा",
        "sell": "पीक विक्री",
        "auctions": "लिलाव",
        "orders": "माझ्या ऑर्डर",
        "voice": "किसान व्हॉइस",
        "profile": "प्रोफाइल व सेटिंग्ज",
        "subtitle": "अ‍ॅग्रीमार्केट आणि व्हॉइस एआय",
    },
}

NAV_KEYS = ["home", "prices", "profit", "marketplace", "sell", "auctions", "orders", "voice", "profile"]


def get_nav_label(lang: str, key: str) -> str:
    return UI_LABELS.get(lang, UI_LABELS["en"]).get(key, UI_LABELS["en"].get(key, key))


@st.cache_resource
def ensure_db_ready() -> bool:
    """Initialize SQLite schema and seed demo data once per server process."""
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    return True


@contextmanager
def db_session():
    ensure_db_ready()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_session_state() -> None:
    ensure_db_ready()
    defaults = {
        "auth_token": "",
        "user": None,
        "active_tab": "home",
        "nav_history": ["home"],
        "lang": "en",
        "theme": "light",
        "cart": [],
        "voice_prefill_listing": None,
        "voice_market_crop": "",
        "voice_profit_params": None,
        "voice_last_result": None,
        "voice_banner_active": False,
        "voice_transcript": "",
        "voice_auto_speak": True,
        "toast_msg": None,
        "toast_type": "success",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def show_toast(message: str, toast_type: str = "success") -> None:
    st.session_state.toast_msg = message
    st.session_state.toast_type = toast_type


def consume_toast() -> None:
    msg = st.session_state.get("toast_msg")
    if msg:
        ttype = st.session_state.get("toast_type", "success")
        if ttype == "error":
            st.error(msg)
        else:
            st.success(msg)
        st.session_state.toast_msg = None


def navigate_to(page: str) -> None:
    if page == "__back__":
        hist = st.session_state.get("nav_history", ["home"])
        if len(hist) <= 1:
            st.session_state.active_tab = "home"
            st.session_state.nav_history = ["home"]
        else:
            hist = hist[:-1]
            st.session_state.nav_history = hist
            st.session_state.active_tab = hist[-1]
        return
    if page in NAV_KEYS:
        st.session_state.active_tab = page
        hist = st.session_state.get("nav_history", ["home"])
        if not hist or hist[-1] != page:
            st.session_state.nav_history = (hist + [page])[-15:]


def get_current_db_user(db) -> Optional[User]:
    token = st.session_state.get("auth_token")
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        st.session_state.auth_token = ""
        st.session_state.user = None
        return None
    user = db.query(User).filter(User.id == payload.get("sub"), User.is_active == True).first()  # noqa: E712
    if user:
        st.session_state.user = _serialize_user(user)
    return user


def refresh_current_user() -> Optional[Dict[str, Any]]:
    with db_session() as db:
        u = get_current_db_user(db)
        return _serialize_user(u) if u else None


def login_user(identifier: str, password: str) -> Dict[str, Any]:
    ident = (identifier or "").strip().lower()
    digits = "".join(ch for ch in ident if ch.isdigit())[-10:]
    with db_session() as db:
        user = db.query(User).filter(
            (User.username == ident)
            | (User.email == ident)
            | (User.phone == (digits if len(digits) == 10 else ident))
        ).first()
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("Invalid credentials. Please check your username/phone and password.")
        token = create_access_token(user)
        serialized = _serialize_user(user)
        st.session_state.auth_token = token
        st.session_state.user = serialized
        if serialized.get("preferences", {}).get("preferred_language"):
            st.session_state.lang = serialized["preferences"]["preferred_language"]
        return serialized


def signup_user(payload: Dict[str, Any]) -> Dict[str, Any]:
    import secrets

    phone_digits = "".join(ch for ch in (payload.get("phone") or "") if ch.isdigit())[-10:]
    if len(phone_digits) < 10:
        raise ValueError("Enter a valid 10-digit mobile number.")
    name = (payload.get("name") or "").strip()
    if len(name) < 2:
        raise ValueError("Full name must be at least 2 characters.")
    password = payload.get("password") or ""
    if len(password) < 4:
        raise ValueError("Password must be at least 4 characters.")

    role = payload.get("role", "farmer")
    username = (payload.get("username") or f"{role}_{phone_digits[-4:]}_{secrets.token_hex(2)}").strip().lower()

    with db_session() as db:
        existing = db.query(User).filter((User.username == username) | (User.phone == phone_digits)).first()
        if existing:
            raise ValueError("Username or mobile number is already registered.")

        user = User(
            role=role,
            name=name,
            username=username,
            phone=phone_digits,
            email=payload.get("email") or f"{username}@kisanmarket.in",
            password_hash=hash_password(password),
            avatar="🏢" if role == "buyer" else "👨‍🌾",
        )
        db.add(user)
        db.flush()

        state_val = payload.get("state") or "Maharashtra"
        district_val = payload.get("district") or "Sangli"
        if role == "farmer":
            db.add(FarmerProfile(
                user_id=user.id,
                state=state_val,
                district=district_val,
                village=payload.get("village") or district_val,
                primary_crops=payload.get("primary_crops") or "Tomato, Onion",
                acreage=payload.get("acreage") or "5.0 Acres",
            ))
        else:
            db.add(BuyerProfile(
                user_id=user.id,
                business_name=payload.get("business_name") or f"{name} Agro Traders",
                business_type=payload.get("business_type") or "Wholesale Mandi Trader",
                gst_license=payload.get("gst_license") or "",
                state=state_val,
                district=district_val,
                location=f"{district_val}, {state_val}",
                preferred_crops=payload.get("preferred_crops") or "Tomato, Onion, Rice, Cotton",
            ))

        pref_lang = payload.get("preferred_language") or st.session_state.get("lang", "en")
        db.add(FarmerPreferences(
            user_id=user.id,
            preferred_language=pref_lang,
            default_location=f"{district_val}, {state_val}",
            default_state=state_val,
            default_district=district_val,
        ))
        db.commit()
        db.refresh(user)
        token = create_access_token(user)
        serialized = _serialize_user(user)
        st.session_state.auth_token = token
        st.session_state.user = serialized
        st.session_state.lang = pref_lang
        return serialized


def logout_user() -> None:
    st.session_state.auth_token = ""
    st.session_state.user = None
    st.session_state.active_tab = "home"
    st.session_state.nav_history = ["home"]


def set_language_pref(new_lang: str) -> None:
    st.session_state.lang = new_lang
    if st.session_state.get("auth_token"):
        with db_session() as db:
            u = get_current_db_user(db)
            if u:
                if not u.preferences:
                    u.preferences = FarmerPreferences(user_id=u.id)
                u.preferences.preferred_language = new_lang
                db.commit()
                db.refresh(u)
                st.session_state.user = _serialize_user(u)


def add_to_cart(product: Dict[str, Any], qty: int = 1) -> None:
    cart: List[Dict[str, Any]] = list(st.session_state.get("cart", []))
    found = False
    for item in cart:
        if item["id"] == product["id"]:
            item["quantity"] += qty
            found = True
            break
    if not found:
        cart.append({**product, "quantity": qty})
    st.session_state.cart = cart
    show_toast(f"Added {product['name']} to cart")


def get_unread_notifications(user_id: int) -> List[Dict[str, Any]]:
    with db_session() as db:
        rows = (
            db.query(Notification)
            .filter(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(30)
            .all()
        )
        return [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else "",
            }
            for n in rows
        ]


def mark_all_notifications_read(user_id: int) -> None:
    with db_session() as db:
        db.query(Notification).filter(Notification.user_id == user_id, Notification.is_read == False).update({"is_read": True})  # noqa: E712
        db.commit()


def apply_custom_theme_css() -> None:
    is_dark = st.session_state.get("theme", "light") == "dark"
    bg = "#080D1A" if is_dark else "#F8FAF9"
    card_bg = "#0F172A" if is_dark else "#FFFFFF"
    border = "#1E293B" if is_dark else "#E2E8F0"
    text = "#F8FAFC" if is_dark else "#0B1C30"
    muted = "#94A3B8" if is_dark else "#64748B"

    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {bg};
            color: {text};
        }}
        .kv-hero {{
            background: linear-gradient(135deg, #012D1D 0%, #1B4332 55%, #0F5132 100%);
            color: #FFFFFF;
            padding: 1.5rem;
            border-radius: 1.25rem;
            margin-bottom: 1rem;
        }}
        .kv-card {{
            background: {card_bg};
            border: 1px solid {border};
            border-radius: 1rem;
            padding: 1rem 1.15rem;
            margin-bottom: 0.75rem;
        }}
        .kv-muted {{
            color: {muted};
            font-size: 0.82rem;
        }}
        .kv-badge-demo {{
            display: inline-block;
            background: #FEF3C7;
            color: #92400E;
            border: 1px solid #FCD34D;
            font-size: 0.7rem;
            font-weight: 800;
            padding: 2px 8px;
            border-radius: 999px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
