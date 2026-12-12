import React, { useEffect, useState } from 'react';
import { Calculator, Award, AlertCircle } from 'lucide-react';
import { api } from '../../services/api';

const CROPS = ['Tomato', 'Onion', 'Rice', 'Wheat', 'Maize', 'Cotton', 'Groundnut', 'Coconut'];
const ORIGINS = [
  'Sangli, Maharashtra',
  'Kolhapur, Maharashtra',
  'Pune, Maharashtra',
  'Nashik, Maharashtra',
  'Coimbatore, Tamil Nadu',
  'Pollachi, Tamil Nadu',
  'Erode, Tamil Nadu',
];

export function ProfitAdvisorPage() {
  const [form, setForm] = useState({
    crop_name: 'Tomato',
    quantity_kg: 500,
    origin_location: 'Sangli, Maharashtra',
    transport_cost_per_km: 18,
    loading_unloading_cost: 250,
    packaging_cost: 300,
    commission_percent: '',
    other_expenses: 0,
    spoilage_loss_percent: 2,
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const calculate = async (e) => {
    if (e) e.preventDefault();
    setLoading(true);
    try {
      const payload = {
        ...form,
        quantity_kg: Number(form.quantity_kg) || 100,
        transport_cost_per_km: Number(form.transport_cost_per_km) || 0,
        loading_unloading_cost: Number(form.loading_unloading_cost) || 0,
        packaging_cost: Number(form.packaging_cost) || 0,
        other_expenses: Number(form.other_expenses) || 0,
        spoilage_loss_percent: Number(form.spoilage_loss_percent) || 0,
        commission_percent: form.commission_percent === '' ? null : Number(form.commission_percent),
      };
      const res = await api.recommendProfit(payload);
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    calculate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const best = result?.best_market;

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 flex items-center justify-center">
              <Calculator className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-xl font-extrabold">Net Profit & Smart Market Recommendation Engine</h1>
              <p className="text-xs text-slate-500">
                Ranks mandis by <strong>Estimated Net Profit = Gross Revenue − (Transport + Loading + Packaging + Commission + Spoilage)</strong>
              </p>
            </div>
          </div>
          <span className="px-2.5 py-1 rounded-full text-[10px] font-extrabold uppercase bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
            Indicative Estimate (DEMO PRICES)
          </span>
        </div>

        <form onSubmit={calculate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-bold mb-1">Crop</label>
            <select
              value={form.crop_name}
              onChange={(e) => setForm({ ...form, crop_name: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            >
              {CROPS.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Produce Quantity (kg)</label>
            <input
              type="number"
              min="10"
              value={form.quantity_kg}
              onChange={(e) => setForm({ ...form, quantity_kg: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Farm Origin Location</label>
            <select
              value={form.origin_location}
              onChange={(e) => setForm({ ...form, origin_location: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            >
              {ORIGINS.map((o) => <option key={o} value={o}>{o}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Transport Cost (₹ / km)</label>
            <input
              type="number"
              min="0"
              value={form.transport_cost_per_km}
              onChange={(e) => setForm({ ...form, transport_cost_per_km: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Loading / Unloading (₹)</label>
            <input
              type="number"
              min="0"
              value={form.loading_unloading_cost}
              onChange={(e) => setForm({ ...form, loading_unloading_cost: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Packaging Cost (₹)</label>
            <input
              type="number"
              min="0"
              value={form.packaging_cost}
              onChange={(e) => setForm({ ...form, packaging_cost: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Spoilage / Handling Loss (%)</label>
            <input
              type="number"
              min="0"
              max="50"
              step="0.5"
              value={form.spoilage_loss_percent}
              onChange={(e) => setForm({ ...form, spoilage_loss_percent: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-sm cursor-pointer"
            >
              {loading ? 'Calculating...' : 'Calculate Net Profit'}
            </button>
          </div>
        </form>
      </div>

      {best && (
        <div className="stitch-card p-6 border-2 border-emerald-500 bg-emerald-50/50 dark:bg-emerald-950/25">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <Award className="w-8 h-8 text-emerald-600 shrink-0" />
              <div>
                <div className="text-xs font-extrabold uppercase text-emerald-700 dark:text-emerald-400">
                  Top Recommended Market by Net Profit
                </div>
                <h2 className="text-xl font-extrabold">{best.market_name} ({best.distance_km} km)</h2>
              </div>
            </div>
            <div className="text-right">
              <div className="text-2xl font-extrabold text-emerald-700 dark:text-emerald-400 tabular-nums">
                ₹{best.estimated_net_profit.toLocaleString('en-IN')}
              </div>
              <div className="text-xs text-slate-500">
                Net Profit (₹{best.net_profit_per_kg}/kg) • Trend:{' '}
                <strong className="uppercase">{result.trend_indicator}</strong>
              </div>
            </div>
          </div>
          <p className="mt-3 text-sm text-slate-700 dark:text-slate-200 leading-relaxed">{best.explanation}</p>
        </div>
      )}

      {result?.recommendations?.length > 0 && (
        <div className="stitch-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="p-3.5 font-extrabold">Market</th>
                  <th className="p-3.5 font-extrabold">Distance</th>
                  <th className="p-3.5 font-extrabold">Selling Rate</th>
                  <th className="p-3.5 font-extrabold">Gross Revenue</th>
                  <th className="p-3.5 font-extrabold">Total Expenses</th>
                  <th className="p-3.5 font-extrabold">Est. Net Profit</th>
                  <th className="p-3.5 font-extrabold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {result.recommendations.map((r) => (
                  <tr key={r.market_id} className={r.recommended ? 'bg-emerald-50/40 dark:bg-emerald-950/20' : ''}>
                    <td className="p-3.5">
                      <div className="font-extrabold">{r.market_name}</div>
                      <div className="text-[11px] text-slate-500">{r.location}</div>
                    </td>
                    <td className="p-3.5 tabular-nums">{r.distance_km} km</td>
                    <td className="p-3.5 tabular-nums">
                      ₹{r.selling_price_per_kg}/kg
                      {r.is_highest_selling_price && (
                        <span className="ml-1.5 px-1.5 py-0.5 rounded bg-sky-100 dark:bg-sky-950 text-sky-700 dark:text-sky-300 text-[10px] font-bold">
                          Highest Rate
                        </span>
                      )}
                    </td>
                    <td className="p-3.5 tabular-nums">₹{r.gross_revenue.toLocaleString('en-IN')}</td>
                    <td className="p-3.5 tabular-nums text-rose-600 dark:text-rose-400">
                      −₹{r.expenses.total_expenses.toLocaleString('en-IN')}
                      <div className="text-[10px] text-slate-500">
                        Trans: ₹{r.expenses.transportation} • Comm: ₹{r.expenses.commission}
                      </div>
                    </td>
                    <td className="p-3.5 font-extrabold tabular-nums text-emerald-700 dark:text-emerald-400">
                      ₹{r.estimated_net_profit.toLocaleString('en-IN')}
                    </td>
                    <td className="p-3.5">
                      {r.recommended ? (
                        <span className="px-2.5 py-1 rounded-full bg-emerald-600 text-white font-bold text-[10px]">
                          BEST PROFIT
                        </span>
                      ) : (
                        <span className="text-[11px] text-slate-500">Alternative</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {result?.disclaimer && (
        <div className="p-3.5 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 text-xs text-amber-900 dark:text-amber-300 flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{result.disclaimer}</span>
        </div>
      )}
    </div>
  );
}
