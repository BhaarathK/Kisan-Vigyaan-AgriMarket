import React, { useEffect, useRef, useState } from 'react';
import {
  Mic,
  MicOff,
  Send,
  Volume2,
  VolumeX,
  History,
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  ArrowRight,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';
import { LANGUAGES } from '../../utils/i18n';
import { getSpeechRecognitionCtor, speakText, stopSpeech } from '../../utils/speechUtils';
import { VoiceOrbVisualizer } from './VoiceOrbVisualizer';

const SAMPLE_VOICE_COMMANDS = [
  { label: 'Enakku tomato vilai sollu', lang: 'ta' },
  { label: 'En kitta 500 kilo tomato irukku. Sell pannanum.', lang: 'ta' },
  { label: 'Enakku entha market la adhiga profit kidaikkum?', lang: 'ta' },
  { label: 'Enakku buyers yaar irukkanga?', lang: 'ta' },
  { label: 'En crop ku evlo bids vandhirukku?', lang: 'ta' },
  { label: 'En order status enna?', lang: 'ta' },
  { label: 'Open market prices for onion', lang: 'en' },
  { label: 'Go to auctions', lang: 'en' },
  { label: 'टमाटर का मंडी भाव बताओ', lang: 'hi' },
];

export function KisanVoiceAssistant({ embedded = false, onClose }) {
  const {
    user,
    lang,
    setLang,
    activeTab,
    navigateTo,
    setVoicePrefillListing,
    setVoiceMarketCrop,
    showToast,
  } = useApp();

  const [voiceState, setVoiceState] = useState('idle');
  const [transcript, setTranscript] = useState('');
  const [textInput, setTextInput] = useState('');
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [lastResult, setLastResult] = useState(null);
  const [history, setHistory] = useState([]);

  const recognitionRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);

  const loadHistory = async () => {
    try {
      const rows = await api.getVoiceHistory();
      setHistory(rows);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadHistory();
    return () => stopSpeech();
  }, []);

  const executeVoiceTranscript = async (spokenText, overrideLang = null) => {
    const clean = (spokenText || '').trim();
    if (!clean) {
      setErrorMsg('Could not hear speech clearly. Please tap the mic and repeat, or type your command below.');
      setVoiceState('idle');
      return;
    }

    setErrorMsg('');
    setTranscript(clean);
    setVoiceState('thinking');

    try {
      const location = user?.farmer_profile
        ? `${user.farmer_profile.district}, ${user.farmer_profile.state}`
        : (user?.buyer_profile?.location || 'Sangli, Maharashtra');

      const res = await api.sendVoiceCommand(clean, overrideLang || lang, activeTab, { location });
      setLastResult(res);
      loadHistory();

      if (res.action === 'change_language' && res.data?.language) {
        await setLang(res.data.language);
      }
      if (res.action === 'create_crop_listing' && res.data?.prefill) {
        setVoicePrefillListing(res.data.prefill);
      }
      if ((res.action === 'get_market_prices' || res.action === 'compare_markets' || res.action === 'search_crop') && res.data?.crop) {
        setVoiceMarketCrop(res.data.crop);
      }
      if (res.target_page) {
        navigateTo(res.target_page);
      }

      if (autoSpeak && res.response_text) {
        setVoiceState('speaking');
        speakText(res.response_text, res.detected_language || lang, {
          onEnd: () => setVoiceState('idle'),
          onError: () => setVoiceState('idle'),
        });
      } else {
        setVoiceState('idle');
      }
    } catch (err) {
      setErrorMsg(err.message || 'Voice command processing failed.');
      setVoiceState('idle');
    }
  };

  const stopListening = async () => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try {
        mediaRecorderRef.current.stop();
      } catch {
        // ignore
      }
    }
  };

  const startListening = async () => {
    if (voiceState === 'listening') {
      await stopListening();
      return;
    }

    stopSpeech();
    setErrorMsg('');
    setTranscript('');

    const SpeechRec = getSpeechRecognitionCtor();

    if (SpeechRec) {
      try {
        const rec = new SpeechRec();
        rec.lang = LANGUAGES[lang]?.bcp47 || 'en-IN';
        rec.interimResults = true;
        rec.maxAlternatives = 1;
        let finalText = '';

        rec.onstart = () => setVoiceState('listening');
        rec.onresult = (event) => {
          let combined = '';
          for (let i = 0; i < event.results.length; i++) {
            combined += event.results[i][0].transcript;
            if (event.results[i].isFinal) {
              finalText = combined;
            }
          }
          setTranscript(combined);
        };
        rec.onerror = (evt) => {
          if (evt.error === 'not-allowed' || evt.error === 'service-not-allowed') {
            setErrorMsg('Microphone permission denied. Please enable mic access or type your command below.');
          } else if (evt.error === 'no-speech') {
            setErrorMsg('No speech detected. Please speak clearly near the microphone and try again.');
          } else {
            setErrorMsg(`Speech recognition notice (${evt.error}). You can also type commands below.`);
          }
          setVoiceState('idle');
        };
        rec.onend = () => {
          const spoken = (finalText || '').trim();
          if (spoken) {
            executeVoiceTranscript(spoken);
          } else {
            setVoiceState((prev) => (prev === 'listening' ? 'idle' : prev));
          }
        };
        recognitionRef.current = rec;
        rec.start();
        return;
      } catch {
        // fall through
      }
    }

    if (!navigator.mediaDevices?.getUserMedia) {
      setErrorMsg('Microphone capture is not supported in this browser. Please use the text command input below.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      audioChunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data?.size > 0) audioChunksRef.current.push(e.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        if (blob.size < 500) {
          setVoiceState('idle');
          return;
        }
        setVoiceState('thinking');
        try {
          const tx = await api.transcribeVoice(blob, lang);
          if (tx.transcript) {
            await executeVoiceTranscript(tx.transcript, tx.detected_language);
          } else {
            setErrorMsg(tx.error || 'Could not transcribe audio. Please type your command below.');
            setVoiceState('idle');
          }
        } catch (err) {
          setErrorMsg(err.message);
          setVoiceState('idle');
        }
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setVoiceState('listening');
      setTimeout(() => {
        if (recorder.state === 'recording') recorder.stop();
      }, 6000);
    } catch {
      setErrorMsg('Microphone permission unavailable. Please type your command below.');
      setVoiceState('idle');
    }
  };

  const handleTextSubmit = (e) => {
    e.preventDefault();
    if (!textInput.trim()) return;
    const cmd = textInput.trim();
    setTextInput('');
    executeVoiceTranscript(cmd);
  };

  return (
    <div className="space-y-5 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 flex items-center justify-center">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-extrabold">Kisan Voice — Voice-to-Action Controller</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Tamil, English, Telugu, Malayalam, Kannada, Hindi • Tamil-English code-switching supported
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={lang}
              onChange={(e) => {
                setLang(e.target.value);
                showToast(`Voice language set to ${LANGUAGES[e.target.value]?.nativeName}`);
              }}
              className="px-3 py-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
            >
              {Object.values(LANGUAGES).map((l) => (
                <option key={l.id} value={l.id}>{l.flag} {l.nativeName}</option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => {
                if (autoSpeak) stopSpeech();
                setAutoSpeak((v) => !v);
              }}
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 cursor-pointer"
              title={autoSpeak ? 'Mute voice output' : 'Enable voice output'}
            >
              {autoSpeak ? <Volume2 className="w-4 h-4 text-emerald-600" /> : <VolumeX className="w-4 h-4 text-slate-400" />}
            </button>
          </div>
        </div>

        <div className="flex flex-col items-center text-center py-3">
          <VoiceOrbVisualizer state={voiceState} onClick={startListening} size={embedded ? 140 : 172} />
          <p className="text-xs font-bold mt-2 text-emerald-700 dark:text-emerald-400">
            {voiceState === 'listening'
              ? 'Listening... Speak naturally (tap mic again to stop)'
              : voiceState === 'thinking'
                ? 'Understanding intent & executing action...'
                : voiceState === 'speaking'
                  ? 'Speaking response...'
                  : 'Tap the microphone to speak, or try a command below'}
          </p>

          {transcript && (
            <div className="mt-3 px-4 py-2 rounded-2xl bg-slate-100 dark:bg-slate-800/80 text-sm font-semibold max-w-xl">
              “{transcript}”
            </div>
          )}

          {errorMsg && (
            <div className="mt-3 px-4 py-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-300 text-xs font-semibold flex items-center gap-2 max-w-xl">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}
        </div>

        <form onSubmit={handleTextSubmit} className="mt-3 flex gap-2">
          <input
            type="text"
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            placeholder="Type a voice command (e.g., 'Enakku tomato vilai sollu' or 'En kitta 500 kilo tomato irukku. Sell pannanum.')"
            className="flex-1 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          />
          <button
            type="submit"
            className="px-4 py-3 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-xs flex items-center gap-1.5 cursor-pointer"
          >
            <Send className="w-4 h-4" /> Run
          </button>
          <button
            type="button"
            onClick={startListening}
            className={`px-4 py-3 rounded-xl font-bold text-xs flex items-center gap-1.5 cursor-pointer ${
              voiceState === 'listening'
                ? 'bg-rose-600 text-white'
                : 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800'
            }`}
          >
            {voiceState === 'listening' ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            {voiceState === 'listening' ? 'Stop' : 'Speak'}
          </button>
        </form>

        {lastResult && (
          <div className="mt-4 p-4 rounded-2xl border border-emerald-200 dark:border-emerald-800 bg-emerald-50/70 dark:bg-emerald-950/30 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-extrabold text-emerald-800 dark:text-emerald-300">
                <CheckCircle2 className="w-4 h-4" />
                <span>Action: <code>{lastResult.action}</code> ({lastResult.detected_language?.toUpperCase()})</span>
              </div>
              <button
                type="button"
                onClick={() => speakText(lastResult.response_text, lastResult.detected_language || lang)}
                className="px-2.5 py-1 rounded-lg bg-white dark:bg-slate-900 border border-emerald-300 dark:border-emerald-700 text-xs font-bold flex items-center gap-1 cursor-pointer"
              >
                <Volume2 className="w-3.5 h-3.5 text-emerald-600" /> Replay Voice
              </button>
            </div>
            <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{lastResult.response_text}</p>
            {lastResult.requires_confirmation && (
              <div className="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/50 border border-amber-300 dark:border-amber-800 text-xs font-bold text-amber-800 dark:text-amber-300 flex items-center justify-between gap-2">
                <span>Confirmation Required: {lastResult.confirmation_prompt}</span>
                {lastResult.target_page && (
                  <button
                    type="button"
                    onClick={() => {
                      navigateTo(lastResult.target_page);
                      if (onClose) onClose();
                    }}
                    className="px-3 py-1 rounded-lg bg-amber-600 text-white font-bold flex items-center gap-1 cursor-pointer shrink-0"
                  >
                    Review & Confirm <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            )}
          </div>
        )}

        <div className="mt-4">
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-2">
            Tap to Test Multilingual Voice Commands
          </p>
          <div className="flex flex-wrap gap-2">
            {SAMPLE_VOICE_COMMANDS.map((cmd, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => executeVoiceTranscript(cmd.label, cmd.lang)}
                className="px-3 py-1.5 rounded-full text-xs font-semibold bg-slate-100 dark:bg-slate-800 hover:bg-emerald-100 dark:hover:bg-emerald-900/50 border border-slate-200 dark:border-slate-700 cursor-pointer transition"
              >
                {cmd.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {!embedded && (
        <div className="stitch-card p-5">
          <h3 className="text-sm font-extrabold flex items-center gap-2 mb-3">
            <History className="w-4 h-4 text-emerald-600" /> Voice Command History
          </h3>
          {history.length === 0 ? (
            <p className="text-xs text-slate-500">No commands recorded yet. Try speaking or tapping a sample command above.</p>
          ) : (
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {history.map((h) => (
                <div key={h.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <div className="font-bold">“{h.transcript}”</div>
                    <div className="text-slate-500 mt-0.5">{h.response_text}</div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 font-bold">
                      {h.action_name}
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 font-semibold uppercase">
                      {h.language}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
