import React, { useEffect, useState } from 'react';
import {
  Search,
  MapPin,
  TrendingUp,
  TrendingDown,
  Minus,
  Info,
  Navigation,
  RefreshCw,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  BarChart,
  Bar,
} from 'recharts';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';

const QUICK_CROPS = [
  'Tomato',
  'Onion',
  'Rice',
  'Wheat',
  'Maize',
  'Cotton',
  'Groundnut',
  'Coconut',
  'Potato',
  'Brinjal',
  'Chilli',
];

export function MarketPricesPage() {
  const { voiceMarketCrop, setVoiceMarketCrop, showToast } = useApp();
  const [cropQuery, setCropQuery] = useState(voiceMarketCrop || 'Tomato');
  const [stateFilter, setStateFilter] = useState('');
  const [period, setPeriod] = useState('daily');
  const [coords, setCoords] = useState(null);
  const [bundle, setBundle] = useState(null);
  const [trends, setTrends] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (voiceMarketCrop) {
      setCropQuery(voiceMarketCrop);
      setVoiceMarketCrop('');
    }
  }, [voiceMarketCrop, setVoiceMarketCrop]);

  const fetchAll = async (cropVal = cropQuery, stateVal = stateFilter, periodVal = period, locCoords = coords) => {
    setLoading(true);
    setError('');
    try {
      const [priceRes, trendRes] = await Promise.all([
        api.getMarketPrices({
          crop: cropVal || undefined,
          state: stateVal || undefined,
          lat: locCoords?.lat,
          lon: locCoords?.lon,
        }),
        api.getPriceTrends(cropVal || 'Tomato', periodVal),
      ]);
      setBundle(priceRes);
      setTrends(trendRes);
    } catch (err) {
      setError(err.message || 'Failed to load market prices.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll(cropQuery, stateFilter, period, coords);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [period, stateFilter]);

  const handleSearch = (e) => {
    e.preventDefault();
    fetchAll(cropQuery, stateFilter, period, coords);
  };

  const handleUseLocation = () => {
    if (!navigator.geolocation) {
      showToast('Geolocation not supported by browser', 'error');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const nextCoords = { lat: pos.coords.latitude, lon: pos.coords.longitude };
        setCoords(nextCoords);
        showToast('Using your current GPS location to calculate mandi distances');
        fetchAll(cropQuery, stateFilter, period, nextCoords);
      },
      () => {
        showToast('Location permission denied. Using state filter instead.', 'error');
      }
    );
  };

  const prices = bundle?.prices || [];

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-extrabold">Agricultural Market Price Discovery</h1>
              {bundle && (
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase ${
                  bundle.is_demo
                    ? 'bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-300 border border-amber-300 dark:border-amber-800'
                    : 'bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-300'
                }`}>
                  {bundle.is_demo ? 'DEMO DATA' : 'LIVE API'}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Search in English or regional names (e.g., <em>thakkali, vengayam, arisi, टमाटर, प्याज</em>). Source: {bundle?.source || 'Loading...'}
            </p>
            {bundle?.last_updated && (
              <p className="text-[11px] text-slate-400 mt-0.5">
                Last updated: {new Date(bundle.last_updated).toLocaleString()}
              </p>
            )}
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleUseLocation}
              className="px-3.5 py-2 rounded-xl text-xs font-bold border border-emerald-300 dark:border-emerald-700 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 flex items-center gap-1.5 cursor-pointer"
            >
              <Navigation className="w-3.5 h-3.5" /> {coords ? 'GPS Active' : 'Use My Location'}
            </button>
            <button
              type="button"
              onClick={() => fetchAll()}
              className="px-3.5 py-2 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-700 flex items-center gap-1.5 cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
          </div>
        </div>

        <form onSubmit={handleSearch} className="mt-4 grid grid-cols-1 sm:grid-cols-12 gap-3">
          <div className="sm:col-span-6 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={cropQuery}
              onChange={(e) => setCropQuery(e.target.value)}
              placeholder="Search crop (Tomato, Onion, Thakkali, Vengayam, Rice...)"
              className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div className="sm:col-span-4">
            <select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            >
              <option value="">All States (India)</option>
              <option value="Maharashtra">Maharashtra</option>
              <option value="Tamil Nadu">Tamil Nadu</option>
            </select>
          </div>
          <div className="sm:col-span-2">
            <button
              type="submit"
              className="w-full py-2.5 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-sm cursor-pointer"
            >
              Search
            </button>
          </div>
        </form>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {QUICK_CROPS.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => {
                setCropQuery(c);
                fetchAll(c, stateFilter, period, coords);
              }}
              className={`px-3 py-1 rounded-full text-xs font-bold cursor-pointer transition ${
                cropQuery.toLowerCase() === c.toLowerCase()
                  ? 'bg-[#1B4332] text-white'
                  : 'bg-slate-100 dark:bg-slate-800 hover:bg-emerald-100 dark:hover:bg-emerald-950'
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs font-bold">
          {error}
        </div>
      )}

      {loading ? (
        <div className="stitch-card p-8 text-center text-sm text-slate-500">Fetching mandi prices...</div>
      ) : prices.length === 0 ? (
        <div className="stitch-card p-8 text-center text-sm text-slate-500">
          No markets found matching “{cropQuery}”. Try Tomato, Onion, Rice, Wheat, Cotton, Groundnut, or Coconut.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {prices.map((p) => (
            <div key={p.id || `${p.market_name}-${p.crop_name}`} className="stitch-card p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold uppercase text-emerald-700 dark:text-emerald-400">
                      {p.crop_name} • {p.variety}
                    </span>
                    <h3 className="text-base font-extrabold mt-0.5">{p.market_name}</h3>
                    <p className="text-xs text-slate-500 flex items-center gap-1 mt-0.5">
                      <MapPin className="w-3.5 h-3.5" /> {p.location}
                      {p.distance_km != null && <span className="font-bold text-slate-700 dark:text-slate-300">({p.distance_km} km)</span>}
                    </p>
                  </div>
                  <span className={`px-2 py-1 rounded-lg text-[11px] font-extrabold flex items-center gap-1 ${
                    p.trend_direction === 'up'
                      ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                      : p.trend_direction === 'down'
                        ? 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                        : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                  }`}>
                    {p.trend_direction === 'up' ? <TrendingUp className="w-3 h-3" /> : p.trend_direction === 'down' ? <TrendingDown className="w-3 h-3" /> : <Minus className="w-3 h-3" />}
                    {p.change_pct ? `${p.change_pct > 0 ? '+' : ''}${p.change_pct}%` : 'Stable'}
                  </span>
                </div>

                <div className="mt-4 grid grid-cols-3 gap-2 p-3 rounded-xl bg-slate-50 dark:bg-slate-900/70 text-center">
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">Min</div>
                    <div className="text-xs font-extrabold tabular-nums">₹{p.min_price_qtl}/q</div>
                    <div className="text-[10px] text-slate-400">₹{p.min_price_kg}/kg</div>
                  </div>
                  <div className="border-x border-slate-200 dark:border-slate-700">
                    <div className="text-[10px] text-emerald-600 font-bold uppercase">Modal</div>
                    <div className="text-sm font-extrabold tabular-nums text-emerald-700 dark:text-emerald-400">₹{p.modal_price_qtl}/q</div>
                    <div className="text-[10px] font-bold text-emerald-600">₹{p.modal_price_kg}/kg</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">Max</div>
                    <div className="text-xs font-extrabold tabular-nums">₹{p.max_price_qtl}/q</div>
                    <div className="text-[10px] text-slate-400">₹{p.max_price_kg}/kg</div>
                  </div>
                </div>
              </div>

              <div className="mt-3 pt-2.5 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-500">
                <span>Arrivals: <strong>{p.arrivals_qtl ?? 'N/A'} Qtl</strong></span>
                <span>Date: {p.price_date}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {prices.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="stitch-card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h2 className="text-sm font-extrabold">Historical Price Trends ({trends?.crop})</h2>
                <p className="text-[11px] text-slate-500">Trend indicator: <strong className="uppercase">{trends?.trend_summary}</strong> (DEMO DATA)</p>
              </div>
              <div className="flex rounded-xl p-0.5 bg-slate-100 dark:bg-slate-800 text-xs font-bold">
                {['daily', 'weekly', 'monthly'].map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => setPeriod(p)}
                    className={`px-3 py-1 rounded-lg capitalize cursor-pointer ${
                      period === p ? 'bg-[#1B4332] text-white' : 'text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trends?.series || []}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="modal_price_qtl" name="Modal ₹/Qtl" stroke="#059669" fill="#10b981" fillOpacity={0.25} />
                  <Area type="monotone" dataKey="max_price_qtl" name="Max ₹/Qtl" stroke="#0284c7" fill="#38bdf8" fillOpacity={0.1} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="stitch-card p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-sm font-extrabold">Multi-Mandi Modal Price Comparison</h2>
                <p className="text-[11px] text-slate-500">Compare ₹/Quintal across markets (check Profit Advisor for net profit after transport)</p>
              </div>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={prices.slice(0, 6).map((p) => ({ name: p.district || p.market_name, modal: p.modal_price_qtl }))}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="modal" name="Modal ₹/Qtl" fill="#1B4332" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      <div className="p-3.5 rounded-2xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-[11px] text-slate-600 dark:text-slate-400 flex items-start gap-2">
        <Info className="w-4 h-4 shrink-0 text-emerald-600 mt-0.5" />
        <span>
          <strong>Official API Integration Note:</strong> The backend price provider supports Open Government Data India (AGMARKNET) via <code>DATA_GOV_IN_API_KEY</code> and e-NAM via <code>ENAM_API_URL</code>. When keys are unset or external APIs are unavailable, clearly labelled sample <strong>DEMO DATA</strong> is displayed.
        </span>
      </div>
    </div>
  );
}
