import React, { useEffect, useState } from 'react';
import { Package, Truck, CreditCard, RefreshCw, XCircle } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';

const DELIVERY_STEPS = ['confirmed', 'packed', 'in_transit', 'delivered'];

export function OrdersPage() {
  const { showToast } = useApp();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [confirmCancelId, setConfirmCancelId] = useState(null);

  const loadOrders = async () => {
    setLoading(true);
    try {
      const list = await api.getOrders();
      setOrders(list || []);
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOrders();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleAdvanceStatus = async (order) => {
    const idx = DELIVERY_STEPS.indexOf(order.status);
    if (idx < 0 || idx >= DELIVERY_STEPS.length - 1) return;
    const next = DELIVERY_STEPS[idx + 1];
    try {
      await api.updateOrderStatus(order.id, next, true);
      showToast(`Order ${order.order_number} updated to ${next}`);
      loadOrders();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleCancelOrder = async (orderId) => {
    try {
      await api.updateOrderStatus(orderId, 'cancelled', true);
      showToast('Order cancelled');
      setConfirmCancelId(null);
      loadOrders();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Package className="w-6 h-6 text-sky-600" />
          <div>
            <h1 className="text-xl font-extrabold">My Orders, Delivery Tracking & Payment History</h1>
            <p className="text-xs text-slate-500">
              Track produce sales, auction settlements, collective lots, and agri-input deliveries
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={loadOrders}
          className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold flex items-center gap-1.5 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {loading ? (
        <div className="stitch-card p-8 text-center text-sm text-slate-500">Loading orders...</div>
      ) : orders.length === 0 ? (
        <div className="stitch-card p-8 text-center text-sm text-slate-500">
          No orders yet. Purchase agri-inputs from Inventory or sell/buy produce in AgriMarket.
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((o) => {
            const currentIdx = DELIVERY_STEPS.indexOf(o.status);
            return (
              <div key={o.id} className="stitch-card p-5 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-extrabold text-emerald-700 dark:text-emerald-400">{o.order_number}</span>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-slate-100 dark:bg-slate-800">
                        {o.order_type}
                      </span>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase ${
                        o.status === 'delivered'
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                          : o.status === 'cancelled'
                            ? 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                            : 'bg-sky-100 text-sky-800 dark:bg-sky-950 dark:text-sky-300'
                      }`}>
                        {o.status}
                      </span>
                    </div>
                    <h2 className="text-base font-extrabold mt-1">{o.title}</h2>
                    <p className="text-xs text-slate-500">
                      Buyer: {o.buyer_name} • Seller: {o.seller_name} • Destination: {o.shipping_address}
                    </p>
                  </div>

                  <div className="text-right">
                    <div className="text-lg font-extrabold tabular-nums">₹{o.total_amount.toLocaleString('en-IN')}</div>
                    <div className="text-[11px] text-slate-500">
                      Subtotal ₹{o.subtotal} + Delivery ₹{o.delivery_fee}
                    </div>
                  </div>
                </div>

                {o.status !== 'cancelled' && (
                  <div className="grid grid-cols-4 gap-2 pt-1">
                    {DELIVERY_STEPS.map((step, idx) => {
                      const done = currentIdx >= idx;
                      return (
                        <div key={step} className="text-center">
                          <div className={`h-2 rounded-full mb-1 ${done ? 'bg-emerald-600' : 'bg-slate-200 dark:bg-slate-800'}`} />
                          <span className={`text-[10px] font-bold uppercase ${done ? 'text-emerald-700 dark:text-emerald-400' : 'text-slate-400'}`}>
                            {step.replace('_', ' ')}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                )}

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                  {o.delivery && (
                    <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 flex items-start gap-2.5">
                      <Truck className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
                      <div>
                        <div className="font-bold">Tracking: {o.delivery.tracking_number} ({o.delivery.carrier_name})</div>
                        <div className="text-slate-500">
                          {o.delivery.pickup_location} → {o.delivery.drop_location} • {o.delivery.estimated_delivery}
                        </div>
                      </div>
                    </div>
                  )}
                  {o.payment && (
                    <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 flex items-start gap-2.5">
                      <CreditCard className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                      <div>
                        <div className="font-bold">
                          Payment: <span className="uppercase">{o.payment.status}</span> ({o.payment.method.toUpperCase()})
                        </div>
                        <div className="text-slate-500">Ref: {o.payment.transaction_ref} • ₹{o.payment.amount}</div>
                      </div>
                    </div>
                  )}
                </div>

                {o.status !== 'delivered' && o.status !== 'cancelled' && (
                  <div className="flex flex-wrap justify-end gap-2 pt-1">
                    <button
                      type="button"
                      onClick={() => handleAdvanceStatus(o)}
                      className="px-3.5 py-1.5 rounded-xl bg-[#1B4332] text-white text-xs font-bold cursor-pointer"
                    >
                      Advance Delivery Stage
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmCancelId(o.id)}
                      className="px-3.5 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 text-xs font-bold flex items-center gap-1 cursor-pointer"
                    >
                      <XCircle className="w-3.5 h-3.5" /> Cancel Order
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {confirmCancelId && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <div className="stitch-card w-full max-w-sm p-6 space-y-4">
            <h3 className="text-base font-extrabold">Confirm Order Cancellation</h3>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              Are you sure you want to cancel this order? Paid transactions will be marked refunded.
            </p>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setConfirmCancelId(null)} className="px-4 py-2 rounded-xl border text-xs font-bold cursor-pointer">
                Keep Order
              </button>
              <button type="button" onClick={() => handleCancelOrder(confirmCancelId)} className="px-4 py-2 rounded-xl bg-rose-600 text-white text-xs font-bold cursor-pointer">
                Confirm Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
