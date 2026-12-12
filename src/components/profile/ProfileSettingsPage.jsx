import React, { useState } from 'react';
import { User, Save, Sliders } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';
import { LANGUAGES } from '../../utils/i18n';

export function ProfileSettingsPage() {
  const { user, setUser, lang, setLang, theme, toggleTheme, showToast } = useApp();

  const [profile, setProfile] = useState({
    name: user?.name || '',
    phone: user?.phone || '',
    email: user?.email || '',
    state: user?.farmer_profile?.state || user?.buyer_profile?.state || 'Maharashtra',
    district: user?.farmer_profile?.district || user?.buyer_profile?.district || 'Sangli',
    village: user?.farmer_profile?.village || '',
    primary_crops: user?.farmer_profile?.primary_crops || '',
    acreage: user?.farmer_profile?.acreage || '',
    business_name: user?.buyer_profile?.business_name || '',
    business_type: user?.buyer_profile?.business_type || '',
    preferred_crops: user?.buyer_profile?.preferred_crops || '',
  });

  const [transportRate, setTransportRate] = useState(user?.preferences?.transport_rate_per_km ?? 18);
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updatedUser = await api.updateProfile(profile);
      const withPrefs = await api.updatePreferences({
        preferred_language: lang,
        default_state: profile.state,
        default_district: profile.district,
        default_location: `${profile.district}, ${profile.state}`,
        transport_rate_per_km: Number(transportRate) || 18,
        theme,
      });
      setUser(withPrefs || updatedUser);
      showToast('Profile and preferences saved!');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-12 h-12 rounded-2xl bg-emerald-100 dark:bg-emerald-950/60 flex items-center justify-center text-2xl">
            {user?.avatar || <User className="w-6 h-6 text-emerald-700" />}
          </div>
          <div>
            <h1 className="text-xl font-extrabold">Profile & Preferences</h1>
            <p className="text-xs text-slate-500">
              Account Role: <strong className="uppercase">{user?.role}</strong> • Username: <code>{user?.username}</code>
            </p>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-bold mb-1">Full Name</label>
              <input
                type="text"
                value={profile.name}
                onChange={(e) => setProfile({ ...profile, name: e.target.value })}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Mobile Number</label>
              <input
                type="text"
                value={profile.phone}
                onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Email</label>
              <input
                type="email"
                value={profile.email}
                onChange={(e) => setProfile({ ...profile, email: e.target.value })}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">State</label>
              <input
                type="text"
                value={profile.state}
                onChange={(e) => setProfile({ ...profile, state: e.target.value })}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">District</label>
              <input
                type="text"
                value={profile.district}
                onChange={(e) => setProfile({ ...profile, district: e.target.value })}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>

            {user?.role === 'farmer' ? (
              <>
                <div>
                  <label className="block text-xs font-bold mb-1">Village</label>
                  <input
                    type="text"
                    value={profile.village}
                    onChange={(e) => setProfile({ ...profile, village: e.target.value })}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold mb-1">Primary Crops</label>
                  <input
                    type="text"
                    value={profile.primary_crops}
                    onChange={(e) => setProfile({ ...profile, primary_crops: e.target.value })}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold mb-1">Farm Acreage</label>
                  <input
                    type="text"
                    value={profile.acreage}
                    onChange={(e) => setProfile({ ...profile, acreage: e.target.value })}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                  />
                </div>
              </>
            ) : (
              <>
                <div>
                  <label className="block text-xs font-bold mb-1">Business Name</label>
                  <input
                    type="text"
                    value={profile.business_name}
                    onChange={(e) => setProfile({ ...profile, business_name: e.target.value })}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold mb-1">Preferred Crops</label>
                  <input
                    type="text"
                    value={profile.preferred_crops}
                    onChange={(e) => setProfile({ ...profile, preferred_crops: e.target.value })}
                    className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                  />
                </div>
              </>
            )}
          </div>

          <div className="pt-4 border-t border-slate-200 dark:border-slate-800">
            <h2 className="text-sm font-extrabold flex items-center gap-2 mb-3">
              <Sliders className="w-4 h-4 text-emerald-600" /> Language, Theme & Transport Defaults
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-bold mb-1">Preferred Language (UI + Kisan Voice)</label>
                <select
                  value={lang}
                  onChange={(e) => setLang(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                >
                  {Object.values(LANGUAGES).map((l) => (
                    <option key={l.id} value={l.id}>{l.flag} {l.nativeName} ({l.name})</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Default Transport Rate (₹/km)</label>
                <input
                  type="number"
                  value={transportRate}
                  onChange={(e) => setTransportRate(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                />
              </div>
              <div className="flex items-end">
                <button
                  type="button"
                  onClick={toggleTheme}
                  className="w-full py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold cursor-pointer"
                >
                  Theme: {theme === 'dark' ? 'Dark Mode' : 'Light Mode'} (Toggle)
                </button>
              </div>
            </div>
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="px-6 py-3 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-sm flex items-center gap-2 cursor-pointer"
            >
              <Save className="w-4 h-4" /> {saving ? 'Saving...' : 'Save Profile & Preferences'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
