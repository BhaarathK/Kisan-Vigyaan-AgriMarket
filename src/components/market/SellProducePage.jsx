import React, { useEffect, useState } from 'react';
import {
  Sprout,
  Upload,
  Pause,
  Play,
  Trash2,
  MessageSquare,
  Users,
  CheckCircle2,
  Plus,
} from 'lucide-react';
import { useApp } from '../../context/AppContext';
import { api } from '../../services/api';

export function SellProducePage() {
  const { user, voicePrefillListing, setVoicePrefillListing, showToast } = useApp();
  const [myListings, setMyListings] = useState([]);
  const [collectives, setCollectives] = useState([]);
  const [enquiriesMap, setEnquiriesMap] = useState({});
  const [replyText, setReplyText] = useState({});
  const [confirmPublish, setConfirmPublish] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [form, setForm] = useState({
    crop_name: 'Tomato',
    variety: 'Abhinav Hybrid',
    quantity_kg: '500',
    expected_price_per_kg: '26',
    harvest_date: new Date().toISOString().slice(0, 10),
    location: user?.farmer_profile ? `${user.farmer_profile.district}, ${user.farmer_profile.state}` : 'Sangli, Maharashtra',
    quality_grade: 'Grade A',
    description: 'Fresh harvested produce ready for pickup.',
    image_url: '',
    is_auction: false,
  });

  const [newPool, setNewPool] = useState({
    title: '',
    crop_name: 'Tomato',
    variety: 'Grade A Hybrid',
    target_quantity_kg: '1000',
    initial_quantity_kg: '250',
    asking_price_per_kg: '27',
    location: 'Coimbatore - Erode Cluster',
  });
  const [joinQty, setJoinQty] = useState({});

  useEffect(() => {
    if (voicePrefillListing) {
      setForm((prev) => ({
        ...prev,
        crop_name: voicePrefillListing.crop_name || prev.crop_name,
        quantity_kg: voicePrefillListing.quantity_kg ? String(voicePrefillListing.quantity_kg) : prev.quantity_kg,
        expected_price_per_kg: voicePrefillListing.expected_price_per_kg
          ? String(voicePrefillListing.expected_price_per_kg)
          : prev.expected_price_per_kg,
        location: voicePrefillListing.location || prev.location,
      }));
      showToast('Kisan Voice pre-filled your crop listing! Review and confirm to publish.');
      setVoicePrefillListing(null);
    }
  }, [voicePrefillListing, setVoicePrefillListing, showToast]);

  const loadData = async () => {
    try {
      const [mine, colls] = await Promise.all([
        user?.role === 'farmer' ? api.getListings({ mine: true }) : Promise.resolve({ items: [] }),
        api.getCollectives(),
      ]);
      const items = mine.items || [];
      setMyListings(items);
      setCollectives(colls || []);

      if (user?.role === 'farmer') {
        const map = {};
        await Promise.all(
          items.map(async (it) => {
            if (it.enquiry_count > 0) {
              try {
                map[it.id] = await api.getEnquiries(it.id);
              } catch {
                // ignore
              }
            }
          })
        );
        setEnquiriesMap(map);
      }
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const res = await api.uploadImage(file);
      setForm((prev) => ({ ...prev, image_url: res.image_url }));
      showToast('Crop photo uploaded securely');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      setUploading(false);
    }
  };

  const handlePublishSubmit = (e) => {
    e.preventDefault();
    setConfirmPublish(true);
  };

  const handleConfirmedPublish = async () => {
    try {
      await api.createListing({
        ...form,
        quantity_kg: Number(form.quantity_kg),
        expected_price_per_kg: Number(form.expected_price_per_kg),
        confirmed: true,
      });
      setConfirmPublish(false);
      showToast('Crop listing published to AgriMarket!');
      loadData();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleTogglePause = async (listing) => {
    const nextStatus = listing.status === 'active' ? 'paused' : 'active';
    try {
      await api.updateListing(listing.id, { status: nextStatus });
      showToast(`Listing marked ${nextStatus}`);
      loadData();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteListing(id);
      showToast('Listing removed');
      loadData();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleReply = async (enquiryId) => {
    const msg = (replyText[enquiryId] || '').trim();
    if (!msg) return;
    try {
      await api.replyEnquiry(enquiryId, msg);
      showToast('Reply sent to buyer');
      setReplyText((prev) => ({ ...prev, [enquiryId]: '' }));
      loadData();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleCreatePool = async (e) => {
    e.preventDefault();
    try {
      await api.createCollective({
        ...newPool,
        target_quantity_kg: Number(newPool.target_quantity_kg),
        initial_quantity_kg: Number(newPool.initial_quantity_kg),
        asking_price_per_kg: Number(newPool.asking_price_per_kg),
      });
      showToast('Collective selling pool created!');
      setNewPool({ ...newPool, title: '' });
      loadData();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  const handleJoinPool = async (poolId) => {
    const qty = Number(joinQty[poolId] || 0);
    if (qty <= 0) {
      showToast('Enter quantity in kg to contribute', 'error');
      return;
    }
    try {
      await api.joinCollective(poolId, { quantity_kg: qty, quality_grade: 'Grade A' });
      showToast(`Added ${qty} kg to collective pool!`);
      setJoinQty((prev) => ({ ...prev, [poolId]: '' }));
      loadData();
    } catch (err) {
      showToast(err.message, 'error');
    }
  };

  if (user?.role !== 'farmer') {
    return (
      <div className="stitch-card p-8 text-center">
        <h2 className="text-lg font-extrabold">Farmer Sell Portal</h2>
        <p className="text-xs text-slate-500 mt-1">
          You are signed in as a <strong>Buyer</strong>. Switch to or register a Farmer account to publish crop listings or join collective pools.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fadeIn">
      <div className="stitch-card p-5 sm:p-6">
        <div className="flex items-center gap-3 mb-4">
          <Sprout className="w-6 h-6 text-emerald-600" />
          <div>
            <h1 className="text-xl font-extrabold">Sell Produce & Create Crop Listing</h1>
            <p className="text-xs text-slate-500">
              Publish directly to buyers or enable Reverse Auction bidding. Explicit confirmation is required before publishing.
            </p>
          </div>
        </div>

        <form onSubmit={handlePublishSubmit} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-bold mb-1">Crop Name *</label>
            <input
              type="text"
              required
              value={form.crop_name}
              onChange={(e) => setForm({ ...form, crop_name: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Variety *</label>
            <input
              type="text"
              required
              value={form.variety}
              onChange={(e) => setForm({ ...form, variety: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Available Quantity (kg) *</label>
            <input
              type="number"
              required
              min="1"
              value={form.quantity_kg}
              onChange={(e) => setForm({ ...form, quantity_kg: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Expected Price (₹/kg) *</label>
            <input
              type="number"
              required
              step="0.5"
              min="1"
              value={form.expected_price_per_kg}
              onChange={(e) => setForm({ ...form, expected_price_per_kg: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Harvest Date *</label>
            <input
              type="date"
              required
              value={form.harvest_date}
              onChange={(e) => setForm({ ...form, harvest_date: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Farm Location *</label>
            <input
              type="text"
              required
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Quality Grade</label>
            <select
              value={form.quality_grade}
              onChange={(e) => setForm({ ...form, quality_grade: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            >
              <option value="Grade A Export">Grade A Export</option>
              <option value="Grade A">Grade A</option>
              <option value="Grade B">Grade B</option>
              <option value="Organic Certified">Organic Certified</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold mb-1">Upload Crop Photo (Optional)</label>
            <label className="flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl border border-dashed border-emerald-400 text-xs font-bold cursor-pointer">
              <Upload className="w-4 h-4 text-emerald-600" />
              <span>{uploading ? 'Uploading...' : form.image_url ? 'Photo Uploaded ✓' : 'Choose JPG/PNG'}</span>
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImageUpload} className="hidden" />
            </label>
          </div>
          <div className="flex items-center gap-2 pt-5">
            <input
              id="auctionToggle"
              type="checkbox"
              checked={form.is_auction}
              onChange={(e) => setForm({ ...form, is_auction: e.target.checked })}
              className="w-4 h-4 accent-emerald-600"
            />
            <label htmlFor="auctionToggle" className="text-xs font-bold cursor-pointer">
              Enable Reverse Auction (Accept competitive bids)
            </label>
          </div>
          <div className="sm:col-span-2 lg:col-span-3">
            <label className="block text-xs font-bold mb-1">Notes / Packaging Details</label>
            <input
              type="text"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
            />
          </div>
          <div className="sm:col-span-2 lg:col-span-3 flex justify-end">
            <button
              type="submit"
              className="px-6 py-3 rounded-xl bg-[#1B4332] hover:bg-[#2D6A4F] text-white font-bold text-sm cursor-pointer"
            >
              Review & Publish Listing
            </button>
          </div>
        </form>
      </div>

      {confirmPublish && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <div className="stitch-card w-full max-w-md p-6 space-y-4">
            <h3 className="text-base font-extrabold flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-emerald-600" /> Confirm Crop Listing Publication
            </h3>
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-900 text-xs space-y-1">
              <div><strong>Crop:</strong> {form.crop_name} ({form.variety})</div>
              <div><strong>Quantity:</strong> {form.quantity_kg} kg</div>
              <div><strong>Expected Rate:</strong> ₹{form.expected_price_per_kg}/kg (₹{Number(form.expected_price_per_kg) * 100}/Qtl)</div>
              <div><strong>Location:</strong> {form.location}</div>
              <div><strong>Auction Mode:</strong> {form.is_auction ? 'Enabled (Reverse Auction)' : 'Direct Sale'}</div>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setConfirmPublish(false)} className="px-4 py-2 rounded-xl border text-xs font-bold cursor-pointer">
                Edit Details
              </button>
              <button type="button" onClick={handleConfirmedPublish} className="px-4 py-2 rounded-xl bg-[#1B4332] text-white text-xs font-bold cursor-pointer">
                Confirm & Publish Live
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="stitch-card p-5 space-y-4">
        <h2 className="text-base font-extrabold">My Published Listings ({myListings.length})</h2>
        {myListings.length === 0 ? (
          <p className="text-xs text-slate-500">No listings published yet.</p>
        ) : (
          <div className="space-y-3">
            {myListings.map((l) => (
              <div key={l.id} className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="text-sm font-extrabold">{l.crop_name} ({l.variety}) — {l.quantity_kg} kg</div>
                    <div className="text-xs text-slate-500">
                      ₹{l.expected_price_per_kg}/kg • {l.location} • Status: <strong className="uppercase">{l.status}</strong>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleTogglePause(l)}
                      className="px-3 py-1.5 rounded-xl border text-xs font-bold flex items-center gap-1 cursor-pointer"
                    >
                      {l.status === 'active' ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                      {l.status === 'active' ? 'Pause' : 'Activate'}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(l.id)}
                      className="px-3 py-1.5 rounded-xl bg-rose-50 dark:bg-rose-950/50 text-rose-700 dark:text-rose-300 text-xs font-bold flex items-center gap-1 cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" /> Remove
                    </button>
                  </div>
                </div>

                {enquiriesMap[l.id]?.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 space-y-2">
                    <div className="text-xs font-bold flex items-center gap-1 text-emerald-700 dark:text-emerald-400">
                      <MessageSquare className="w-3.5 h-3.5" /> Buyer Enquiries ({enquiriesMap[l.id].length})
                    </div>
                    {enquiriesMap[l.id].map((enq) => (
                      <div key={enq.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 text-xs space-y-1.5">
                        <div>
                          <strong>{enq.buyer_name}</strong> ({enq.buyer_business}) — Offer: ₹{enq.offered_price_per_kg || '-'}/kg for {enq.requested_qty_kg || '-'} kg
                        </div>
                        <div className="text-slate-600 dark:text-slate-300">“{enq.message}”</div>
                        {enq.reply_message ? (
                          <div className="text-emerald-700 dark:text-emerald-400 font-semibold">Your reply: {enq.reply_message}</div>
                        ) : (
                          <div className="flex gap-2">
                            <input
                              type="text"
                              value={replyText[enq.id] || ''}
                              onChange={(e) => setReplyText({ ...replyText, [enq.id]: e.target.value })}
                              placeholder="Type reply to buyer..."
                              className="flex-1 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
                            />
                            <button
                              type="button"
                              onClick={() => handleReply(enq.id)}
                              className="px-3 py-1.5 rounded-lg bg-[#1B4332] text-white font-bold text-xs cursor-pointer"
                            >
                              Reply
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="stitch-card p-5 space-y-4">
        <div className="flex items-center gap-2.5">
          <Users className="w-5 h-5 text-emerald-600" />
          <div>
            <h2 className="text-base font-extrabold">Collective Selling Pools (Combine Small-Farmer Produce)</h2>
            <p className="text-xs text-slate-500">Pool 200 kg + 300 kg + 500 kg with nearby farmers to attract 1,000 kg+ bulk buyers</p>
          </div>
        </div>

        <form onSubmit={handleCreatePool} className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-900">
          <input
            type="text"
            required
            placeholder="Pool Title (e.g. Sangli Tomato Pool)"
            value={newPool.title}
            onChange={(e) => setNewPool({ ...newPool, title: e.target.value })}
            className="sm:col-span-2 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
          />
          <input
            type="text"
            required
            placeholder="Crop"
            value={newPool.crop_name}
            onChange={(e) => setNewPool({ ...newPool, crop_name: e.target.value })}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
          />
          <input
            type="number"
            required
            placeholder="Target kg (1000)"
            value={newPool.target_quantity_kg}
            onChange={(e) => setNewPool({ ...newPool, target_quantity_kg: e.target.value })}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
          />
          <input
            type="number"
            required
            placeholder="Your kg (200)"
            value={newPool.initial_quantity_kg}
            onChange={(e) => setNewPool({ ...newPool, initial_quantity_kg: e.target.value })}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
          />
          <button type="submit" className="px-3 py-2 rounded-xl bg-[#1B4332] text-white font-bold text-xs flex items-center justify-center gap-1 cursor-pointer">
            <Plus className="w-3.5 h-3.5" /> Start Pool
          </button>
        </form>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {collectives.map((c) => (
            <div key={c.id} className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2">
              <div className="flex justify-between items-start gap-2">
                <div>
                  <div className="text-sm font-extrabold">{c.title}</div>
                  <div className="text-xs text-slate-500">{c.crop_name} • {c.location} • ₹{c.asking_price_per_kg}/kg</div>
                </div>
                <span className="text-xs font-extrabold text-emerald-700 dark:text-emerald-400">
                  {c.total_quantity_kg} / {c.target_quantity_kg} kg
                </span>
              </div>
              {c.status !== 'sold' && (
                <div className="flex gap-2 pt-1">
                  <input
                    type="number"
                    min="10"
                    placeholder="Add your kg (e.g. 300)"
                    value={joinQty[c.id] || ''}
                    onChange={(e) => setJoinQty({ ...joinQty, [c.id]: e.target.value })}
                    className="flex-1 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => handleJoinPool(c.id)}
                    className="px-3.5 py-1.5 rounded-xl bg-emerald-700 text-white font-bold text-xs cursor-pointer"
                  >
                    Contribute & Join
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
