"""Sell Produce & Collective Selling page (1-to-1 parity with SellProducePage.jsx)."""

import uuid
from datetime import date
from pathlib import Path

import streamlit as st
from sqlalchemy import desc

from backend.config import MAX_UPLOAD_SIZE_BYTES, UPLOAD_DIR
from backend.main import _serialize_collective, _serialize_listing
from backend.models import (
    BuyerEnquiry,
    CollectiveContribution,
    CollectiveListing,
    CropListing,
    Notification,
)
from streamlit_ui.state import db_session, show_toast

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def render_sell_page() -> None:
    user = st.session_state.user
    if user["role"] != "farmer":
        st.info("You are signed in as a **Buyer**. Switch to or register a Farmer account to publish crop listings or join collective pools.")
        return

    st.subheader("🌾 Sell Produce & Create Crop Listing")
    st.caption("Publish directly to buyers or enable Reverse Auction bidding. Explicit confirmation is required before publishing.")

    fp = user.get("farmer_profile") or {}
    default_loc = f"{fp.get('district', 'Sangli')}, {fp.get('state', 'Maharashtra')}"

    if "sell_crop_name" not in st.session_state:
        st.session_state.sell_crop_name = "Tomato"
    if "sell_qty_kg" not in st.session_state:
        st.session_state.sell_qty_kg = 500.0
    if "sell_price_kg" not in st.session_state:
        st.session_state.sell_price_kg = 26.0
    if "sell_location" not in st.session_state:
        st.session_state.sell_location = default_loc

    # Apply Voice-to-Action prefill if present
    prefill = st.session_state.get("voice_prefill_listing")
    if prefill:
        st.session_state.sell_crop_name = prefill.get("crop_name") or st.session_state.sell_crop_name
        if prefill.get("quantity_kg"):
            st.session_state.sell_qty_kg = float(prefill["quantity_kg"])
        if prefill.get("expected_price_per_kg"):
            st.session_state.sell_price_kg = float(prefill["expected_price_per_kg"])
        if prefill.get("location"):
            st.session_state.sell_location = prefill["location"]
        st.session_state.voice_prefill_listing = None
        st.info("🎙️ Kisan Voice pre-filled your crop listing! Review all fields and confirm to publish.")

    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            crop_name = st.text_input("Crop Name *", key="sell_crop_name")
            price_kg = st.number_input("Expected Price (₹/kg) *", min_value=1.0, step=0.5, key="sell_price_kg")
            quality_grade = st.selectbox("Quality Grade", ["Grade A Export", "Grade A", "Grade B", "Organic Certified"])
        with c2:
            variety = st.text_input("Variety *", value="Abhinav Hybrid")
            harvest_date = st.date_input("Harvest Date *", value=date.today()).isoformat()
            uploaded_file = st.file_uploader("Upload Crop Photo (Optional JPG/PNG/WEBP)", type=["jpg", "jpeg", "png", "webp"])
        with c3:
            qty_kg = st.number_input("Available Quantity (kg) *", min_value=1.0, step=10.0, key="sell_qty_kg")
            location = st.text_input("Farm Location *", key="sell_location")
            is_auction = st.checkbox("Enable Reverse Auction (Accept competitive bids)", value=False)

        description = st.text_input("Notes / Packaging Details", value="Fresh harvested produce ready for pickup.")

        if st.button("Review & Publish Listing", type="primary"):
            saved_img_url = ""
            if uploaded_file is not None:
                ext = Path(uploaded_file.name).suffix.lower()
                raw = uploaded_file.getvalue()
                if ext not in ALLOWED_EXTENSIONS:
                    st.error("Only JPG, PNG, or WEBP crop images are allowed.")
                    return
                if len(raw) > MAX_UPLOAD_SIZE_BYTES:
                    st.error("Image exceeds maximum allowed size (5 MB).")
                    return
                safe_name = f"crop_{uuid.uuid4().hex[:12]}{ext}"
                (UPLOAD_DIR / safe_name).write_bytes(raw)
                saved_img_url = f"/uploads/{safe_name}"

            st.session_state.pending_listing_review = {
                "crop_name": crop_name.strip().title(),
                "variety": variety.strip(),
                "quantity_kg": float(qty_kg),
                "expected_price_per_kg": float(price_kg),
                "harvest_date": harvest_date,
                "location": location.strip(),
                "quality_grade": quality_grade,
                "description": description,
                "image_url": saved_img_url,
                "is_auction": is_auction,
            }

    # Explicit Confirmation Gate (matches Confirm Crop Listing Publication modal)
    pending = st.session_state.get("pending_listing_review")
    if pending:
        with st.container(border=True):
            st.warning("### ✅ Confirm Crop Listing Publication")
            st.markdown(
                f"- **Crop:** {pending['crop_name']} ({pending['variety']})\n"
                f"- **Quantity:** {pending['quantity_kg']} kg\n"
                f"- **Expected Rate:** ₹{pending['expected_price_per_kg']}/kg (₹{pending['expected_price_per_kg'] * 100:.0f}/Qtl)\n"
                f"- **Location:** {pending['location']}\n"
                f"- **Auction Mode:** {'Enabled (Reverse Auction)' if pending['is_auction'] else 'Direct Sale'}"
            )
            conf_l, conf_r = st.columns(2)
            with conf_l:
                if st.button("Edit Details", use_container_width=True, key="cancel_pub_btn"):
                    st.session_state.pending_listing_review = None
                    st.rerun()
            with conf_r:
                if st.button("Confirm & Publish Live", type="primary", use_container_width=True, key="confirm_pub_btn"):
                    with db_session() as db:
                        listing = CropListing(
                            farmer_id=user["id"],
                            crop_name=pending["crop_name"],
                            variety=pending["variety"],
                            quantity_kg=pending["quantity_kg"],
                            expected_price_per_kg=pending["expected_price_per_kg"],
                            expected_price_per_qtl=round(pending["expected_price_per_kg"] * 100.0, 2),
                            harvest_date=pending["harvest_date"],
                            location=pending["location"],
                            district=fp.get("district", ""),
                            state=fp.get("state", ""),
                            quality_grade=pending["quality_grade"],
                            description=pending["description"],
                            image_url=pending["image_url"],
                            is_auction=pending["is_auction"],
                            status="active",
                        )
                        db.add(listing)
                        db.commit()
                    st.session_state.pending_listing_review = None
                    show_toast("Crop listing published to AgriMarket!")
                    st.rerun()

    st.divider()

    # My Published Listings & Buyer Enquiries
    with db_session() as db:
        mine_rows = (
            db.query(CropListing)
            .filter(CropListing.farmer_id == user["id"])
            .order_by(desc(CropListing.created_at))
            .all()
        )
        my_listings = [_serialize_listing(l) for l in mine_rows]
        enquiries_map = {}
        for l in mine_rows:
            if l.enquiries:
                enquiries_map[l.id] = [
                    {
                        "id": e.id,
                        "buyer_id": e.buyer_id,
                        "buyer_name": e.buyer.name if e.buyer else "Buyer",
                        "buyer_business": e.buyer.buyer_profile.business_name if (e.buyer and e.buyer.buyer_profile) else "",
                        "offered_price_per_kg": e.offered_price_per_kg,
                        "requested_qty_kg": e.requested_qty_kg,
                        "message": e.message,
                        "reply_message": e.reply_message,
                    }
                    for e in sorted(l.enquiries, key=lambda x: x.created_at, reverse=True)
                ]
        collectives = [_serialize_collective(c) for c in db.query(CollectiveListing).order_by(desc(CollectiveListing.created_at)).all()]

    st.subheader(f"📋 My Published Listings ({len(my_listings)})")
    if not my_listings:
        st.caption("No listings published yet.")
    else:
        for l in my_listings:
            with st.container(border=True):
                row_l, row_b1, row_b2 = st.columns([6, 1.5, 1.5])
                with row_l:
                    st.markdown(
                        f"**{l['crop_name']} ({l['variety']}) — {l['quantity_kg']} kg**  \n"
                        f"₹{l['expected_price_per_kg']}/kg • {l['location']} • Status: **`{l['status'].upper()}`**"
                    )
                with row_b1:
                    next_st = "paused" if l["status"] == "active" else "active"
                    lbl = "⏸️ Pause" if l["status"] == "active" else "▶️ Activate"
                    if st.button(lbl, key=f"toggle_l_{l['id']}", use_container_width=True):
                        with db_session() as db:
                            row = db.query(CropListing).filter(CropListing.id == l["id"], CropListing.farmer_id == user["id"]).first()
                            if row:
                                row.status = next_st
                                db.commit()
                        show_toast(f"Listing marked {next_st}")
                        st.rerun()
                with row_b2:
                    if st.button("🗑️ Remove", key=f"del_l_{l['id']}", use_container_width=True):
                        with db_session() as db:
                            row = db.query(CropListing).filter(CropListing.id == l["id"], CropListing.farmer_id == user["id"]).first()
                            if row:
                                db.delete(row)
                                db.commit()
                        show_toast("Listing removed")
                        st.rerun()

                # Buyer Enquiries
                enqs = enquiries_map.get(l["id"], [])
                if enqs:
                    st.markdown(f"**💬 Buyer Enquiries ({len(enqs)})**")
                    for enq in enqs:
                        st.caption(
                            f"**{enq['buyer_name']}** ({enq['buyer_business']}) — "
                            f"Offer: ₹{enq['offered_price_per_kg'] or '-'}/kg for {enq['requested_qty_kg'] or '-'} kg: “{enq['message']}”"
                        )
                        if enq["reply_message"]:
                            st.success(f"Your reply: {enq['reply_message']}")
                        else:
                            rc1, rc2 = st.columns([5, 1])
                            with rc1:
                                rep_txt = st.text_input("Type reply", key=f"rep_in_{enq['id']}", label_visibility="collapsed", placeholder="Type reply to buyer...")
                            with rc2:
                                if st.button("Reply", key=f"rep_btn_{enq['id']}", use_container_width=True) and rep_txt.strip():
                                    with db_session() as db:
                                        erow = db.query(BuyerEnquiry).filter(BuyerEnquiry.id == enq["id"]).first()
                                        if erow:
                                            erow.reply_message = rep_txt.strip()
                                            erow.status = "replied"
                                            db.add(Notification(
                                                user_id=erow.buyer_id,
                                                title="Farmer Replied to Your Enquiry",
                                                message=f"{user['name']}: {erow.reply_message[:120]}",
                                                category="enquiry",
                                                related_id=erow.listing_id,
                                            ))
                                            db.commit()
                                    show_toast("Reply sent to buyer")
                                    st.rerun()

    st.divider()
    st.subheader("👥 Collective Selling Pools (Combine Small-Farmer Produce)")
    st.caption("Pool 200 kg + 300 kg + 500 kg with nearby farmers to attract 1,000 kg+ bulk buyers.")

    with st.form("create_pool_form"):
        pc1, pc2, pc3, pc4, pc5 = st.columns([2, 1, 1, 1, 1])
        with pc1:
            p_title = st.text_input("Pool Title *", placeholder="e.g. Sangli Tomato Pool")
        with pc2:
            p_crop = st.text_input("Crop *", value="Tomato")
        with pc3:
            p_target = st.number_input("Target kg", min_value=50.0, value=1000.0, step=100.0)
        with pc4:
            p_init = st.number_input("Your kg", min_value=10.0, value=250.0, step=50.0)
        with pc5:
            p_ask = st.number_input("Asking ₹/kg", min_value=1.0, value=27.0, step=0.5)
        p_loc = st.text_input("Cluster Location", value=default_loc)
        if st.form_submit_button("➕ Start Collective Pool"):
            if not p_title.strip():
                st.error("Pool title is required.")
            else:
                with db_session() as db:
                    c = CollectiveListing(
                        title=p_title.strip(),
                        crop_name=p_crop.strip().title(),
                        variety="Grade A Hybrid",
                        target_quantity_kg=float(p_target),
                        total_quantity_kg=float(p_init),
                        asking_price_per_kg=float(p_ask),
                        location=p_loc.strip(),
                        quality_grade="Grade A Pooled",
                        status="ready" if p_init >= p_target else "open",
                        created_by_id=user["id"],
                    )
                    db.add(c)
                    db.flush()
                    db.add(CollectiveContribution(
                        collective_id=c.id,
                        farmer_id=user["id"],
                        quantity_kg=float(p_init),
                        quality_grade="Grade A",
                        notes="Pool initiator",
                    ))
                    db.commit()
                show_toast("Collective selling pool created!")
                st.rerun()

    p_cols = st.columns(2)
    for idx, c in enumerate(collectives):
        with p_cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"**{c['title']}**  \n`{c['crop_name']}` • {c['location']} • ₹{c['asking_price_per_kg']}/kg")
                st.progress(min(100, int(c["progress_pct"])) / 100.0, text=f"{c['total_quantity_kg']} / {c['target_quantity_kg']} kg")
                if c["status"] != "sold":
                    jc1, jc2 = st.columns([3, 2])
                    with jc1:
                        j_qty = st.number_input("Add your kg", min_value=10.0, value=300.0, step=50.0, key=f"join_q_{c['id']}")
                    with jc2:
                        st.write("")
                        st.write("")
                        if st.button("Contribute & Join", key=f"join_btn_{c['id']}", use_container_width=True):
                            with db_session() as db:
                                crow = db.query(CollectiveListing).filter(CollectiveListing.id == c["id"]).first()
                                if crow and crow.status != "sold":
                                    db.add(CollectiveContribution(
                                        collective_id=crow.id,
                                        farmer_id=user["id"],
                                        quantity_kg=float(j_qty),
                                        quality_grade="Grade A",
                                        notes="Member contribution",
                                    ))
                                    crow.total_quantity_kg = round(crow.total_quantity_kg + float(j_qty), 2)
                                    if crow.total_quantity_kg >= crow.target_quantity_kg:
                                        crow.status = "ready"
                                    db.commit()
                            show_toast(f"Added {j_qty:.0f} kg to collective pool!")
                            st.rerun()
