import React, { useEffect, useState } from 'react';
import {
  TrendingUp,
  Calculator,
  Gavel,
  Package,
  Users,
  Mic,
  ArrowRight,
  ShoppingBag,
  Sparkles,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';

export function HomeDashboard() {
  const { user, navigateTo, setIsVoiceDrawerOpen } = useApp();
  const [prices, setPrices] = useState([]);
  const [listings, setListings] = useState([]);
  const [auctions, setAuctions] = useState([]);
  const [orders, setOrders] = useState([]);
  const [profitRec, setProfitRec] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [pRes, lRes, aRes, oRes, profRes] = await Promise.all([
          api.getMarketPrices({ crop: 'Tomato' }),
          api.getListings({ limit: 4 }),
          api.getAuctions(),
          api.getOrders().catch(() => []),
          api.recommendProfit({ crop_name: 'Tomato', quantity_kg: 500, origin_location: 'Sangli, Maharashtra' }),
        ]);
        if (!active) return;
        setPrices(pRes.prices?.slice(0, 4) || []);
        setListings(lRes.items || []);
        setAuctions(aRes || []);
        setOrders(oRes || []);
        setProfitRec(profRes?.best_market || null);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => { active = false; };
  }, []);

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="rounded-3xl p-6 sm:p-7 bg-gradient-to-r from-[#012D1D] via-[#1B4332] to-[#0F5132] text-white shadow-lg flex flex-col lg:flex-row lg:items-center justify-between gap-5">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 text-emerald-200 text-[11px] font-bold mb-2">
            <Sparkles className="w-3.5 h-3.5" /> Kisan Vigyaan + AgriMarket • {user?.role?.toUpperCase()}
          </div>
          <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight">
            Welcome, {user?.name} {user?.avatar}
          </h1>
          <p className="text-xs sm:text-sm text-emerald-100/85 mt-1 max-w-2xl">
            Speak in Tamil, English, Telugu, Malayalam, Kannada, or Hindi to check mandi rates, compare net profit, register produce, track orders, or check buyer bids.
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5 shrink-0">
          <button
            onClick={() => setIsVoiceDrawerOpen(true)}
            className="px-5 py-3 rounded-2xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-extrabold text-xs sm:text-sm flex items-center gap-2 shadow-lg cursor-pointer transition"
          >
            <Mic className="w-4 h-4" /> Launch Kisan Voice
          </button>
          <button
            onClick={() => navigateTo(user?.role === 'buyer' ? 'marketplace' : 'sell')}
            className="px-4 py-3 rounded-2xl bg-white/15 hover:bg-white/25 text-white font-bold text-xs sm:text-sm flex items-center gap-2 cursor-pointer transition"
          >
            {user?.role === 'buyer' ? 'Browse Produce' : 'Sell Produce'} <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <button onClick={() => navigateTo('prices')} className="stitch-card p-4 text-left cursor-pointer">
          <div className="flex items-center justify-between text-xs font-bold text-slate-500 mb-1">
            <span>Top Tomato Mandi</span>
            <TrendingUp className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-xl font-extrabold tabular-nums">
            {prices[0] ? `₹${prices[0].modal_price_kg}/kg` : '—'}
          </div>
          <div className="text-[11px] text-slate-500 truncate mt-0.5">
            {prices[0]?.market_name || 'Loading...'} (DEMO)
          </div>
        </button>

        <button onClick={() => navigateTo('profit')} className="stitch-card p-4 text-left cursor-pointer">
          <div className="flex items-center justify-between text-xs font-bold text-slate-500 mb-1">
            <span>Best Net Profit (500kg)</span>
            <Calculator className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-xl font-extrabold tabular-nums text-emerald-700 dark:text-emerald-400">
            {profitRec ? `₹${Math.round(profitRec.estimated_net_profit).toLocaleString('en-IN')}` : '—'}
          </div>
          <div className="text-[11px] text-slate-500 truncate mt-0.5">
            {profitRec?.market_name || 'Smart Recommendation'}
          </div>
        </button>

        <button onClick={() => navigateTo('auctions')} className="stitch-card p-4 text-left cursor-pointer">
          <div className="flex items-center justify-between text-xs font-bold text-slate-500 mb-1">
            <span>Active Reverse Auctions</span>
            <Gavel className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-xl font-extrabold tabular-nums">{auctions.length}</div>
          <div className="text-[11px] text-slate-500 mt-0.5">Live competitive buyer bids</div>
        </button>

        <button onClick={() => navigateTo('orders')} className="stitch-card p-4 text-left cursor-pointer">
          <div className="flex items-center justify-between text-xs font-bold text-slate-500 mb-1">
            <span>My Orders & Deliveries</span>
            <Package className="w-4 h-4 text-sky-600" />
          </div>
          <div className="text-xl font-extrabold tabular-nums">{orders.length}</div>
          <div className="text-[11px] text-slate-500 mt-0.5">Track dispatch & payments</div>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="stitch-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-extrabold flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-emerald-600" /> Market Price Highlights
              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                DEMO DATA
              </span>
            </h2>
            <button onClick={() => navigateTo('prices')} className="text-xs font-bold text-emerald-700 dark:text-emerald-400 cursor-pointer hover:underline">
              Compare All →
            </button>
          </div>
          {loading ? (
            <p className="text-xs text-slate-500 py-6">Loading market prices...</p>
          ) : (
            <div className="space-y-2.5">
              {prices.map((p) => (
                <div key={p.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-xs font-extrabold truncate">{p.crop_name} — {p.market_name}</div>
                    <div className="text-[11px] text-slate-500">{p.location} • Arrivals: {p.arrivals_qtl} Qtl</div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-sm font-extrabold tabular-nums text-emerald-700 dark:text-emerald-400">
                      ₹{p.modal_price_kg}/kg
                    </div>
                    <div className="text-[11px] text-slate-500">₹{p.modal_price_qtl}/Qtl</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-4">
          {profitRec && (
            <div className="stitch-card p-5 border-emerald-200 dark:border-emerald-800 bg-emerald-50/40 dark:bg-emerald-950/20">
              <div className="flex items-center justify-between mb-2">
                <h2 className="text-sm font-extrabold flex items-center gap-2">
                  <Calculator className="w-4 h-4 text-emerald-600" /> Smart Net-Profit Recommendation
                </h2>
                <button onClick={() => navigateTo('profit')} className="text-xs font-bold text-emerald-700 dark:text-emerald-400 cursor-pointer hover:underline">
                  Customize Costs →
                </button>
              </div>
              <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">{profitRec.explanation}</p>
            </div>
          )}

          <div className="stitch-card p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-extrabold flex items-center gap-2">
                <ShoppingBag className="w-4 h-4 text-emerald-600" /> Recent Marketplace Lots & Inventory
              </h2>
              <button onClick={() => navigateTo('marketplace')} className="text-xs font-bold text-emerald-700 dark:text-emerald-400 cursor-pointer hover:underline">
                Open Marketplace →
              </button>
            </div>
            <div className="space-y-2.5">
              {listings.slice(0, 3).map((l) => (
                <div key={l.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-xs font-extrabold truncate">{l.crop_name} ({l.variety})</div>
                    <div className="text-[11px] text-slate-500">{l.quantity_kg} kg • {l.farmer_name} • {l.location}</div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-xs font-extrabold text-emerald-700 dark:text-emerald-400">₹{l.expected_price_per_kg}/kg</div>
                    {l.is_auction && (
                      <span className="text-[10px] font-bold text-indigo-600 dark:text-indigo-400">{l.bid_count} bids</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
        <button onClick={() => navigateTo('sell')} className="stitch-card p-4 flex items-center gap-3 cursor-pointer">
          <Users className="w-5 h-5 text-emerald-600 shrink-0" />
          <div className="text-left">
            <div className="text-xs font-extrabold">Collective Selling</div>
            <div className="text-[11px] text-slate-500">Combine lots for bulk buyers</div>
          </div>
        </button>
        <button onClick={() => navigateTo('marketplace')} className="stitch-card p-4 flex items-center gap-3 cursor-pointer">
          <ShoppingBag className="w-5 h-5 text-amber-600 shrink-0" />
          <div className="text-left">
            <div className="text-xs font-extrabold">Agri-Input Inventory</div>
            <div className="text-[11px] text-slate-500">Seeds, NPK, crates & bio-care</div>
          </div>
        </button>
        <button onClick={() => navigateTo('voice')} className="stitch-card p-4 flex items-center gap-3 cursor-pointer col-span-2 sm:col-span-1">
          <Mic className="w-5 h-5 text-sky-600 shrink-0" />
          <div className="text-left">
            <div className="text-xs font-extrabold">Voice Command Hub</div>
            <div className="text-[11px] text-slate-500">Full screen Kisan Voice</div>
          </div>
        </button>
      </div>
    </div>
  );
}
