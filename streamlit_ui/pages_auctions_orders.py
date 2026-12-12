"""Reverse Auctions & Orders/Delivery/Payment Tracking pages (1-to-1 parity with AuctionsPage.jsx & OrdersPage.jsx)."""

import json
import secrets
import streamlit as st
from sqlalchemy import desc

from backend.main import _serialize_listing, _serialize_order
from backend.models import (
    Bid,
    CropListing,
    Delivery,
    Notification,
    Order,
    PaymentStatus,
)
from streamlit_ui.state import db_session, show_toast

DELIVERY_STEPS = ["confirmed", "packed", "in_transit", "delivered"]


def render_auctions_page() -> None:
    user = st.session_state.user
    h_l, h_r = st.columns([5, 1])
    with h_l:
        st.subheader("🔨 Reverse Auctions & Competitive Bidding")
        st.caption("Buyers compete with higher price offers; farmers review bid history and accept only with explicit confirmation.")
    with h_r:
        st.button("🔄 Refresh Bids", key="auc_refresh_btn", use_container_width=True)

    with db_session() as db:
        rows = (
            db.query(CropListing)
            .filter(CropListing.is_auction == True)  # noqa: E712
            .order_by(desc(CropListing.created_at))
            .all()
        )
        auctions = []
        for l in rows:
            item = _serialize_listing(l)
            item["bids"] = [
                {
                    "id": b.id,
                    "buyer_id": b.buyer_id,
                    "buyer_name": b.buyer.name if b.buyer else "Buyer",
                    "buyer_business": b.buyer.buyer_profile.business_name if (b.buyer and b.buyer.buyer_profile) else "",
                    "offer_price_per_kg": b.offer_price_per_kg,
                    "offer_price_per_qtl": b.offer_price_per_qtl,
                    "quantity_kg": b.quantity_kg,
                    "message": b.message,
                    "status": b.status,
                    "created_at": b.created_at.isoformat() if b.created_at else "",
                }
                for b in sorted(l.bids, key=lambda x: x.created_at, reverse=True)
            ]
            auctions.append(item)

    if not auctions:
        st.info("No reverse auctions active yet. Farmers can enable Reverse Auction in Sell Produce.")
        return

    for auc in auctions:
        is_owner = user["id"] == auc["farmer_id"]
        with st.container(border=True):
            top1, top2 = st.columns([4, 1])
            with top1:
                st.markdown(f"`{auc['crop_name']} • {auc['quality_grade']}` • Status: **`{auc['status'].upper()}`**")
                st.markdown(f"### {auc['variety']} — {auc['quantity_kg']} kg")
                st.caption(f"Farmer: {auc['farmer_name']} • {auc['location']} • Reserve Rate: ₹{auc['expected_price_per_kg']}/kg")
            with top2:
                hi = f"₹{auc['highest_bid_per_kg']}/kg" if auc["highest_bid_per_kg"] else "No bids yet"
                st.metric("Highest Offer", hi)

            if user["role"] == "buyer" and auc["status"] == "active":
                with st.form(f"bid_form_{auc['id']}"):
                    bc1, bc2, bc3, bc4 = st.columns([1.2, 1.2, 2, 1.3])
                    with bc1:
                        suggested = float((auc["highest_bid_per_kg"] or auc["expected_price_per_kg"]) + 1)
                        b_price = st.number_input("Offer ₹/kg", min_value=1.0, value=suggested, step=0.5)
                    with bc2:
                        b_qty = st.number_input("Qty kg", min_value=1.0, max_value=float(auc["quantity_kg"]), value=float(auc["quantity_kg"]))
                    with bc3:
                        b_msg = st.text_input("Pickup / payment note", value="Immediate pickup & settlement")
                    with bc4:
                        st.write("")
                        st.write("")
                        if st.form_submit_button("Submit Bid", type="primary", use_container_width=True):
                            with db_session() as db:
                                bid = Bid(
                                    listing_id=auc["id"],
                                    buyer_id=user["id"],
                                    offer_price_per_kg=float(b_price),
                                    offer_price_per_qtl=round(float(b_price) * 100.0, 2),
                                    quantity_kg=float(b_qty),
                                    message=b_msg,
                                    status="pending",
                                )
                                db.add(bid)
                                db.add(Notification(
                                    user_id=auc["farmer_id"],
                                    title=f"New Bid on {auc['crop_name']}",
                                    message=f"{user['name']} offered ₹{b_price}/kg for {b_qty} kg.",
                                    category="bid",
                                    related_id=auc["id"],
                                ))
                                db.commit()
                            show_toast(f"Bid of ₹{b_price}/kg submitted!")
                            st.rerun()

            st.markdown(f"**Bid History ({len(auc['bids'])})**")
            if not auc["bids"]:
                st.caption("Waiting for buyer bids.")
            else:
                for b in auc["bids"]:
                    c_info, c_act = st.columns([5, 2])
                    with c_info:
                        biz = f" ({b['buyer_business']})" if b["buyer_business"] else ""
                        st.markdown(
                            f"**{b['buyer_name']}**{biz} — **₹{b['offer_price_per_kg']}/kg** (₹{b['offer_price_per_qtl']}/Qtl)  \n"
                            f"Qty: {b['quantity_kg']} kg • Status: `{b['status'].upper()}` • {b['message']}"
                        )
                    with c_act:
                        if is_owner and b["status"] == "pending" and auc["status"] == "active":
                            a_col, r_col = st.columns(2)
                            with a_col:
                                if st.button("✅ Accept", key=f"acc_bid_{b['id']}", use_container_width=True):
                                    st.session_state.confirm_accept_bid = {"bid": b, "auc": auc}
                            with r_col:
                                if st.button("❌ Reject", key=f"rej_bid_{b['id']}", use_container_width=True):
                                    with db_session() as db:
                                        brow = db.query(Bid).filter(Bid.id == b["id"]).first()
                                        if brow and brow.status == "pending":
                                            brow.status = "rejected"
                                            db.add(Notification(
                                                user_id=brow.buyer_id,
                                                title=f"Bid Update ({auc['crop_name']})",
                                                message=f"Your bid of ₹{brow.offer_price_per_kg}/kg on {auc['crop_name']} was not accepted.",
                                                category="bid",
                                                related_id=auc["id"],
                                            ))
                                            db.commit()
                                    show_toast("Bid rejected.")
                                    st.rerun()

    # Confirmation Box for Bid Acceptance
    pending_acc = st.session_state.get("confirm_accept_bid")
    if pending_acc:
        b = pending_acc["bid"]
        auc = pending_acc["auc"]
        with st.container(border=True):
            st.warning(
                f"### Confirm Accepting Bid\n"
                f"Accept **{b['buyer_name']}**'s offer of **₹{b['offer_price_per_kg']}/kg** for "
                f"**{b['quantity_kg']} kg** of **{auc['crop_name']}**? This marks your listing sold and creates a confirmed order."
            )
            c_no, c_yes = st.columns(2)
            with c_no:
                if st.button("Cancel", key="cancel_acc_bid", use_container_width=True):
                    st.session_state.confirm_accept_bid = None
                    st.rerun()
            with c_yes:
                if st.button("Confirm & Accept Bid", type="primary", key="do_acc_bid", use_container_width=True):
                    with db_session() as db:
                        brow = db.query(Bid).filter(Bid.id == b["id"]).first()
                        if brow and brow.status == "pending":
                            lrow = brow.listing
                            brow.status = "accepted"
                            lrow.status = "sold"
                            for other in lrow.bids:
                                if other.id != brow.id and other.status == "pending":
                                    other.status = "rejected"
                            subtotal = round(brow.offer_price_per_kg * brow.quantity_kg, 2)
                            delivery_fee = 450.0
                            order_num = f"KM-{secrets.randbelow(900000) + 100000}"
                            drop_loc = (
                                brow.buyer.buyer_profile.location
                                if (brow.buyer and brow.buyer.buyer_profile)
                                else "Buyer Warehouse"
                            )
                            order = Order(
                                order_number=order_num,
                                buyer_id=brow.buyer_id,
                                seller_id=lrow.farmer_id,
                                order_type="auction",
                                listing_id=lrow.id,
                                title=f"{lrow.crop_name} ({lrow.variety}) - {brow.quantity_kg:.0f} kg [Auction]",
                                items_json=json.dumps([{"name": lrow.crop_name, "quantity_kg": brow.quantity_kg, "unit_price": brow.offer_price_per_kg}]),
                                quantity_kg=brow.quantity_kg,
                                subtotal=subtotal,
                                delivery_fee=delivery_fee,
                                total_amount=round(subtotal + delivery_fee, 2),
                                shipping_address=drop_loc,
                                notes=f"Accepted bid #{brow.id}",
                                status="confirmed",
                            )
                            db.add(order)
                            db.flush()
                            db.add(Delivery(
                                order_id=order.id,
                                tracking_number=f"TRK-{secrets.randbelow(900000) + 100000}",
                                pickup_location=lrow.location,
                                drop_location=drop_loc,
                                status="confirmed",
                            ))
                            db.add(PaymentStatus(
                                order_id=order.id,
                                method="bank_transfer",
                                transaction_ref=f"AUC-{secrets.randbelow(9000000) + 1000000}",
                                amount=order.total_amount,
                                status="pending",
                            ))
                            db.add(Notification(
                                user_id=brow.buyer_id,
                                title=f"Your Bid Was Accepted! ({lrow.crop_name})",
                                message=f"{user['name']} accepted your bid of ₹{brow.offer_price_per_kg}/kg. Order {order_num} created.",
                                category="order",
                                related_id=order.id,
                            ))
                            db.commit()
                            show_toast(f"Bid accepted! Order {order_num} created.")
                    st.session_state.confirm_accept_bid = None
                    st.rerun()


