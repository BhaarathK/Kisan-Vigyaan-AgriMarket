import { LANGUAGES } from './i18n';

export function isTTSSupported() {
  return typeof window !== 'undefined' && 'speechSynthesis' in window;
}

export function stopSpeech() {
  if (isTTSSupported()) {
    window.speechSynthesis.cancel();
  }
}

export function speakText(text, lang = 'en', options = {}) {
  if (!isTTSSupported() || !text) {
    if (options.onEnd) options.onEnd();
    return;
  }

  stopSpeech();
  const clean = text.replace(/[•|→←#*`_]/g, ' ').replace(/\s+/g, ' ').trim();
  const utter = new SpeechSynthesisUtterance(clean);
  const bcp47 = LANGUAGES[lang]?.bcp47 || 'en-IN';
  utter.lang = bcp47;
  utter.rate = options.rate || 0.95;

  const voices = window.speechSynthesis.getVoices();
  const exact = voices.find((v) => v.lang.toLowerCase() === bcp47.toLowerCase())
    || voices.find((v) => v.lang.toLowerCase().startsWith(lang));
  if (exact) utter.voice = exact;

  if (options.onStart) utter.onstart = options.onStart;
  if (options.onEnd) utter.onend = options.onEnd;
  if (options.onError) utter.onerror = options.onError;

  window.speechSynthesis.speak(utter);
}

export function getSpeechRecognitionCtor() {
  if (typeof window === 'undefined') return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}
