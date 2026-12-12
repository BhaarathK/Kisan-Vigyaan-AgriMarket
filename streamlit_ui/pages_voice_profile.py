"""Kisan Voice (ASR/TTS/Allowlisted Actions) & Profile Settings pages (1-to-1 parity with KisanVoiceAssistant.jsx & ProfileSettingsPage.jsx)."""

import json
import streamlit as st
import streamlit.components.v1 as components
from sqlalchemy import desc

from backend.main import _serialize_user
from backend.models import FarmerPreferences, VoiceCommandHistory
from backend.services.voice_service import execute_voice_command, transcribe_audio_with_groq
from streamlit_ui.state import (
    LANGUAGES,
    db_session,
    get_current_db_user,
    navigate_to,
    set_language_pref,
    show_toast,
)

SAMPLE_VOICE_COMMANDS = [
    ("Enakku tomato vilai sollu", "ta"),
    ("En kitta 500 kilo tomato irukku. Sell pannanum.", "ta"),
    ("Enakku entha market la adhiga profit kidaikkum?", "ta"),
    ("Enakku buyers yaar irukkanga?", "ta"),
    ("En crop ku evlo bids vandhirukku?", "ta"),
    ("En order status enna?", "ta"),
    ("Open market prices for onion", "en"),
    ("Go to auctions", "en"),
    ("टमाटर का मंडी भाव बताओ", "hi"),
]


def _render_tts_player(text: str, lang_code: str) -> None:
    """Browser Web Speech TTS player component matching speechUtils.js."""
    bcp47 = LANGUAGES.get(lang_code, LANGUAGES["en"])["bcp47"]
    safe_text = json.dumps(text)
    safe_bcp = json.dumps(bcp47)
    safe_lang = json.dumps(lang_code)
    components.html(
        f"""
        <div style="font-family:sans-serif;display:flex;align-items:center;gap:8px;">
          <button onclick="speakNow()" style="padding:6px 12px;border-radius:8px;border:1px solid #059669;background:#ECFDF5;color:#065F46;font-weight:700;cursor:pointer;">
            🔊 Speak / Replay Voice
          </button>
          <button onclick="window.speechSynthesis && window.speechSynthesis.cancel()" style="padding:6px 10px;border-radius:8px;border:1px solid #CBD5E1;background:#FFFFFF;cursor:pointer;">
            ⏹ Stop
          </button>
        </div>
        <script>
        function speakNow() {{
          if (!('speechSynthesis' in window)) return;
          window.speechSynthesis.cancel();
          const u = new SpeechSynthesisUtterance({safe_text});
          u.lang = {safe_bcp};
          u.rate = 0.95;
          const voices = window.speechSynthesis.getVoices();
          const v = voices.find(x => x.lang.toLowerCase() === {safe_bcp}.toLowerCase())
                 || voices.find(x => x.lang.toLowerCase().startsWith({safe_lang}));
          if (v) u.voice = v;
          window.speechSynthesis.speak(u);
        }}
        speakNow();
        </script>
        """,
        height=46,
    )


def run_voice_command_and_apply(transcript: str, override_lang: str = None, redirect_now: bool = True) -> None:
    clean = (transcript or "").strip()
    if not clean:
        st.warning("Could not hear speech clearly. Please record again or type your command.")
        return

    user = st.session_state.user
    lang_use = override_lang or st.session_state.lang
    location = "Sangli, Maharashtra"
    if user and user.get("farmer_profile"):
        location = f"{user['farmer_profile']['district']}, {user['farmer_profile']['state']}"
    elif user and user.get("buyer_profile"):
        location = user["buyer_profile"].get("location") or location

    with db_session() as db:
        db_user = get_current_db_user(db)
        res = execute_voice_command(
            db=db,
            transcript=clean,
            requested_lang=lang_use,
            current_page=st.session_state.active_tab,
            user=db_user,
            context_data={"location": location},
        )

    st.session_state.voice_transcript = clean
    st.session_state.voice_last_result = res
    st.session_state.voice_banner_active = True

    if res.get("action") == "change_language" and res.get("data", {}).get("language"):
        set_language_pref(res["data"]["language"])
    if res.get("action") == "create_crop_listing" and res.get("data", {}).get("prefill"):
        st.session_state.voice_prefill_listing = res["data"]["prefill"]
    if res.get("action") in ("get_market_prices", "compare_markets", "search_crop") and res.get("data", {}).get("crop"):
        st.session_state.voice_market_crop = res["data"]["crop"]
    if res.get("action") == "get_net_profit_recommendation" and res.get("params"):
        st.session_state.voice_profit_params = res["params"]

    if redirect_now and res.get("target_page"):
        navigate_to(res["target_page"])