def render_orders_page() -> None:
    user = st.session_state.user
    o_l, o_r = st.columns([5, 1])
    with o_l:
        st.subheader("📦 My Orders, Delivery Tracking & Payment History")
        st.caption("Track produce sales, auction settlements, collective lots, and agri-input deliveries.")
    with o_r:
        st.button("🔄 Refresh", key="ord_refresh_btn", use_container_width=True)

    with db_session() as db:
        rows = (
            db.query(Order)
            .filter((Order.buyer_id == user["id"]) | (Order.seller_id == user["id"]))
            .order_by(desc(Order.created_at))
            .all()
        )
        orders = [_serialize_order(o) for o in rows]

    if not orders:
        st.info("No orders yet. Purchase agri-inputs from Inventory or sell/buy produce in AgriMarket.")
        return

    for o in orders:
        with st.container(border=True):
            top1, top2 = st.columns([4, 1.2])
            with top1:
                st.markdown(f"**{o['order_number']}** • `{o['order_type'].upper()}` • Status: **`{o['status'].upper()}`**")
                st.markdown(f"### {o['title']}")
                st.caption(f"Buyer: {o['buyer_name']} • Seller: {o['seller_name']} • Destination: {o['shipping_address']}")
            with top2:
                st.metric("Total", f"₹{o['total_amount']:,.0f}", f"Sub ₹{o['subtotal']} + Del ₹{o['delivery_fee']}")

            if o["status"] != "cancelled":
                idx = DELIVERY_STEPS.index(o["status"]) if o["status"] in DELIVERY_STEPS else 0
                st.progress((idx + 1) / len(DELIVERY_STEPS), text=" → ".join([s.replace("_", " ").upper() for s in DELIVERY_STEPS[: idx + 1]]))

            d_col, p_col = st.columns(2)
            with d_col:
                if o.get("delivery"):
                    d = o["delivery"]
                    st.info(
                        f"🚚 **Tracking:** {d['tracking_number']} ({d['carrier_name']})  \n"
                        f"{d['pickup_location']} → {d['drop_location']} • {d['estimated_delivery']}"
                    )
            with p_col:
                if o.get("payment"):
                    p = o["payment"]
                    st.info(
                        f"💳 **Payment:** `{p['status'].upper()}` ({p['method'].upper()})  \n"
                        f"Ref: {p['transaction_ref']} • ₹{p['amount']}"
                    )

            if o["status"] not in ("delivered", "cancelled"):
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("Advance Delivery Stage", key=f"adv_ord_{o['id']}", use_container_width=True):
                        cur_idx = DELIVERY_STEPS.index(o["status"]) if o["status"] in DELIVERY_STEPS else 0
                        if cur_idx < len(DELIVERY_STEPS) - 1:
                            nxt = DELIVERY_STEPS[cur_idx + 1]
                            with db_session() as db:
                                orow = db.query(Order).filter(Order.id == o["id"]).first()
                                if orow:
                                    orow.status = nxt
                                    if orow.delivery:
                                        orow.delivery.status = nxt
                                    if orow.payment and nxt == "delivered" and orow.payment.status == "pending":
                                        orow.payment.status = "paid"
                                    db.commit()
                            show_toast(f"Order {o['order_number']} updated to {nxt}")
                            st.rerun()
                with b2:
                    if st.button("❌ Cancel Order", key=f"can_ord_req_{o['id']}", use_container_width=True):
                        st.session_state.confirm_cancel_order_id = o["id"]

    cancel_id = st.session_state.get("confirm_cancel_order_id")
    if cancel_id:
        with st.container(border=True):
            st.warning("### Confirm Order Cancellation\nAre you sure you want to cancel this order? Paid transactions will be marked refunded.")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Keep Order", key="keep_ord_btn", use_container_width=True):
                    st.session_state.confirm_cancel_order_id = None
                    st.rerun()
            with c2:
                if st.button("Confirm Cancel", type="primary", key="do_can_ord_btn", use_container_width=True):
                    with db_session() as db:
                        orow = db.query(Order).filter(Order.id == cancel_id).first()
                        if orow:
                            orow.status = "cancelled"
                            if orow.delivery:
                                orow.delivery.status = "cancelled"
                            if orow.payment and orow.payment.status == "paid":
                                orow.payment.status = "refunded"
                            db.commit()
                    st.session_state.confirm_cancel_order_id = None
                    show_toast("Order cancelled")
                    st.rerun()
