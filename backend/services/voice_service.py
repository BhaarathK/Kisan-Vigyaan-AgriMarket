"""Kisan Voice — Multilingual Voice-to-Action Application Controller & Groq Whisper/LLM Backend Proxy.

Supports:
- Tamil (ta), English (en), Telugu (te), Malayalam (ml), Kannada (kn), Hindi (hi), Marathi (mr)
- Tamil-English code-switching (Tanglish)
- Allowlisted safe action system (never arbitrary DB/code execution)
- Sensitive action confirmations (create listing, start auction, accept bid, cancel order)
- Backend-only Groq Whisper transcription and optional LLM intent refinement
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple
import requests
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.config import GROQ_API_KEY, GROQ_BASE_URL, GROQ_CHAT_MODEL, GROQ_WHISPER_MODEL
from backend.models import (
    Bid,
    BuyerProfile,
    CropListing,
    Order,
    User,
    VoiceCommandHistory,
)
from backend.schemas import ProfitComparisonRequest
from backend.services.market_price_service import (
    CROP_REGIONAL_MAP,
    get_market_prices,
    normalize_crop_name,
)
from backend.services.profit_service import compare_market_net_profit

logger = logging.getLogger(__name__)

SUPPORTED_VOICE_LANGUAGES = {
    "ta": {"name": "Tamil", "native": "தமிழ்", "bcp47": "ta-IN"},
    "en": {"name": "English", "native": "English", "bcp47": "en-IN"},
    "te": {"name": "Telugu", "native": "తెలుగు", "bcp47": "te-IN"},
    "ml": {"name": "Malayalam", "native": "മലയാളം", "bcp47": "ml-IN"},
    "kn": {"name": "Kannada", "native": "ಕನ್ನಡ", "bcp47": "kn-IN"},
    "hi": {"name": "Hindi", "native": "हिन्दी", "bcp47": "hi-IN"},
    "mr": {"name": "Marathi", "native": "मराठी", "bcp47": "mr-IN"},
}

# Strict Allowlist of Application Actions
ALLOWLISTED_ACTIONS = {
    "navigate_to",
    "search_crop",
    "get_market_prices",
    "compare_markets",
    "get_net_profit_recommendation",
    "create_crop_listing",
    "get_available_buyers",
    "get_bids",
    "start_auction",
    "accept_bid",
    "get_order_status",
    "cancel_order",
    "change_language",
    "go_back",
    "go_home",
    "clarify",
}

PAGE_SYNONYMS = {
    "home": ["home", "dashboard", "main", "முகப்பு", "ஹோம்", "होम", "डैशबोर्ड", "ಮುಖಪುಟ", "హోమ్", "ഹോം"],
    "prices": ["market price", "market prices", "mandi", "rate", "rates", "vilai", "bhav", "விலை", "சந்தை", "मंडी", "भाव", "ధర", "ಬೆಲೆ", "വില"],
    "profit": ["profit", "recommendation", "best market", "adhiga profit", "net profit", "லாபம்", "நல்ல சந்தை", "मुनाफा", "लाभ", "లాభం", "ಲಾಭ", "ലാഭം"],
    "marketplace": ["buyer", "buyers", "find buyer", "marketplace", "inventory", "seeds", "fertilizer", "yaar irukkanga", "வியாபாரி", "வாங்குபவர்", "खरीदार", "కొనుగోలుదారులు", "ಖರೀದಿದಾರರು"],
    "sell": ["sell", "sell produce", "listing", "register crop", "post crop", "sell pannanum", "விற்பனை", "விற்க", "बेचना", "అమ్మకం", "ಮಾರಾಟ", "വിൽപന"],
    "auctions": ["auction", "auctions", "bid", "bids", "offer", "offers", "ஏலம்", "லிலாவ்", "नीलामी", "बोली", "వేలం", "ಹರಾಜು", "ലേലം"],
    "orders": ["order", "orders", "delivery", "payment", "track", "status", "ஆர்டர்", "பணம்", "ऑर्डर", "ఆర్డర్", "ಆರ್ಡರ್", "ഓർഡർ"],
    "voice": ["voice", "assistant", "kisan voice", "குரல்", "वॉइस"],
    "profile": ["profile", "settings", "account", "சுயவிவரம்", "அமைப்புகள்", "प्रोफाइल", "ప్రొఫైల్", "ಪ್ರೊಫೈಲ್", "പ്രൊഫൈൽ"],
}


def detect_script_language(text: str, fallback: str = "en") -> str:
    """Detect Indic language from Unicode script or common Romanized Tamil/Hindi markers."""
    if not text:
        return fallback
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u0D00-\u0D7F]", text):
        return "ml"
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"

    low = text.lower()
    # Tanglish (Tamil-English code-switching) markers
    tanglish_markers = [
        "enakku", "enna", "innaiku", "sollu", "irukku", "irukkanga", "pannanum",
        "kidaikkum", "entha", "evlo", "vandhirukku", "vilai", "kaamikiren", "pakkam",
        "theriyuma", "venum", "kitta", "vikkiren", "yaar", "eppadi", "la ",
    ]
    if any(m in low for m in tanglish_markers):
        return "ta"

    hinglish_markers = ["kitna", "kya", "bechna", "batao", "dikhao", "mera", "mandi bhav"]
    if any(m in low for m in hinglish_markers):
        return "hi"

    return fallback if fallback in SUPPORTED_VOICE_LANGUAGES else "en"


def extract_crop_from_text(text: str) -> Optional[str]:
    low = (text or "").lower()
    for canonical, aliases in CROP_REGIONAL_MAP.items():
        for alias in aliases:
            if alias in low:
                return canonical.title()
    return None


def extract_quantity_kg(text: str) -> Optional[float]:
    low = (text or "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(kilo|kilogram|kg|கிலோ|किलो|quintal|qtl|ton|tonne|टन|குவிண்டால்)", low)
    if not m:
        m_num = re.search(r"\b(\d+(?:\.\d+)?)\b", low)
        if m_num and any(w in low for w in ["sell", "pannanum", "irukku", "register", "list", "profit", "bech"]):
            return float(m_num.group(1))
        return None
    val = float(m.group(1))
    unit = m.group(2)
    if unit in ("quintal", "qtl", "குவிண்டால்"):
        return round(val * 100.0, 2)
    if unit in ("ton", "tonne", "टन"):
        return round(val * 1000.0, 2)
    return round(val, 2)


def extract_price_per_kg(text: str) -> Optional[float]:
    low = (text or "").lower()
    m = re.search(r"(?:rs|₹|rupees|rate|price)\s*(\d+(?:\.\d+)?)", low)
    if m:
        return float(m.group(1))
    return None


def transcribe_audio_with_groq(file_bytes: bytes, filename: str, language: Optional[str] = None) -> Dict[str, Any]:
    """Server-side proxy to Groq Whisper API (keeps GROQ_API_KEY out of frontend)."""
    import os
    api_key = (os.getenv("GROQ_API_KEY") or GROQ_API_KEY or "").strip()
    if not api_key:
        return {
            "available": False,
            "error": "GROQ_API_KEY not configured on server. Using browser speech recognition or text input fallback.",
        }

    url = f"{GROQ_BASE_URL}/audio/transcriptions"
    headers = {"Authorization": f"Bearer {api_key}"}
    files = {"file": (filename or "voice.webm", file_bytes, "audio/webm")}
    data: Dict[str, Any] = {
        "model": GROQ_WHISPER_MODEL,
        "response_format": "verbose_json",
    }
    if language and language in SUPPORTED_VOICE_LANGUAGES:
        data["language"] = language

    try:
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=25)
        if not resp.ok:
            return {"available": True, "error": f"Whisper HTTP {resp.status_code}: {resp.text[:200]}"}
        payload = resp.json()
        text = (payload.get("text") or "").strip()
        detected = payload.get("language") or language or "en"
        return {
            "available": True,
            "transcript": text,
            "detected_language": detect_script_language(text, detected[:2].lower()),
            "provider": "groq-whisper",
        }
    except Exception as exc:
        logger.warning("Groq Whisper error: %s", exc)
        return {"available": True, "error": str(exc)}


def _localized_text(lang: str, templates: Dict[str, str]) -> str:
    return templates.get(lang) or templates["en"]


def _parse_intent_rule_based(transcript: str, lang: str) -> Tuple[str, str, Dict[str, Any]]:
    """Deterministic multilingual + Tanglish intent parser for reliable allowlisted routing."""
    raw = (transcript or "").strip()
    low = raw.lower()

    if len(low) < 2 or low in {"uh", "um", "hmm", "...", "noise"}:
        return "unclear_speech", "clarify", {}

    # 1. Language switch command
    for code, meta in SUPPORTED_VOICE_LANGUAGES.items():
        if any(k in low for k in ["change language", "switch to", "speak in", "மொழி", "भाषा बदल"]):
            if meta["name"].lower() in low or meta["native"] in raw or code in low.split():
                return "change_language", "change_language", {"language": code}
        if low.strip() in {f"tamil", f"english", f"hindi", f"telugu", f"kannada", f"malayalam"}:
            if meta["name"].lower() == low.strip():
                return "change_language", "change_language", {"language": code}

    # 2. Go back / Go home
    if any(k in low for k in ["go back", "back", "previous page", "பின்னால்", "वापस", "मागे"]):
        return "navigation", "go_back", {}
    if any(k in low for k in ["return to home", "go home", "open home", "home page", "முகப்பு", "होम"]):
        return "navigation", "go_home", {}

    crop = extract_crop_from_text(raw)
    qty_kg = extract_quantity_kg(raw)
    price_kg = extract_price_per_kg(raw)

    # 3. Crop registration / sell produce with slots
    sell_triggers = [
        "sell", "pannanum", "vikkiren", "irukku", "list crop", "register crop", "create listing",
        "post crop", "விற்க", "விற்பனை", "बेचना", "अम्म", "మార", "വിൽക്ക",
    ]
    if any(t in low for t in sell_triggers) and (crop or qty_kg):
        return "create_crop_listing", "create_crop_listing", {
            "crop_name": crop,
            "quantity_kg": qty_kg,
            "expected_price_per_kg": price_kg,
        }

    # 4. Net Profit / Smart Market Recommendation
    profit_triggers = [
        "profit", "adhiga profit", "best market", "entha market", "kidaikkum", "recommend market",
        "லாபம்", "நல்ல சந்தை", "मुनाफा", "लाभ", "లాభం", "ಲಾಭ", "ലാഭം",
    ]
    if any(t in low for t in profit_triggers):
        return "net_profit_recommendation", "get_net_profit_recommendation", {
            "crop_name": crop or "Tomato",
            "quantity_kg": qty_kg or 500.0,
        }

    # 5. Buyers & Bids / Reverse Auctions
    if any(t in low for t in ["bid", "bids", "offer", "offers", "highest offer", "vandhirukku", "start an auction", "start auction", "auction"]):
        if "start" in low and "auction" in low:
            return "start_auction", "start_auction", {"crop_name": crop}
        return "check_bids", "get_bids", {"crop_name": crop}

    if any(t in low for t in ["buyer", "buyers", "yaar irukkanga", "find buyer", "வியாபாரி", "खरीदार", "కొనుగోలుదారు", "ಖರೀದಿದಾರ"]):
        return "find_buyers", "get_available_buyers", {"crop_name": crop}

    # 6. Order & Payment Status
    if any(t in low for t in ["order", "delivery", "delivered", "payment", "cancel order", "ஆர்டர்", "பணம்", "ऑर्डर", "ఆర్డర్", "ಆರ್ಡರ್", "ഓർഡർ"]):
        if "cancel" in low:
            return "cancel_order", "cancel_order", {}
        return "order_status", "get_order_status", {}

    # 7. Market Price Queries & Comparison
    price_triggers = [
        "price", "prices", "rate", "rates", "vilai", "bhav", "mandi", "compare", "highest",
        "விலை", "சந்தை", "भाव", "मंडी", "ధర", "ಬೆಲೆ", "വില",
    ]
    if any(t in low for t in price_triggers):
        if "compare" in low or "highest" in low or "which market" in low:
            return "compare_markets", "compare_markets", {"crop_name": crop or "Tomato"}
        if crop:
            return "market_price_query", "get_market_prices", {"crop_name": crop}
        return "navigation", "navigate_to", {"page": "prices"}

    # 8. Explicit Navigation to any page
    for page, keywords in PAGE_SYNONYMS.items():
        if any(kw in low for kw in keywords):
            return "navigation", "navigate_to", {"page": page}

    # 9. Crop-only query -> search crop prices
    if crop:
        return "search_crop", "search_crop", {"crop_name": crop}

    return "unclear_speech", "clarify", {}


def execute_voice_command(
    db: Session,
    transcript: str,
    requested_lang: Optional[str] = None,
    current_page: str = "home",
    user: Optional[User] = None,
    context_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Parse transcript into an allowlisted action, execute authorized backend query, log history, and return response."""
    clean_transcript = (transcript or "").strip()
    detected_lang = detect_script_language(clean_transcript, requested_lang or "en")

    intent, action_name, params = _parse_intent_rule_based(clean_transcript, detected_lang)
    if action_name not in ALLOWLISTED_ACTIONS:
        action_name = "clarify"
        intent = "unclear_speech"

    response_text = ""
    target_page = None
    data_payload: Dict[str, Any] = {}
    requires_confirmation = False
    confirmation_prompt = None
    execution_status = "executed"

    # Execute allowlisted actions safely
    if action_name == "clarify":
        execution_status = "needs_clarification"
        response_text = _localized_text(detected_lang, {
            "ta": "மன்னிக்கவும், உங்கள் குரல் தெளிவாக இல்லை. தயவுசெய்து மீண்டும் சொல்லவும் — உதாரணம்: 'தக்காளி விலை சொல்லு' அல்லது '500 கிலோ தக்காளி விற்க வேண்டும்'.",
            "hi": "क्षमा करें, मुझे स्पष्ट समझ नहीं आया। कृपया फिर से बोलें — जैसे 'टमाटर का मंडी भाव बताओ' या '500 किलो टमाटर बेचना है'।",
            "te": "క్షమించండి, నాకు స్పష్టంగా అర్థం కాలేదు. దయచేసి మళ్ళీ చెప్పండి — ఉదా: 'టమోటా మార్కెట్ ధర చూపించు'.",
            "kn": "ಕ್ಷಮಿಸಿ, ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಹೇಳಿ — ಉದಾ: 'ಟೊಮೆಟೊ ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ತೋರಿಸಿ'.",
            "ml": "ക്ഷമിക്കണം, വ്യക്തമായി മനസ്സിലായില്ല. ദയവായി വീണ്ടും പറയൂ — ഉദാ: 'തക്കാളി മാർക്കറ്റ് വില കാണിക്കൂ'.",
            "en": "Sorry, I did not catch that clearly. Please repeat — for example: 'Show tomato prices', 'Which market gives the highest profit?', or 'I have 500 kg tomato to sell'.",
        })

    elif action_name == "change_language":
        new_lang = params.get("language", "en")
        lang_label = SUPPORTED_VOICE_LANGUAGES.get(new_lang, {}).get("native", new_lang)
        data_payload = {"language": new_lang}
        response_text = _localized_text(new_lang, {
            "ta": f"மொழி {lang_label} ஆக மாற்றப்பட்டது.",
            "hi": f"भाषा {lang_label} में बदल दी गई है।",
            "te": f"భాష {lang_label} కు మార్చబడింది.",
            "kn": f"ಭಾಷೆಯನ್ನು {lang_label} ಗೆ ಬದಲಾಯಿಸಲಾಗಿದೆ.",
            "ml": f"ഭാഷ {lang_label} ആയി മാറ്റി.",
            "en": f"Language switched to {lang_label}.",
        })

    elif action_name == "go_back":
        target_page = "__back__"
        response_text = _localized_text(detected_lang, {
            "ta": "முந்தைய பக்கத்திற்கு செல்கிறேன்.",
            "hi": "पिछले पेज पर जा रहा हूँ।",
            "te": "మునుపటి పేజీకి వెళ్తున్నాను.",
            "kn": "ಹಿಂದಿನ ಪುಟಕ್ಕೆ ಹೋಗುತ್ತಿದ್ದೇನೆ.",
            "ml": "മുൻ പേജിലേക്ക് പോകുന്നു.",
            "en": "Going back to the previous page.",
        })

    elif action_name == "go_home":
        target_page = "home"
        response_text = _localized_text(detected_lang, {
            "ta": "முகப்புப் பக்கத்திற்கு செல்கிறேன்.",
            "hi": "होम पेज पर जा रहा हूँ।",
            "te": "హోమ్ పేజీకి వెళ్తున్నాను.",
            "kn": "ಮುಖಪುಟಕ್ಕೆ ಹೋಗುತ್ತಿದ್ದೇನೆ.",
            "ml": "ഹോം പേജിലേക്ക് പോകുന്നു.",
            "en": "Returning to your home dashboard.",
        })

    elif action_name == "navigate_to":
        target_page = params.get("page", "home")
        response_text = _localized_text(detected_lang, {
            "ta": f"{target_page} பக்கத்தைத் திறக்கிறேன்.",
            "hi": f"{target_page} पेज खोल रहा हूँ।",
            "te": f"{target_page} పేజీని తెరుస్తున్నాను.",
            "kn": f"{target_page} ಪುಟವನ್ನು ತೆರೆಯುತ್ತಿದ್ದೇನೆ.",
            "ml": f"{target_page} പേജ് തുറക്കുന്നു.",
            "en": f"Opening {target_page} for you.",
        })

    elif action_name in ("get_market_prices", "compare_markets", "search_crop"):
        crop = params.get("crop_name") or "Tomato"
        target_page = "prices"
        bundle = get_market_prices(db, crop=crop)
        prices = bundle["prices"]
        data_payload = {"crop": crop, "prices": prices[:6], "is_demo": bundle["is_demo"], "source": bundle["source"]}
        if prices:
            top = max(prices, key=lambda x: x["modal_price_kg"])
            demo_tag = " (Demo data)" if top.get("is_demo") else ""
            response_text = _localized_text(detected_lang, {
                "ta": f"உங்கள் {crop} பயிருக்கான சந்தை விலைகளைக் காட்டுகிறேன். அதிகபட்சமாக {top['market_name']}-ல் கிலோ ₹{top['modal_price_kg']} (குவிண்டால் ₹{top['modal_price_qtl']:.0f}) உள்ளது{demo_tag}.",
                "hi": f"{crop} के ताज़ा मंडी भाव दिखा रहा हूँ। {top['market_name']} में सबसे अधिक ₹{top['modal_price_kg']} प्रति किलो (₹{top['modal_price_qtl']:.0f}/क्विंटल) है{demo_tag}।",
                "te": f"{crop} మార్కెట్ ధరలు చూపిస్తున్నాను. {top['market_name']} లో కిలో ₹{top['modal_price_kg']} (క్వింటాల్ ₹{top['modal_price_qtl']:.0f}) ఉంది{demo_tag}.",
                "kn": f"{crop} ಮಾರುಕಟ್ಟೆ ದರಗಳನ್ನು ತೋರಿಸುತ್ತಿದ್ದೇನೆ. {top['market_name']} ನಲ್ಲಿ ಕೆಜಿಗೆ ₹{top['modal_price_kg']} ಇದೆ{demo_tag}.",
                "ml": f"{crop} മാർക്കറ്റ് വിലകൾ കാണിക്കുന്നു. {top['market_name']} ൽ കിലോ ₹{top['modal_price_kg']} ആണ്{demo_tag}.",
                "en": f"Showing {crop} market prices. Top rate is ₹{top['modal_price_kg']}/kg (₹{top['modal_price_qtl']:.0f}/qtl) at {top['market_name']}{demo_tag}.",
            })
        else:
            response_text = _localized_text(detected_lang, {
                "ta": f"{crop} விலை விவரம் தற்போது கிடைக்கவில்லை.",
                "hi": f"{crop} के भाव अभी उपलब्ध नहीं हैं।",
                "en": f"No market price records found right now for {crop}.",
            })

    elif action_name == "get_net_profit_recommendation":
        crop = params.get("crop_name") or "Tomato"
        qty = params.get("quantity_kg") or 500.0
        target_page = "profit"
        origin = (context_data or {}).get("location") or "Sangli, Maharashtra"
        calc = compare_market_net_profit(
            db,
            ProfitComparisonRequest(crop_name=crop, quantity_kg=qty, origin_location=origin),
        )
        best = calc.get("best_market")
        data_payload = calc
        if best:
            response_text = _localized_text(detected_lang, {
                "ta": f"{qty:.0f} கிலோ {crop} விற்பனைக்கு {best['market_name']} அதிக லாபம் தரும். போக்குவரத்து மற்றும் செலவுகள் போக மதிப்பிடப்பட்ட நிகர லாபம் ₹{best['estimated_net_profit']:,.0f} (கிலோ ₹{best['selling_price_per_kg']}). இது ஒரு மதிப்பீடு மட்டுமே.",
                "hi": f"{qty:.0f} किलो {crop} के लिए {best['market_name']} सबसे अधिक शुद्ध लाभ दे सकता है। खर्च घटाकर अनुमानित लाभ ₹{best['estimated_net_profit']:,.0f} है।",
                "te": f"{qty:.0f} కిలోల {crop} కు {best['market_name']} లో అత్యధిక నికర లాభం ₹{best['estimated_net_profit']:,.0f} అంచనా వేయబడింది.",
                "kn": f"{qty:.0f} ಕೆಜಿ {crop} ಮಾರಾಟಕ್ಕೆ {best['market_name']} ನಲ್ಲಿ ಅಂದಾಜು ನಿವ್ವಳ ಲಾಭ ₹{best['estimated_net_profit']:,.0f} ಸಿಗಬಹುದು.",
                "ml": f"{qty:.0f} കിലോ {crop} വിൽക്കാൻ {best['market_name']} ആണ് കൂടുതൽ ലാഭകരം. ഏകദേശ അറ്റാദായം ₹{best['estimated_net_profit']:,.0f}.",
                "en": f"For {qty:.0f} kg of {crop}, {best['market_name']} gives the highest estimated net profit of ₹{best['estimated_net_profit']:,.0f} after transport and mandi charges (indicative estimate).",
            })
        else:
            response_text = f"Could not compute market profit comparison for {crop}."

    elif action_name == "create_crop_listing":
        target_page = "sell"
        crop = params.get("crop_name")
        qty = params.get("quantity_kg")
        price_kg = params.get("expected_price_per_kg")
        missing = []
        if not crop:
            missing.append("crop name")
        if not qty:
            missing.append("quantity (kg)")
        if not price_kg:
            missing.append("expected price per kg")

        requires_confirmation = True
        execution_status = "needs_confirmation"
        data_payload = {
            "prefill": {
                "crop_name": crop or "Tomato",
                "quantity_kg": qty or "",
                "expected_price_per_kg": price_kg or "",
                "location": (context_data or {}).get("location") or "",
            },
            "missing_fields": missing,
        }
        if missing:
            confirmation_prompt = f"Please fill missing fields ({', '.join(missing)}) and confirm before publishing."
            response_text = _localized_text(detected_lang, {
                "ta": f"விற்பனை படிவத்தைத் திறந்து {crop or 'பயிர்'} ({qty or '?'} கிலோ) நிரப்பியுள்ளேன். மீதமுள்ள {', '.join(missing)} விவரங்களை உள்ளிட்டு உறுதிப்படுத்தவும்.",
                "hi": f"फसल बिक्री फॉर्म खोलकर {crop or 'फसल'} ({qty or '?'} किलो) भर दिया है। कृपया {', '.join(missing)} भरें और पुष्टि करें।",
                "en": f"I opened Sell Produce and prefilled {crop or 'crop'} ({qty or '?'} kg). Please provide {', '.join(missing)} and confirm before publishing.",
            })
        else:
            confirmation_prompt = f"Confirm publishing {qty} kg {crop} at ₹{price_kg}/kg?"
            response_text = _localized_text(detected_lang, {
                "ta": f"{qty} கிலோ {crop} கிலோ ₹{price_kg} விலையில் பதிவு செய்ய தயாராக உள்ளது. வெளியிட உறுதிப்படுத்தவும்.",
                "hi": f"{qty} किलो {crop} (₹{price_kg}/किलो) जोड़ने के लिए तैयार है। प्रकाशित करने की पुष्टि करें।",
                "en": f"Ready to list {qty} kg of {crop} at ₹{price_kg}/kg. Please review and confirm to publish.",
            })

    elif action_name == "get_available_buyers":
        target_page = "marketplace"
        buyers = db.query(BuyerProfile, User).join(User, BuyerProfile.user_id == User.id).all()
        crop_filter = params.get("crop_name")
        buyer_list = []
        for bp, u in buyers:
            if crop_filter and crop_filter.lower() not in (bp.preferred_crops or "").lower():
                continue
            buyer_list.append({
                "id": u.id,
                "name": u.name,
                "business_name": bp.business_name,
                "location": bp.location,
                "preferred_crops": bp.preferred_crops,
                "min_order_kg": bp.min_order_kg,
            })
        data_payload = {"buyers": buyer_list}
        response_text = _localized_text(detected_lang, {
            "ta": f"{len(buyer_list)} சரிபார்க்கப்பட்ட வாங்குபவர்கள் உள்ளனர்.",
            "hi": f"{len(buyer_list)} सत्यापित खरीदार उपलब्ध हैं।",
            "te": f"{len(buyer_list)} కొనుగోలుదారులు అందుబాటులో ఉన్నారు.",
            "kn": f"{len(buyer_list)} ಖರೀದಿದಾರರು ಲಭ್ಯವಿದ್ದಾರೆ.",
            "ml": f"{len(buyer_list)} വാങ്ങുന്നവർ ലഭ്യമാണ്.",
            "en": f"Showing {len(buyer_list)} verified buyers interested in your crops.",
        })

    elif action_name == "get_bids":
        target_page = "auctions"
        bids_q = db.query(Bid, CropListing, User).join(CropListing, Bid.listing_id == CropListing.id).join(User, Bid.buyer_id == User.id)
        if user and user.role == "farmer":
            bids_q = bids_q.filter(CropListing.farmer_id == user.id)
        rows = bids_q.order_by(desc(Bid.offer_price_per_kg)).all()
        bid_items = [
            {
                "bid_id": b.id,
                "listing_id": l.id,
                "crop_name": l.crop_name,
                "buyer_name": u.name,
                "offer_price_per_kg": b.offer_price_per_kg,
                "quantity_kg": b.quantity_kg,
                "status": b.status,
            }
            for b, l, u in rows
        ]
        data_payload = {"bids": bid_items}
        if bid_items:
            top = bid_items[0]
            response_text = _localized_text(detected_lang, {
                "ta": f"மொத்தம் {len(bid_items)} ஏல விலைகள் வந்துள்ளன. அதிகபட்ச விலை {top['buyer_name']} வழங்கிய கிலோ ₹{top['offer_price_per_kg']} ({top['crop_name']}).",
                "hi": f"कुल {len(bid_items)} बोलियाँ प्राप्त हुई हैं। सबसे ऊँची बोली {top['buyer_name']} की ₹{top['offer_price_per_kg']}/किलो है।",
                "en": f"You have {len(bid_items)} active bids. Highest offer is ₹{top['offer_price_per_kg']}/kg from {top['buyer_name']} for {top['crop_name']}.",
            })
        else:
            response_text = _localized_text(detected_lang, {
                "ta": "தற்போது ஏல விலைகள் எதுவும் இல்லை.",
                "hi": "अभी कोई सक्रिय बोली नहीं है।",
                "en": "No bids found yet. Opening the Reverse Auctions page.",
            })

    elif action_name == "start_auction":
        target_page = "auctions"
        requires_confirmation = True
        execution_status = "needs_confirmation"
        crop = params.get("crop_name") or "your produce"
        confirmation_prompt = f"Confirm starting a reverse auction for {crop}?"
        response_text = _localized_text(detected_lang, {
            "ta": f"{crop} ஏலத்தைத் தொடங்குவதற்கு முன் பக்கத்தில் விவரங்களைச் சரிபார்த்து உறுதிப்படுத்தவும்.",
            "hi": f"{crop} की नीलामी शुरू करने से पहले कृपया पुष्टि करें।",
            "en": f"I opened Auctions. Please select your listing for {crop} and confirm to start the auction.",
        })

    elif action_name == "get_order_status":
        target_page = "orders"
        order_q = db.query(Order)
        if user:
            order_q = order_q.filter((Order.buyer_id == user.id) | (Order.seller_id == user.id))
        orders = order_q.order_by(desc(Order.created_at)).limit(5).all()
        order_list = [
            {
                "order_number": o.order_number,
                "title": o.title,
                "status": o.status,
                "total_amount": o.total_amount,
                "payment_status": o.payment.status if o.payment else "pending",
                "delivery_status": o.delivery.status if o.delivery else o.status,
            }
            for o in orders
        ]
        data_payload = {"orders": order_list}
        if order_list:
            latest = order_list[0]
            response_text = _localized_text(detected_lang, {
                "ta": f"உங்கள் சமீபத்திய ஆர்டர் {latest['order_number']} ({latest['title']}) நிலை: {latest['delivery_status']}. கட்டண நிலை: {latest['payment_status']}.",
                "hi": f"आपका नवीनतम ऑर्डर {latest['order_number']} अभी {latest['delivery_status']} स्थिति में है और भुगतान {latest['payment_status']} है।",
                "en": f"Your latest order {latest['order_number']} ({latest['title']}) is '{latest['delivery_status']}' with payment status '{latest['payment_status']}'.",
            })
        else:
            response_text = _localized_text(detected_lang, {
                "ta": "உங்கள் ஆர்டர்கள் எதுவும் இல்லை. ஆர்டர் பக்கத்தைத் திறக்கிறேன்.",
                "hi": "कोई ऑर्डर नहीं मिला। ऑर्डर पेज खोल रहा हूँ।",
                "en": "No orders found yet. Opening My Orders.",
            })

    elif action_name == "cancel_order":
        target_page = "orders"
        requires_confirmation = True
        execution_status = "needs_confirmation"
        confirmation_prompt = "Cancelling an order cannot be undone. Please confirm on the Orders screen."
        response_text = _localized_text(detected_lang, {
            "ta": "ஆர்டரை ரத்து செய்ய உங்கள் ஆர்டர்கள் பக்கத்தில் உறுதிப்படுத்தவும்.",
            "hi": "ऑर्डर रद्द करने से पहले ऑर्डर पेज पर पुष्टि करें।",
            "en": "Opened My Orders. Please select the order and explicitly confirm cancellation.",
        })

    # Persist VoiceCommandHistory audit log
    history = VoiceCommandHistory(
        user_id=user.id if user else None,
        language=detected_lang,
        transcript=clean_transcript,
        detected_intent=intent,
        action_name=action_name,
        params_json=json.dumps(params),
        execution_status=execution_status,
        response_text=response_text,
    )
    db.add(history)
    db.commit()

    return {
        "transcript": clean_transcript,
        "detected_language": detected_lang,
        "intent": intent,
        "action": action_name,
        "params": params,
        "target_page": target_page,
        "requires_confirmation": requires_confirmation,
        "confirmation_prompt": confirmation_prompt,
        "execution_status": execution_status,
        "response_text": response_text,
        "data": data_payload,
    }