def render_voice_page() -> None:
    user = st.session_state.user
    lang = st.session_state.lang

    st.subheader("🎙️ Kisan Voice — Multilingual Voice-to-Action Controller")
    st.caption("Tamil, English, Telugu, Malayalam, Kannada, Hindi, Marathi • Tamil-English code-switching supported.")

    c_lang, c_auto = st.columns([2, 1])
    with c_lang:
        lang_keys = list(LANGUAGES.keys())
        cur_idx = lang_keys.index(lang) if lang in lang_keys else 0
        sel_lang = st.selectbox(
            "Voice Language",
            lang_keys,
            index=cur_idx,
            format_func=lambda k: f"{LANGUAGES[k]['flag']} {LANGUAGES[k]['nativeName']} ({LANGUAGES[k]['name']})",
            key="voice_lang_select",
        )
        if sel_lang != lang:
            set_language_pref(sel_lang)
            show_toast(f"Voice language set to {LANGUAGES[sel_lang]['nativeName']}")
            st.rerun()
    with c_auto:
        st.write("")
        st.session_state.voice_auto_speak = st.checkbox("🔊 Auto-Speak TTS Response", value=st.session_state.get("voice_auto_speak", True))

    # Microphone Audio Input (server-side Groq Whisper transcription)
    audio_val = st.audio_input("🎤 Tap to Record Voice Command (Whisper ASR)")
    if audio_val is not None:
        audio_bytes = audio_val.getvalue()
        sig = f"{len(audio_bytes)}_{hash(audio_bytes[:64])}"
        if st.session_state.get("last_audio_sig") != sig:
            st.session_state.last_audio_sig = sig
            tx = transcribe_audio_with_groq(audio_bytes, "voice.wav", language=st.session_state.lang)
            if tx.get("transcript"):
                run_voice_command_and_apply(tx["transcript"], override_lang=tx.get("detected_language"))
                st.rerun()
            else:
                st.warning(tx.get("error") or "Microphone audio recorded. Configure GROQ_API_KEY in secrets for server Whisper ASR, or use Browser Mic / Text input below.")

    # Browser Web Speech API Mic fallback (works directly in Chrome/Edge without GROQ_API_KEY!)
    with st.expander("🌐 Browser Live Microphone (Web Speech API — No API Key Needed)"):
        bcp47 = LANGUAGES.get(st.session_state.lang, LANGUAGES["en"])["bcp47"]
        components.html(
            f"""
            <div style="font-family:sans-serif;display:flex;align-items:center;gap:10px;">
              <button id="recBtn" onclick="toggleRec()" style="padding:8px 14px;border-radius:10px;border:none;background:#1B4332;color:#fff;font-weight:700;cursor:pointer;">
                🎤 Start Browser Mic ({bcp47})
              </button>
              <span id="out" style="font-size:13px;color:#334155;">Tap button, speak, then copy/paste below if needed.</span>
            </div>
            <script>
            function toggleRec() {{
              const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
              if (!SR) {{
                document.getElementById('out').innerText = 'Web Speech API not supported in this browser; use Record or Text input.';
                return;
              }}
              const r = new SR();
              r.lang = {json.dumps(bcp47)};
              document.getElementById('out').innerText = 'Listening...';
              r.onresult = (e) => {{
                const txt = e.results[0][0].transcript;
                document.getElementById('out').innerText = 'Heard: "' + txt + '"';
                if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(()=>{{}});
              }};
              r.onerror = (e) => {{ document.getElementById('out').innerText = 'Mic error: ' + e.error; }};
              r.start();
            }}
            </script>
            """,
            height=54,
        )

    # Text Command Fallback
    with st.form("voice_text_form"):
        tc1, tc2 = st.columns([5, 1])
        with tc1:
            txt_cmd = st.text_input(
                "Type a voice command",
                placeholder="e.g., 'Enakku tomato vilai sollu' or 'En kitta 500 kilo tomato irukku. Sell pannanum.'",
                label_visibility="collapsed",
            )
        with tc2:
            run_clicked = st.form_submit_button("▶ Run", type="primary", use_container_width=True)
        if run_clicked and txt_cmd.strip():
            run_voice_command_and_apply(txt_cmd.strip(), redirect_now=True)
            st.rerun()

    # Last Result Card
    res = st.session_state.get("voice_last_result")
    if res:
        with st.container(border=True):
            st.markdown(f"**Transcript:** “{res['transcript']}”")
            st.success(f"**Action:** `{res['action']}` ({res['detected_language'].upper()})  \n{res['response_text']}")
            if st.session_state.get("voice_auto_speak", True) and res.get("response_text"):
                _render_tts_player(res["response_text"], res.get("detected_language") or st.session_state.lang)

            act_cols = st.columns(2)
            if res.get("target_page"):
                btn_label = "⚠️ Review & Confirm" if res.get("requires_confirmation") else f"➡ Open {res['target_page'].title()}"
                with act_cols[0]:
                    if st.button(btn_label, type="primary", key="voice_open_target", use_container_width=True):
                        navigate_to(res["target_page"])
                        st.rerun()
            if res.get("requires_confirmation"):
                with act_cols[1]:
                    st.warning(res.get("confirmation_prompt") or "Confirmation required.")

    # Quick Multilingual Test Chips
    st.markdown("**Tap to Test Multilingual Voice Commands**")
    chip_cols = st.columns(3)
    for idx, (cmd_txt, cmd_lang) in enumerate(SAMPLE_VOICE_COMMANDS):
        with chip_cols[idx % 3]:
            if st.button(cmd_txt, key=f"sample_v_{idx}", use_container_width=True):
                run_voice_command_and_apply(cmd_txt, override_lang=cmd_lang, redirect_now=True)
                st.rerun()

    st.divider()
    st.subheader("🕒 Voice Command History")
    with db_session() as db:
        hq = db.query(VoiceCommandHistory)
        if user:
            hq = hq.filter(VoiceCommandHistory.user_id == user["id"])
        hist_rows = hq.order_by(desc(VoiceCommandHistory.created_at)).limit(25).all()
        if not hist_rows:
            st.caption("No commands recorded yet. Try speaking or tapping a sample command above.")
        else:
            for h in hist_rows:
                with st.container(border=True):
                    st.markdown(f"**“{h.transcript}”** — `{h.action_name}` (`{h.language.upper()}` / `{h.execution_status}`)")
                    st.caption(h.response_text)


