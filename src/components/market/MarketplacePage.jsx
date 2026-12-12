import React, { useEffect, useState } from 'react';
import {
  ShoppingBag,
  MessageSquare,
  Search,
  MapPin,
  CheckCircle2,
  Plus,
  Building2,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';

export function MarketplacePage() {
  const { user, addToCart, setIsCartOpen, showToast, navigateTo } = useApp();
  const [subTab, setSubTab] = useState('produce');
  const [cropFilter, setCropFilter] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [listings, setListings] = useState([]);
  const [collectives, setCollectives] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [buyers, setBuyers] = useState([]);
  const [invCategory, setInvCategory] = useState('all');

  const [enquiryModal, setEnquiryModal] = useState(null);
  const [enquiryForm, setEnquiryForm] = useState({ offered_price_per_kg: '', requested_qty_kg: '', message: '' });
  const [orderModal, setOrderModal] = useState(null);
  const [orderForm, setOrderForm] = useState({ quantity_kg: '', shipping_address: '', payment_method: 'upi' });

  const loadData = async () => {
    try {
      const [lRes, cRes, iRes, bRes] = await Promise.all([
        api.getListings({ crop: cropFilter, location: locationFilter, max_price_kg: maxPrice }),
        api.getCollectives(cropFilter),
        api.getInventory(invCategory, cropFilter),
        api.getBuyers(cropFilter),
      ]);
      setListings(lRes.items || []);
      setCollectives(cRes || []);
      setInventory(iRes || []);
      setBuyers(bRes || []);
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invCategory]);

  const handleSendEnquiry = async (e) => {
    e.preventDefault();
    try {
      await api.sendEnquiry(enquiryModal.id, {
        offered_price_per_kg: enquiryForm.offered_price_per_kg ? Number(enquiryForm.offered_price_per_kg) : null,
        requested_qty_kg: enquiryForm.requested_qty_kg ? Number(enquiryForm.requested_qty_kg) : null,
        message: enquiryForm.message,
      });
      showToast('Enquiry sent to farmer and persisted!');
      setEnquiryModal(null);
      setEnquiryForm({ offered_price_per_kg: '', requested_qty_kg: '', message: '' });
      loadData();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handlePlaceProduceOrder = async (e) => {
    e.preventDefault();
    try {
      const payload = orderModal.isCollective
        ? {
            order_type: 'collective',
            collective_id: orderModal.id,
            quantity_kg: Number(orderForm.quantity_kg || orderModal.total_quantity_kg),
            shipping_address: orderForm.shipping_address,
            payment_method: orderForm.payment_method,
          }
        : {
            order_type: 'produce',
            listing_id: orderModal.id,
            quantity_kg: Number(orderForm.quantity_kg || orderModal.quantity_kg),
            shipping_address: orderForm.shipping_address,
            payment_method: orderForm.payment_method,
          };
      const ord = await api.createOrder(payload);
      showToast(`Order ${ord.order_number} confirmed!`);
      setOrderModal(null);
      navigateTo('orders');
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-extrabold">AgriMarket — Produce, Bulk Lots, Buyers & Input Inventory</h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Discover fresh farmer produce, pooled bulk collectives, verified buyers, and subsidized agricultural inputs
            </p>
          </div>
          <button
            type="button"
            onClick={() => setIsCartOpen(true)}
            className="px-4 py-2.5 rounded-xl bg-[#1B4332] text-white text-xs font-bold flex items-center gap-1.5 cursor-pointer"
          >
            <ShoppingBag className="w-4 h-4" /> Open Input Cart
          </button>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {[
            { id: 'produce', label: `Farmer Produce (${listings.length})` },
            { id: 'collectives', label: `Bulk Collective Lots (${collectives.length})` },
            { id: 'inventory', label: `Agri-Input Inventory (${inventory.length})` },
            { id: 'buyers', label: `Verified Buyers (${buyers.length})` },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setSubTab(t.id)}
              className={`px-4 py-2 rounded-xl text-xs font-extrabold cursor-pointer transition ${
                subTab === t.id
                  ? 'bg-[#1B4332] text-white shadow'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => { e.preventDefault(); loadData(); }}
          className="mt-4 grid grid-cols-1 sm:grid-cols-4 gap-2.5"
        >
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={cropFilter}
              onChange={(e) => setCropFilter(e.target.value)}
              placeholder="Filter by crop / product..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
            />
          </div>
          <input
            type="text"
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            placeholder="Location (e.g. Sangli, Pollachi)"
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
          />
          <input
            type="number"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            placeholder="Max price ₹/kg"
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
          />
          <button
            type="submit"
            className="py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-xs cursor-pointer"
          >
            Apply Filters
          </button>
        </form>
      </div>

      {subTab === 'produce' && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {listings.map((l) => (
            <div key={l.id} className="stitch-card overflow-hidden flex flex-col justify-between">
              <div>
                {l.image_url && (
                  <img src={l.image_url} alt={l.crop_name} className="w-full h-40 object-cover" />
                )}
                <div className="p-4 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-bold uppercase text-emerald-700 dark:text-emerald-400">
                        {l.crop_name} • {l.quality_grade}
                      </span>
                      <h3 className="text-base font-extrabold">{l.variety}</h3>
                    </div>
                    {l.is_auction && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300">
                        Auction ({l.bid_count} bids)
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400">{l.description}</p>
                  <div className="text-xs space-y-1 pt-1">
                    <div><strong>Farmer:</strong> {l.farmer_name}</div>
                    <div className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5 text-slate-400" /> {l.location}</div>
                    <div><strong>Available:</strong> {l.quantity_kg} kg • <strong>Harvest:</strong> {l.harvest_date}</div>
                  </div>
                </div>
              </div>

              <div className="p-4 pt-0 flex items-center justify-between gap-2 border-t border-slate-100 dark:border-slate-800 mt-2">
                <div>
                  <div className="text-lg font-extrabold text-emerald-700 dark:text-emerald-400">₹{l.expected_price_per_kg}/kg</div>
                  <div className="text-[10px] text-slate-500">₹{l.expected_price_per_qtl}/Qtl</div>
                </div>
                {user?.role === 'buyer' ? (
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      onClick={() => {
                        setEnquiryModal(l);
                        setEnquiryForm({
                          offered_price_per_kg: String(l.expected_price_per_kg),
                          requested_qty_kg: String(l.quantity_kg),
                          message: `Interested in purchasing ${l.crop_name} (${l.variety}).`,
                        });
                      }}
                      className="px-3 py-2 rounded-xl border border-emerald-600 text-emerald-700 dark:text-emerald-300 text-xs font-bold flex items-center gap-1 cursor-pointer"
                    >
                      <MessageSquare className="w-3.5 h-3.5" /> Enquire
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setOrderModal({ ...l, isCollective: false });
                        setOrderForm({
                          quantity_kg: String(l.quantity_kg),
                          shipping_address: user?.buyer_profile?.location || 'Pune APMC',
                          payment_method: 'upi',
                        });
                      }}
                      className="px-3 py-2 rounded-xl bg-[#1B4332] text-white text-xs font-bold cursor-pointer"
                    >
                      Buy Now
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => navigateTo(l.is_auction ? 'auctions' : 'sell')}
                    className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-bold cursor-pointer"
                  >
                    {l.is_auction ? 'View Auction' : 'Manage Lots'}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {subTab === 'collectives' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {collectives.map((c) => (
            <div key={c.id} className="stitch-card p-5 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-bold uppercase text-emerald-700 dark:text-emerald-400">
                    {c.crop_name} • {c.quality_grade}
                  </span>
                  <h3 className="text-base font-extrabold">{c.title}</h3>
                  <p className="text-xs text-slate-500">{c.location}</p>
                </div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase ${
                  c.status === 'ready'
                    ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                    : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                }`}>
                  {c.status}
                </span>
              </div>

              <div>
                <div className="flex justify-between text-xs font-bold mb-1">
                  <span>Pooled: {c.total_quantity_kg} / {c.target_quantity_kg} kg ({c.contributor_count} farmers)</span>
                  <span>{c.progress_pct}%</span>
                </div>
                <div className="h-2.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                  <div className="h-full bg-emerald-600 rounded-full" style={{ width: `${c.progress_pct}%` }} />
                </div>
              </div>

              <div className="text-xs text-slate-600 dark:text-slate-400 space-y-1">
                {c.contributions.map((ct) => (
                  <div key={ct.id}>• {ct.farmer_name}: <strong>{ct.quantity_kg} kg</strong> ({ct.quality_grade})</div>
                ))}
              </div>

              <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <div className="text-sm font-extrabold text-emerald-700 dark:text-emerald-400">
                  Asking ₹{c.asking_price_per_kg}/kg (₹{c.asking_price_per_qtl}/Qtl)
                </div>
                {user?.role === 'buyer' && c.status !== 'sold' && (
                  <button
                    type="button"
                    onClick={() => {
                      setOrderModal({ ...c, isCollective: true });
                      setOrderForm({
                        quantity_kg: String(c.total_quantity_kg),
                        shipping_address: user?.buyer_profile?.location || 'Coimbatore Hub',
                        payment_method: 'bank_transfer',
                      });
                    }}
                    className="px-4 py-2 rounded-xl bg-[#1B4332] text-white text-xs font-bold cursor-pointer"
                  >
                    Buy Bulk Lot
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {subTab === 'inventory' && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {[
              { id: 'all', label: 'All Inputs' },
              { id: 'seeds', label: 'Seeds' },
              { id: 'fertilizers', label: 'Fertilizers' },
              { id: 'crop_protection', label: 'Crop Protection' },
              { id: 'equipment', label: 'Harvest Crates & Gear' },
            ].map((cat) => (
              <button
                key={cat.id}
                type="button"
                onClick={() => setInvCategory(cat.id)}
                className={`px-3 py-1.5 rounded-full text-xs font-bold cursor-pointer ${
                  invCategory === cat.id ? 'bg-emerald-700 text-white' : 'bg-slate-100 dark:bg-slate-800'
                }`}
              >
                {cat.label}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {inventory.map((item) => (
              <div key={item.id} className="stitch-card overflow-hidden flex flex-col justify-between">
                <div>
                  {item.image_url && <img src={item.image_url} alt={item.name} className="w-full h-36 object-cover" />}
                  <div className="p-4 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-extrabold uppercase px-2 py-0.5 rounded bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300">
                        {item.badge || item.category}
                      </span>
                      <span className="text-[11px] font-bold text-slate-500">Stock: {item.stock_qty}</span>
                    </div>
                    <h3 className="text-sm font-extrabold">{item.name}</h3>
                    <p className="text-xs text-slate-500">{item.description}</p>
                    <p className="text-[11px] text-slate-400">Unit: {item.unit} • Crops: {item.crops}</p>
                  </div>
                </div>
                <div className="p-4 pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                  <div>
                    <span className="text-base font-extrabold text-emerald-700 dark:text-emerald-400">₹{item.price}</span>
                    <span className="text-xs text-slate-400 line-through ml-1.5">₹{item.mrp}</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => addToCart(item, 1)}
                    className="px-3.5 py-2 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white text-xs font-bold flex items-center gap-1 cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add to Cart
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {subTab === 'buyers' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {buyers.map((b) => (
            <div key={b.id} className="stitch-card p-5 space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <Building2 className="w-6 h-6 text-amber-600" />
                  <div>
                    <h3 className="text-sm font-extrabold">{b.business_name}</h3>
                    <p className="text-xs text-slate-500">{b.name} • {b.business_type}</p>
                  </div>
                </div>
                {b.verified && (
                  <span className="px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-[10px] font-bold flex items-center gap-1">
                    <CheckCircle2 className="w-3 h-3" /> Verified
                  </span>
                )}
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-300 space-y-1 pt-1">
                <div><strong>Location:</strong> {b.location}</div>
                <div><strong>Buying Crops:</strong> {b.preferred_crops}</div>
                <div><strong>Min Order:</strong> {b.min_order_kg} kg • <strong>Contact:</strong> {b.phone}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {enquiryModal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <form onSubmit={handleSendEnquiry} className="stitch-card w-full max-w-md p-6 space-y-3">
            <h3 className="text-base font-extrabold">Send Purchase Enquiry — {enquiryModal.crop_name}</h3>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-bold mb-1">Offer Price (₹/kg)</label>
                <input
                  type="number"
                  step="0.5"
                  value={enquiryForm.offered_price_per_kg}
                  onChange={(e) => setEnquiryForm({ ...enquiryForm, offered_price_per_kg: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold mb-1">Quantity (kg)</label>
                <input
                  type="number"
                  value={enquiryForm.requested_qty_kg}
                  onChange={(e) => setEnquiryForm({ ...enquiryForm, requested_qty_kg: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Message to Farmer *</label>
              <textarea
                required
                rows={3}
                value={enquiryForm.message}
                onChange={(e) => setEnquiryForm({ ...enquiryForm, message: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEnquiryModal(null)} className="px-4 py-2 rounded-xl border text-xs font-bold cursor-pointer">Cancel</button>
              <button type="submit" className="px-4 py-2 rounded-xl bg-[#1B4332] text-white text-xs font-bold cursor-pointer">Send Enquiry</button>
            </div>
          </form>
        </div>
      )}

      {orderModal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <form onSubmit={handlePlaceProduceOrder} className="stitch-card w-full max-w-md p-6 space-y-3">
            <h3 className="text-base font-extrabold">Confirm Produce Purchase</h3>
            <p className="text-xs text-slate-500">
              {orderModal.crop_name} • ₹{orderModal.expected_price_per_kg || orderModal.asking_price_per_kg}/kg
            </p>
            <div>
              <label className="block text-xs font-bold mb-1">Quantity (kg)</label>
              <input
                type="number"
                required
                value={orderForm.quantity_kg}
                onChange={(e) => setOrderForm({ ...orderForm, quantity_kg: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Delivery / Pickup Destination *</label>
              <input
                type="text"
                required
                value={orderForm.shipping_address}
                onChange={(e) => setOrderForm({ ...orderForm, shipping_address: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold mb-1">Payment Method</label>
              <select
                value={orderForm.payment_method}
                onChange={(e) => setOrderForm({ ...orderForm, payment_method: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              >
                <option value="upi">UPI Instant Settlement</option>
                <option value="bank_transfer">Bank Transfer (NEFT/RTGS)</option>
                <option value="cod">Cash on Delivery / Weighbridge</option>
              </select>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setOrderModal(null)} className="px-4 py-2 rounded-xl border text-xs font-bold cursor-pointer">Cancel</button>
              <button type="submit" className="px-4 py-2 rounded-xl bg-[#1B4332] text-white text-xs font-bold cursor-pointer">Confirm & Place Order</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
