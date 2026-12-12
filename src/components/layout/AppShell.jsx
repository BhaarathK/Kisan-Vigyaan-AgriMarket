import React, { useState } from 'react';
import {
  Home,
  TrendingUp,
  Calculator,
  ShoppingBag,
  Sprout,
  Gavel,
  Package,
  Mic,
  User,
  Menu,
  X,
  Sun,
  Moon,
  Bell,
  LogOut,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { LANGUAGES, getNavLabel } from '../../utils/i18n';
import { api } from '../../services/api';
import { KisanVoiceAssistant } from '../voice/KisanVoiceAssistant';
import { CartDrawer } from '../market/CartDrawer';

const NAV_ITEMS = [
  { id: 'home', icon: Home },
  { id: 'prices', icon: TrendingUp },
  { id: 'profit', icon: Calculator },
  { id: 'marketplace', icon: ShoppingBag },
  { id: 'sell', icon: Sprout },
  { id: 'auctions', icon: Gavel },
  { id: 'orders', icon: Package },
  { id: 'voice', icon: Mic },
  { id: 'profile', icon: User },
];

export function AppShell({ children }) {
  const {
    user,
    logout,
    activeTab,
    navigateTo,
    lang,
    setLang,
    theme,
    toggleTheme,
    cart,
    setIsCartOpen,
    isVoiceDrawerOpen,
    setIsVoiceDrawerOpen,
    notifications,
    refreshNotifications,
    toast,
  } = useApp();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const unreadCount = notifications.filter((n) => !n.is_read).length;
  const cartCount = cart.reduce((sum, i) => sum + i.quantity, 0);

  const handleNav = (id) => {
    navigateTo(id);
    setMobileMenuOpen(false);
  };

  const handleOpenNotifications = async () => {
    setNotifOpen((v) => !v);
    if (!notifOpen && unreadCount > 0) {
      await api.markNotificationsRead().catch(() => {});
      refreshNotifications();
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9] dark:bg-[#080D1A] text-[#0B1C30] dark:text-slate-100 transition-colors">
      {toast && (
        <div
          className={`fixed top-20 right-5 z-50 px-4 py-3 rounded-2xl shadow-2xl text-xs font-extrabold text-white ${
            toast.type === 'error' ? 'bg-rose-600' : 'bg-[#1B4332]'
          }`}
        >
          {toast.message}
        </div>
      )}

      {mobileMenuOpen && (
        <div className="fixed inset-0 z-40 bg-black/50 lg:hidden" onClick={() => setMobileMenuOpen(false)} />
      )}
      <aside
        className={`fixed top-0 left-0 z-40 h-full w-64 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0B1426] flex flex-col justify-between transition-transform duration-200 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="p-4 space-y-5 overflow-y-auto">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#012D1D] to-[#1B4332] text-white flex items-center justify-center shadow">
                <Sprout className="w-5 h-5 text-emerald-300" />
              </div>
              <div>
                <div className="text-sm font-extrabold tracking-tight">KISAN VIGYAAN</div>
                <div className="text-[10px] font-bold text-emerald-700 dark:text-emerald-400">
                  {getNavLabel(lang, 'subtitle')}
                </div>
              </div>
            </div>
            <button type="button" onClick={() => setMobileMenuOpen(false)} className="lg:hidden p-1 cursor-pointer">
              <X className="w-5 h-5" />
            </button>
          </div>

          <nav className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleNav(item.id)}
                  className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-bold transition cursor-pointer ${
                    isActive
                      ? 'bg-[#1B4332] text-white shadow-sm'
                      : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/70'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span className="truncate">{getNavLabel(lang, item.id)}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-slate-200 dark:border-slate-800 space-y-2">
          <div className="flex items-center gap-2.5 px-2">
            <span className="text-xl">{user?.avatar || '👨‍🌾'}</span>
            <div className="min-w-0">
              <div className="text-xs font-extrabold truncate">{user?.name}</div>
              <div className="text-[10px] uppercase font-bold text-emerald-600 dark:text-emerald-400">{user?.role}</div>
            </div>
          </div>
          <button
            type="button"
            onClick={logout}
            className="w-full py-2 px-3 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center justify-center gap-1.5 hover:bg-rose-50 dark:hover:bg-rose-950/30 hover:text-rose-600 cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      <div className="lg:pl-64 flex flex-col min-h-screen">
        <header className="sticky top-0 z-30 h-16 border-b border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-[#0B1426]/95 backdrop-blur px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-slate-200 dark:border-slate-700 cursor-pointer"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="text-sm font-extrabold">{getNavLabel(lang, activeTab)}</div>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="px-2.5 py-1.5 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
              aria-label="Select Language"
            >
              {Object.values(LANGUAGES).map((l) => (
                <option key={l.id} value={l.id}>{l.flag} {l.nativeName}</option>
              ))}
            </select>

            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 cursor-pointer"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={handleOpenNotifications}
                className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 cursor-pointer relative"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 px-1.5 rounded-full bg-rose-600 text-white text-[10px] font-bold">
                    {unreadCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 stitch-card p-3 z-50 space-y-2 max-h-80 overflow-y-auto shadow-2xl">
                  <div className="text-xs font-extrabold border-b border-slate-100 dark:border-slate-800 pb-1.5">
                    Notifications ({notifications.length})
                  </div>
                  {notifications.length === 0 ? (
                    <p className="text-xs text-slate-500 py-3">No notifications yet.</p>
                  ) : (
                    notifications.map((n) => (
                      <div key={n.id} className="p-2 rounded-xl bg-slate-50 dark:bg-slate-900 text-xs">
                        <div className="font-bold">{n.title}</div>
                        <div className="text-slate-500 text-[11px]">{n.message}</div>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setIsCartOpen(true)}
              className="px-3 py-1.5 rounded-xl bg-[#1B4332] text-white text-xs font-bold flex items-center gap-1.5 cursor-pointer"
            >
              <ShoppingBag className="w-3.5 h-3.5" />
              <span>{cartCount}</span>
            </button>
          </div>
        </header>

        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 pb-24 lg:pb-12">
          {children}
        </main>
      </div>

      <button
        type="button"
        onClick={() => setIsVoiceDrawerOpen(true)}
        className="fixed bottom-20 lg:bottom-6 right-5 z-40 px-4 py-3 rounded-full bg-gradient-to-r from-[#012D1D] to-[#059669] text-white font-extrabold text-xs shadow-2xl border border-emerald-400/40 flex items-center gap-2 hover:scale-105 transition cursor-pointer"
      >
        <Mic className="w-4 h-4 text-emerald-300 animate-pulse" />
        <span>Kisan Voice</span>
      </button>

      {isVoiceDrawerOpen && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto relative">
            <button
              type="button"
              onClick={() => setIsVoiceDrawerOpen(false)}
              className="absolute top-4 right-4 z-10 p-2 rounded-xl bg-slate-100 dark:bg-slate-800 cursor-pointer"
              aria-label="Close voice assistant"
            >
              <X className="w-4 h-4" />
            </button>
            <KisanVoiceAssistant embedded={true} onClose={() => setIsVoiceDrawerOpen(false)} />
          </div>
        </div>
      )}

      <CartDrawer />

      <nav className="lg:hidden fixed bottom-0 left-0 right-0 z-30 border-t border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-[#0B1426]/95 backdrop-blur flex items-center justify-around py-2 px-2">
        {[
          { id: 'home', icon: Home, label: 'Home' },
          { id: 'prices', icon: TrendingUp, label: 'Prices' },
          { id: 'voice', icon: Mic, label: 'Voice', center: true },
          { id: 'marketplace', icon: ShoppingBag, label: 'Market' },
          { id: 'orders', icon: Package, label: 'Orders' },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          if (tab.center) {
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setIsVoiceDrawerOpen(true)}
                className="-mt-6 w-12 h-12 rounded-2xl bg-[#1B4332] text-white shadow-xl flex items-center justify-center border-2 border-white dark:border-slate-900 cursor-pointer"
                aria-label="Open Kisan Voice"
              >
                <Icon className="w-5 h-5" />
              </button>
            );
          }
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => navigateTo(tab.id)}
              className={`flex flex-col items-center text-[10px] font-bold cursor-pointer ${
                active ? 'text-emerald-700 dark:text-emerald-400' : 'text-slate-500'
              }`}
            >
              <Icon className="w-4 h-4 mb-0.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