def render_profile_page() -> None:
    user = st.session_state.user
    lang = st.session_state.lang

    st.subheader(f"{user.get('avatar', '👨‍🌾')} Profile & Preferences")
    st.caption(f"Account Role: **{user['role'].upper()}** • Username: `{user['username']}`")

    fp = user.get("farmer_profile") or {}
    bp = user.get("buyer_profile") or {}
    prefs = user.get("preferences") or {}

    with st.form("profile_settings_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            name = st.text_input("Full Name", value=user.get("name", ""))
            state = st.text_input("State", value=fp.get("state") or bp.get("state") or "Maharashtra")
        with c2:
            phone = st.text_input("Mobile Number", value=user.get("phone", ""))
            district = st.text_input("District", value=fp.get("district") or bp.get("district") or "Sangli")
        with c3:
            email = st.text_input("Email", value=user.get("email") or "")

        if user["role"] == "farmer":
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                village = st.text_input("Village", value=fp.get("village", ""))
            with fc2:
                primary_crops = st.text_input("Primary Crops", value=fp.get("primary_crops", ""))
            with fc3:
                acreage = st.text_input("Farm Acreage", value=fp.get("acreage", ""))
            business_name = None
            preferred_crops = None
        else:
            bc1, bc2 = st.columns(2)
            with bc1:
                business_name = st.text_input("Business Name", value=bp.get("business_name", ""))
            with bc2:
                preferred_crops = st.text_input("Preferred Crops", value=bp.get("preferred_crops", ""))
            village = primary_crops = acreage = None

        st.divider()
        st.markdown("**🎛️ Language, Theme & Transport Defaults**")
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            lang_keys = list(LANGUAGES.keys())
            cur_idx = lang_keys.index(lang) if lang in lang_keys else 0
            new_lang = st.selectbox(
                "Preferred Language (UI + Kisan Voice)",
                lang_keys,
                index=cur_idx,
                format_func=lambda k: f"{LANGUAGES[k]['flag']} {LANGUAGES[k]['nativeName']}",
            )
        with sc2:
            transport_rate = st.number_input("Default Transport Rate (₹/km)", min_value=0.0, value=float(prefs.get("transport_rate_per_km", 18.0) or 18.0))
        with sc3:
            new_theme = st.selectbox("Theme", ["light", "dark"], index=0 if st.session_state.theme == "light" else 1)

        if st.form_submit_button("💾 Save Profile & Preferences", type="primary"):
            with db_session() as db:
                u = get_current_db_user(db)
                if u:
                    if name.strip():
                        u.name = name.strip()
                    digits = "".join(ch for ch in phone if ch.isdigit())[-10:]
                    if len(digits) == 10:
                        u.phone = digits
                    u.email = email
                    if u.role == "farmer" and u.farmer_profile:
                        u.farmer_profile.state = state
                        u.farmer_profile.district = district
                        u.farmer_profile.village = village or ""
                        u.farmer_profile.primary_crops = primary_crops or ""
                        u.farmer_profile.acreage = acreage or ""
                    elif u.role == "buyer" and u.buyer_profile:
                        u.buyer_profile.state = state
                        u.buyer_profile.district = district
                        u.buyer_profile.business_name = business_name or ""
                        u.buyer_profile.preferred_crops = preferred_crops or ""
                    if not u.preferences:
                        u.preferences = FarmerPreferences(user_id=u.id)
                    u.preferences.preferred_language = new_lang
                    u.preferences.default_state = state
                    u.preferences.default_district = district
                    u.preferences.default_location = f"{district}, {state}"
                    u.preferences.transport_rate_per_km = float(transport_rate)
                    u.preferences.theme = new_theme
                    db.commit()
                    db.refresh(u)
                    st.session_state.user = _serialize_user(u)
                    st.session_state.lang = new_lang
                    st.session_state.theme = new_theme
            show_toast("Profile and preferences saved!")
            st.rerun()
