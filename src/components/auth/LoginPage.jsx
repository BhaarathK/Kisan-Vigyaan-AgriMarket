import React, { useEffect, useState } from 'react';
import { Sprout, Building2, LogIn, UserPlus, ShieldCheck, Globe, Sun, Moon } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';
import { LANGUAGES } from '../../utils/i18n';

export function LoginPage() {
  const { login, signup, lang, setLang, theme, toggleTheme, showToast } = useApp();
  const [mode, setMode] = useState('login');
  const [role, setRole] = useState('farmer');
  const [demoUsers, setDemoUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [identifier, setIdentifier] = useState('ramesh_patil');
  const [password, setPassword] = useState('kisan123');

  const [form, setForm] = useState({
    name: '',
    username: '',
    phone: '',
    password: '',
    state: 'Tamil Nadu',
    district: 'Coimbatore',
    village: '',
    primary_crops: 'Tomato, Onion',
    acreage: '4.5 Acres',
    business_name: '',
    business_type: 'Wholesale Mandi Trader',
    gst_license: '',
    preferred_crops: 'Tomato, Onion, Rice',
  });

  useEffect(() => {
    api.demoAccounts().then(setDemoUsers).catch(() => {});
  }, []);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const u = await login(identifier, password);
      showToast(`Welcome back, ${u.name}!`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleQuickDemoLogin = async (u) => {
    setError('');
    setLoading(true);
    try {
      const pw = u.role === 'buyer' ? 'buyer123' : 'kisan123';
      const logged = await login(u.username, pw);
      showToast(`Signed in as ${logged.name} (${logged.role})`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const u = await signup({
        ...form,
        role,
        preferred_language: lang,
      });
      showToast(`Account created for ${u.name}!`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-center items-center p-4 sm:p-6 bg-[#F8FAF9] dark:bg-[#080D1A]">
      <div className="w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        <div className="lg:col-span-5 rounded-3xl p-7 bg-gradient-to-br from-[#012D1D] via-[#1B4332] to-[#0B3B2B] text-white flex flex-col justify-between shadow-xl">
          <div>
            <div className="flex items-center justify-between gap-2 mb-6">
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-2xl bg-emerald-400/20 border border-emerald-300/30 flex items-center justify-center">
                  <Sprout className="w-6 h-6 text-emerald-300" />
                </div>
                <div>
                  <h1 className="text-lg font-extrabold tracking-tight">KISAN VIGYAAN</h1>
                  <p className="text-xs text-emerald-200 font-medium">AgriMarket & Voice AI Platform</p>
                </div>
              </div>
              <button
                onClick={toggleTheme}
                className="p-2 rounded-xl bg-white/10 hover:bg-white/20 cursor-pointer"
                aria-label="Toggle theme"
              >
                {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
              </button>
            </div>

            <h2 className="text-2xl sm:text-3xl font-extrabold leading-tight mb-3">
              Smart Market Prices, Direct Buyers & Multilingual Kisan Voice
            </h2>
            <p className="text-sm text-emerald-100/85 leading-relaxed mb-6">
              Compare mandi rates, calculate true net profit after transport, run reverse auctions, pool produce with nearby farmers, and control the entire app by speaking in Tamil, Hindi, Telugu, Malayalam, Kannada, or English.
            </p>

            <div className="space-y-2.5 text-xs text-emerald-100/90">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-300 shrink-0" />
                <span>Role-based Farmer & Buyer accounts persisted in SQLite</span>
              </div>
              <div className="flex items-center gap-2">
                <Globe className="w-4 h-4 text-emerald-300 shrink-0" />
                <span>Voice-to-Action navigation, crop listing & profit advisor</span>
              </div>
            </div>
          </div>

          <div className="mt-8 pt-5 border-t border-white/15">
            <p className="text-[11px] uppercase tracking-wider font-bold text-emerald-300 mb-2">
              Quick Demo Sign-In
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {demoUsers.slice(0, 4).map((u) => (
                <button
                  key={u.id}
                  type="button"
                  onClick={() => handleQuickDemoLogin(u)}
                  className="text-left p-2.5 rounded-xl bg-white/10 hover:bg-white/20 transition cursor-pointer border border-white/10"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-base">{u.avatar}</span>
                    <div className="min-w-0">
                      <div className="text-xs font-bold truncate">{u.name}</div>
                      <div className="text-[10px] text-emerald-200 uppercase font-semibold">
                        {u.role} • {u.username}
                      </div>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="lg:col-span-7 stitch-card p-6 sm:p-8 flex flex-col justify-between">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
              <div className="flex rounded-2xl p-1 bg-slate-100 dark:bg-slate-800">
                <button
                  type="button"
                  onClick={() => { setMode('login'); setError(''); }}
                  className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-1.5 cursor-pointer transition ${
                    mode === 'login' ? 'bg-[#1B4332] text-white shadow' : 'text-slate-600 dark:text-slate-300'
                  }`}
                >
                  <LogIn className="w-3.5 h-3.5" /> Sign In
                </button>
                <button
                  type="button"
                  onClick={() => { setMode('signup'); setError(''); }}
                  className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-1.5 cursor-pointer transition ${
                    mode === 'signup' ? 'bg-[#1B4332] text-white shadow' : 'text-slate-600 dark:text-slate-300'
                  }`}
                >
                  <UserPlus className="w-3.5 h-3.5" /> Create Account
                </button>
              </div>

              <select
                value={lang}
                onChange={(e) => setLang(e.target.value)}
                className="px-3 py-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                {Object.values(LANGUAGES).map((l) => (
                  <option key={l.id} value={l.id}>{l.flag} {l.nativeName}</option>
                ))}
              </select>
            </div>

            {error && (
              <div className="mb-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs font-semibold">
                {error}
              </div>
            )}

            {mode === 'login' ? (
              <form onSubmit={handleLogin} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold mb-1.5">Username, Mobile Number, or Email</label>
                  <input
                    type="text"
                    required
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    placeholder="e.g. ramesh_patil or 9822455120 or suresh_buyer"
                    className="w-full px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold mb-1.5">Password</label>
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Demo: kisan123 (farmer) or buyer123 (buyer)"
                    className="w-full px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-3.5 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-sm shadow-md cursor-pointer disabled:opacity-60"
                >
                  {loading ? 'Signing in...' : 'Sign In to Kisan AgriMarket'}
                </button>
              </form>
            ) : (
              <form onSubmit={handleSignup} className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <button
                    type="button"
                    onClick={() => setRole('farmer')}
                    className={`p-3 rounded-2xl border text-left cursor-pointer transition ${
                      role === 'farmer'
                        ? 'border-emerald-600 bg-emerald-50 dark:bg-emerald-950/40'
                        : 'border-slate-200 dark:border-slate-700'
                    }`}
                  >
                    <Sprout className="w-5 h-5 text-emerald-600 mb-1" />
                    <div className="text-xs font-extrabold">Farmer Account</div>
                    <div className="text-[11px] text-slate-500">Sell crops, auctions & prices</div>
                  </button>
                  <button
                    type="button"
                    onClick={() => setRole('buyer')}
                    className={`p-3 rounded-2xl border text-left cursor-pointer transition ${
                      role === 'buyer'
                        ? 'border-emerald-600 bg-emerald-50 dark:bg-emerald-950/40'
                        : 'border-slate-200 dark:border-slate-700'
                    }`}
                  >
                    <Building2 className="w-5 h-5 text-amber-600 mb-1" />
                    <div className="text-xs font-extrabold">Buyer / Trader</div>
                    <div className="text-[11px] text-slate-500">Bid, enquire & buy bulk lots</div>
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-bold mb-1">Full Name *</label>
                    <input
                      type="text"
                      required
                      value={form.name}
                      onChange={(e) => setForm({ ...form, name: e.target.value })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">10-Digit Mobile *</label>
                    <input
                      type="tel"
                      required
                      value={form.phone}
                      onChange={(e) => setForm({ ...form, phone: e.target.value })}
                      placeholder="9876543210"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">Username</label>
                    <input
                      type="text"
                      value={form.username}
                      onChange={(e) => setForm({ ...form, username: e.target.value })}
                      placeholder="Optional"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">Password *</label>
                    <input
                      type="password"
                      required
                      minLength={4}
                      value={form.password}
                      onChange={(e) => setForm({ ...form, password: e.target.value })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">State</label>
                    <input
                      type="text"
                      value={form.state}
                      onChange={(e) => setForm({ ...form, state: e.target.value })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold mb-1">District</label>
                    <input
                      type="text"
                      value={form.district}
                      onChange={(e) => setForm({ ...form, district: e.target.value })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                    />
                  </div>
                </div>

                {role === 'buyer' ? (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-bold mb-1">Business Name *</label>
                      <input
                        type="text"
                        required
                        value={form.business_name}
                        onChange={(e) => setForm({ ...form, business_name: e.target.value })}
                        placeholder="e.g. Cauvery Agro Traders"
                        className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-bold mb-1">Preferred Crops</label>
                      <input
                        type="text"
                        value={form.preferred_crops}
                        onChange={(e) => setForm({ ...form, preferred_crops: e.target.value })}
                        className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                      />
                    </div>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-bold mb-1">Primary Crops</label>
                      <input
                        type="text"
                        value={form.primary_crops}
                        onChange={(e) => setForm({ ...form, primary_crops: e.target.value })}
                        className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-bold mb-1">Farm Acreage</label>
                      <input
                        type="text"
                        value={form.acreage}
                        onChange={(e) => setForm({ ...form, acreage: e.target.value })}
                        className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                      />
                    </div>
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-3.5 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-sm shadow-md cursor-pointer disabled:opacity-60"
                >
                  {loading ? 'Creating account...' : `Register as ${role === 'farmer' ? 'Farmer' : 'Buyer'}`}
                </button>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
