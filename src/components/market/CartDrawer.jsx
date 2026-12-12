import React, { useState } from 'react';
import { X, Plus, Minus, ShoppingBag, CheckCircle2 } from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';

export function CartDrawer() {
  const {
    user,
    cart,
    updateCartQty,
    clearCart,
    isCartOpen,
    setIsCartOpen,
    showToast,
    navigateTo,
  } = useApp();

  const [address, setAddress] = useState(
    user?.farmer_profile
      ? `${user.farmer_profile.village}, ${user.farmer_profile.district}, ${user.farmer_profile.state}`
      : 'Sangli, Maharashtra'
  );
  const [paymentMethod, setPaymentMethod] = useState('upi');
  const [submitting, setSubmitting] = useState(false);

  if (!isCartOpen) return null;

  const subtotal = cart.reduce((s, i) => s + i.price * i.quantity, 0);
  const deliveryFee = subtotal === 0 || subtotal >= 1000 ? 0 : 80;
  const total = subtotal + deliveryFee;

  const handleCheckout = async (e) => {
    e.preventDefault();
    if (cart.length === 0) return;
    setSubmitting(true);
    try {
      const ord = await api.createOrder({
        order_type: 'agri_input',
        items: cart.map((i) => ({ product_id: i.id, quantity: i.quantity })),
        shipping_address: address,
        payment_method: paymentMethod,
      });
      clearCart();
      setIsCartOpen(false);
      showToast(`Order ${ord.order_number} confirmed!`);
      navigateTo('orders');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/60 flex justify-end">
      <div className="w-full max-w-md bg-white dark:bg-[#0F172A] h-full flex flex-col justify-between p-5 shadow-2xl overflow-y-auto">
        <div>
          <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800">
            <h2 className="text-base font-extrabold flex items-center gap-2">
              <ShoppingBag className="w-5 h-5 text-emerald-600" /> Agri-Input Cart ({cart.length})
            </h2>
            <button type="button" onClick={() => setIsCartOpen(false)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">
              <X className="w-5 h-5" />
            </button>
          </div>

          {cart.length === 0 ? (
            <p className="text-xs text-slate-500 py-10 text-center">
              Your cart is empty. Add seeds, fertilizers, or harvest crates from Marketplace → Agri-Input Inventory.
            </p>
          ) : (
            <div className="mt-4 space-y-3">
              {cart.map((item) => (
                <div key={item.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-xs font-extrabold truncate">{item.name}</div>
                    <div className="text-[11px] text-slate-500">₹{item.price} × {item.quantity} = ₹{item.price * item.quantity}</div>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button type="button" onClick={() => updateCartQty(item.id, -1)} className="p-1 rounded border cursor-pointer"><Minus className="w-3 h-3" /></button>
                    <span className="text-xs font-bold px-1.5">{item.quantity}</span>
                    <button type="button" onClick={() => updateCartQty(item.id, 1)} className="p-1 rounded border cursor-pointer"><Plus className="w-3 h-3" /></button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {cart.length > 0 && (
          <form onSubmit={handleCheckout} className="pt-4 border-t border-slate-200 dark:border-slate-800 space-y-3 mt-4">
            <div>
              <label className="block text-xs font-bold mb-1">Delivery Address *</label>
              <input
                type="text"
                required
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Payment Method</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
              >
                <option value="upi">UPI Instant Pay</option>
                <option value="cod">Cash on Delivery</option>
                <option value="card">Kisan Credit / Debit Card</option>
              </select>
            </div>
            <div className="text-xs space-y-1 bg-slate-50 dark:bg-slate-900 p-3 rounded-xl">
              <div className="flex justify-between"><span>Subtotal</span><span>₹{subtotal}</span></div>
              <div className="flex justify-between"><span>Delivery (Free ≥ ₹1000)</span><span>₹{deliveryFee}</span></div>
              <div className="flex justify-between font-extrabold text-sm pt-1 border-t border-slate-200 dark:border-slate-800">
                <span>Total</span><span className="text-emerald-700 dark:text-emerald-400">₹{total}</span>
              </div>
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-xs flex items-center justify-center gap-1.5 cursor-pointer"
            >
              <CheckCircle2 className="w-4 h-4" /> {submitting ? 'Placing Order...' : `Confirm & Pay ₹${total}`}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
