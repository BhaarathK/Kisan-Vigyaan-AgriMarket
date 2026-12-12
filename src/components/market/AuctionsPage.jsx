import React, { useEffect, useState } from 'react';
import { Gavel, CheckCircle2, XCircle, Clock, RefreshCw } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';

export function AuctionsPage() {
  const { user, showToast, refreshNotifications } = useApp();
  const [auctions, setAuctions] = useState([]);
  const [bidInputs, setBidInputs] = useState({});
  const [confirmAccept, setConfirmAccept] = useState(null);

  const loadAuctions = async () => {
    try {
      const list = await api.getAuctions();
      setAuctions(list || []);
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  useEffect(() => {
    loadAuctions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handlePlaceBid = async (auction) => {
    const entry = bidInputs[auction.id] || {};
    const price = Number(entry.price || 0);
    const qty = Number(entry.qty || auction.quantity_kg);
    if (price <= 0) {
      showToast('Enter a valid offer price ₹/kg', 'error');
      return;
    }
    try {
      await api.placeBid(auction.id, {
        offer_price_per_kg: price,
        quantity_kg: qty,
        message: entry.message || 'Competitive auction bid',
      });
      showToast(`Bid of ₹${price}/kg submitted!`);
      setBidInputs((prev) => ({ ...prev, [auction.id]: {} }));
      loadAuctions();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleDecision = async (bidId, action, confirmed = false) => {
    try {
      const res = await api.decideBid(bidId, action, confirmed);
      if (action === 'accept') {
        showToast(`Bid accepted! Order ${res.order_number} created.`);
      } else {
        showToast('Bid rejected.');
      }
      setConfirmAccept(null);
      refreshNotifications();
      loadAuctions();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Gavel className="w-6 h-6 text-indigo-600" />
          <div>
            <h1 className="text-xl font-extrabold">Reverse Auctions & Competitive Bidding</h1>
            <p className="text-xs text-slate-500">
              Buyers compete with higher price offers; farmers review bid history and accept only with explicit confirmation.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={loadAuctions}
          className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1.5 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh Bids
        </button>
      </div>

      {auctions.length === 0 ? (
        <div className="stitch-card p-8 text-center text-sm text-slate-500">
          No reverse auctions active yet. Farmers can enable Reverse Auction in Sell Produce.
        </div>
      ) : (
        <div className="space-y-4">
          {auctions.map((auc) => {
            const isOwner = user?.id === auc.farmer_id;
            return (
              <div key={auc.id} className="stitch-card p-5 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-extrabold uppercase text-indigo-600 dark:text-indigo-400">
                        {auc.crop_name} • {auc.quality_grade}
                      </span>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase ${
                        auc.status === 'active'
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                          : 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                      }`}>
                        {auc.status}
                      </span>
                    </div>
                    <h2 className="text-lg font-extrabold mt-0.5">{auc.variety} — {auc.quantity_kg} kg</h2>
                    <p className="text-xs text-slate-500">
                      Farmer: {auc.farmer_name} • {auc.location} • Reserve Rate: ₹{auc.expected_price_per_kg}/kg
                    </p>
                  </div>
                  <div className="text-right">
                    <div className="text-xs text-slate-500">Highest Offer</div>
                    <div className="text-xl font-extrabold text-emerald-700 dark:text-emerald-400 tabular-nums">
                      {auc.highest_bid_per_kg ? `₹${auc.highest_bid_per_kg}/kg` : 'No bids yet'}
                    </div>
                  </div>
                </div>

                {user?.role === 'buyer' && auc.status === 'active' && (
                  <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-900 grid grid-cols-1 sm:grid-cols-4 gap-2.5">
                    <input
                      type="number"
                      step="0.5"
                      placeholder={`Offer ₹/kg (e.g. ${(auc.highest_bid_per_kg || auc.expected_price_per_kg) + 1})`}
                      value={bidInputs[auc.id]?.price || ''}
                      onChange={(e) => setBidInputs({
                        ...bidInputs,
                        [auc.id]: { ...bidInputs[auc.id], price: e.target.value },
                      })}
                      className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
                    />
                    <input
                      type="number"
                      placeholder={`Qty kg (max ${auc.quantity_kg})`}
                      value={bidInputs[auc.id]?.qty || auc.quantity_kg}
                      onChange={(e) => setBidInputs({
                        ...bidInputs,
                        [auc.id]: { ...bidInputs[auc.id], qty: e.target.value },
                      })}
                      className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
                    />
                    <input
                      type="text"
                      placeholder="Pickup / payment note..."
                      value={bidInputs[auc.id]?.message || ''}
                      onChange={(e) => setBidInputs({
                        ...bidInputs,
                        [auc.id]: { ...bidInputs[auc.id], message: e.target.value },
                      })}
                      className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => handlePlaceBid(auc)}
                      className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs cursor-pointer"
                    >
                      Submit Competitive Bid
                    </button>
                  </div>
                )}

                <div className="space-y-2">
                  <div className="text-xs font-extrabold text-slate-600 dark:text-slate-300">
                    Bid History ({auc.bids?.length || 0})
                  </div>
                  {(!auc.bids || auc.bids.length === 0) ? (
                    <p className="text-xs text-slate-500">Waiting for buyer bids.</p>
                  ) : (
                    auc.bids.map((b) => (
                      <div key={b.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div>
                          <div className="font-extrabold">
                            {b.buyer_name} {b.buyer_business ? `(${b.buyer_business})` : ''} —{' '}
                            <span className="text-emerald-700 dark:text-emerald-400">₹{b.offer_price_per_kg}/kg</span>{' '}
                            (₹{b.offer_price_per_qtl}/Qtl)
                          </div>
                          <div className="text-slate-500 flex items-center gap-2 mt-0.5">
                            <span>Qty: {b.quantity_kg} kg</span>
                            <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {b.created_at ? new Date(b.created_at).toLocaleString() : ''}</span>
                            {b.message && <span>• “{b.message}”</span>}
                          </div>
                        </div>

                        <div className="flex items-center gap-2">
                          <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase ${
                            b.status === 'accepted'
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : b.status === 'rejected'
                                ? 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                                : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                          }`}>
                            {b.status}
                          </span>

                          {isOwner && b.status === 'pending' && auc.status === 'active' && (
                            <>
                              <button
                                type="button"
                                onClick={() => setConfirmAccept({ bid: b, auc })}
                                className="px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-bold flex items-center gap-1 cursor-pointer"
                              >
                                <CheckCircle2 className="w-3.5 h-3.5" /> Accept
                              </button>
                              <button
                                type="button"
                                onClick={() => handleDecision(b.id, 'reject', true)}
                                className="px-3 py-1.5 rounded-lg bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 font-bold flex items-center gap-1 cursor-pointer"
                              >
                                <XCircle className="w-3.5 h-3.5" /> Reject
                              </button>
                            </>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {confirmAccept && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <div className="stitch-card w-full max-w-md p-6 space-y-4">
            <h3 className="text-base font-extrabold">Confirm Accepting Bid</h3>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              Accept <strong>{confirmAccept.bid.buyer_name}</strong>’s offer of{' '}
              <strong>₹{confirmAccept.bid.offer_price_per_kg}/kg</strong> for{' '}
              <strong>{confirmAccept.bid.quantity_kg} kg</strong> of {confirmAccept.auc.crop_name}?
              This will mark your listing sold and create a confirmed order.
            </p>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setConfirmAccept(null)} className="px-4 py-2 rounded-xl border text-xs font-bold cursor-pointer">
                Cancel
              </button>
              <button
                type="button"
                onClick={() => handleDecision(confirmAccept.bid.id, 'accept', true)}
                className="px-4 py-2 rounded-xl bg-emerald-700 text-white text-xs font-bold cursor-pointer"
              >
                Confirm & Accept Bid
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
