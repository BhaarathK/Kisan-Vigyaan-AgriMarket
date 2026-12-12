"""Marketplace & Agri-Input Inventory page (1-to-1 parity with MarketplacePage.jsx + CartDrawer.jsx)."""

import json
import secrets
import streamlit as st
from sqlalchemy import desc

from backend.models import (
    BuyerEnquiry,
    BuyerProfile,
    CollectiveListing,
    CropListing,
    Delivery,
    InventoryProduct,
    Notification,
    Order,
    PaymentStatus,
    User,
)
from backend.main import _serialize_collective, _serialize_listing
from streamlit_ui.state import (
    add_to_cart,
    db_session,
    navigate_to,
    show_toast,
)


def _create_order_in_db(order_type: str, user_id: int, user_name: str, payload: dict) -> str:
    order_num = f"KM-{secrets.randbelow(900000) + 100000}"
    with db_session() as db:
        if order_type == "agri_input":
            items_in = payload["items"]
            items_detail = []
            subtotal = 0.0
            for item_in in items_in:
                prod = db.query(InventoryProduct).filter(InventoryProduct.id == item_in["product_id"]).first()
                if not prod:
                    raise ValueError(f"Product #{item_in['product_id']} not found.")
                if prod.stock_qty < item_in["quantity"]:
                    raise ValueError(f"Insufficient stock for {prod.name}.")
                prod.stock_qty -= item_in["quantity"]
                line_total = round(prod.price * item_in["quantity"], 2)
                subtotal += line_total
                items_detail.append({
                    "product_id": prod.id,
                    "name": prod.name,
                    "quantity": item_in["quantity"],
                    "unit_price": prod.price,
                    "line_total": line_total,
                })
            delivery_fee = 0.0 if subtotal >= 1000 else 80.0
            order = Order(
                order_number=order_num,
                buyer_id=user_id,
                seller_id=None,
                order_type="agri_input",
                title=items_detail[0]["name"] + (f" + {len(items_detail) - 1} more" if len(items_detail) > 1 else ""),
                items_json=json.dumps(items_detail),
                quantity_kg=0.0,
                subtotal=round(subtotal, 2),
                delivery_fee=delivery_fee,
                total_amount=round(subtotal + delivery_fee, 2),
                shipping_address=payload["shipping_address"].strip(),
                notes=payload.get("notes", ""),
                status="confirmed",
            )
            pickup_loc = "Kisan Vigyaan Agri-Input Hub"
        elif order_type == "collective":
            coll = db.query(CollectiveListing).filter(CollectiveListing.id == payload["collective_id"]).first()
            if not coll or coll.status == "sold":
                raise ValueError("Collective lot not available.")
            qty = float(payload.get("quantity_kg") or coll.total_quantity_kg)
            subtotal = round(qty * coll.asking_price_per_kg, 2)
            delivery_fee = 550.0
            coll.status = "sold"
            order = Order(
                order_number=order_num,
                buyer_id=user_id,
                seller_id=coll.created_by_id,
                order_type="collective",
                collective_id=coll.id,
                title=f"{coll.title} ({qty:.0f} kg)",
                items_json=json.dumps([{"name": coll.crop_name, "quantity_kg": qty, "unit_price": coll.asking_price_per_kg}]),
                quantity_kg=qty,
                subtotal=subtotal,
                delivery_fee=delivery_fee,
                total_amount=round(subtotal + delivery_fee, 2),
                shipping_address=payload["shipping_address"].strip(),
                notes=payload.get("notes", ""),
                status="confirmed",
            )
            pickup_loc = coll.location
        else:
            listing = db.query(CropListing).filter(CropListing.id == payload["listing_id"]).first()
            if not listing or listing.status != "active":
                raise ValueError("Active crop listing not found.")
            qty = float(payload.get("quantity_kg") or listing.quantity_kg)
            if qty > listing.quantity_kg:
                raise ValueError(f"Requested quantity exceeds available {listing.quantity_kg} kg.")
            subtotal = round(qty * listing.expected_price_per_kg, 2)
            delivery_fee = 350.0
            listing.quantity_kg = round(listing.quantity_kg - qty, 2)
            if listing.quantity_kg <= 0:
                listing.status = "sold"
            order = Order(
                order_number=order_num,
                buyer_id=user_id,
                seller_id=listing.farmer_id,
                order_type="produce",
                listing_id=listing.id,
                title=f"{listing.crop_name} ({listing.variety}) - {qty:.0f} kg",
                items_json=json.dumps([{"name": listing.crop_name, "quantity_kg": qty, "unit_price": listing.expected_price_per_kg}]),
                quantity_kg=qty,
                subtotal=subtotal,
                delivery_fee=delivery_fee,
                total_amount=round(subtotal + delivery_fee, 2),
                shipping_address=payload["shipping_address"].strip(),
                notes=payload.get("notes", ""),
                status="confirmed",
            )
            pickup_loc = listing.location

        db.add(order)
        db.flush()
        db.add(Delivery(
            order_id=order.id,
            tracking_number=f"TRK-{secrets.randbelow(900000) + 100000}",
            pickup_location=pickup_loc,
            drop_location=payload["shipping_address"].strip(),
            status="confirmed",
        ))
        method = payload.get("payment_method", "upi")
        db.add(PaymentStatus(
            order_id=order.id,
            method=method,
            transaction_ref=f"TXN-{secrets.randbelow(9000000) + 1000000}",
            amount=order.total_amount,
            status="pending" if method == "cod" else "paid",
        ))
        if order.seller_id:
            db.add(Notification(
                user_id=order.seller_id,
                title=f"New Order Confirmed ({order.order_number})",
                message=f"{user_name} placed an order for {order.title}.",
                category="order",
                related_id=order.id,
            ))
        db.commit()
    return order_num


def render_marketplace_page() -> None:
    user = st.session_state.user
    st.subheader("🛒 AgriMarket — Produce, Bulk Lots, Buyers & Input Inventory")
    st.caption("Discover fresh farmer produce, pooled bulk collectives, verified buyers, and subsidized agricultural inputs.")

    # Filter bar
    f1, f2, f3 = st.columns([2, 2, 1])
    with f1:
        crop_filter = st.text_input("Filter by Crop / Product", placeholder="Tomato, Onion, NPK...", key="mkt_crop_f")
    with f2:
        loc_filter = st.text_input("Filter by Location", placeholder="Sangli, Pollachi...", key="mkt_loc_f")
    with f3:
        max_price = st.number_input("Max Price ₹/kg (0 = Any)", min_value=0.0, value=0.0, step=5.0, key="mkt_maxp_f")

    with db_session() as db:
        lq = db.query(CropListing).filter(CropListing.status == "active")
        if crop_filter:
            lq = lq.filter(CropListing.crop_name.ilike(f"%{crop_filter.strip()}%"))
        if loc_filter:
            lq = lq.filter(CropListing.location.ilike(f"%{loc_filter.strip()}%"))
        if max_price > 0:
            lq = lq.filter(CropListing.expected_price_per_kg <= max_price)
        listings = [_serialize_listing(l) for l in lq.order_by(desc(CropListing.created_at)).all()]

        cq = db.query(CollectiveListing)
        if crop_filter:
            cq = cq.filter(CollectiveListing.crop_name.ilike(f"%{crop_filter.strip()}%"))
        collectives = [_serialize_collective(c) for c in cq.order_by(desc(CollectiveListing.created_at)).all()]

        iq = db.query(InventoryProduct)
        if crop_filter:
            like = f"%{crop_filter.strip()}%"
            iq = iq.filter(
                (InventoryProduct.name.ilike(like))
                | (InventoryProduct.crops.ilike(like))
                | (InventoryProduct.description.ilike(like))
            )
        inv_all = [
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category,
                "price": p.price,
                "mrp": p.mrp,
                "unit": p.unit,
                "stock_qty": p.stock_qty,
                "crops": p.crops,
                "description": p.description,
                "badge": p.badge,
                "image_url": p.image_url,
            }
            for p in iq.order_by(InventoryProduct.id.asc()).all()
        ]

        brows = db.query(BuyerProfile, User).join(User, BuyerProfile.user_id == User.id).all()
        buyers = []
        for bp, bu in brows:
            if crop_filter and crop_filter.lower() not in (bp.preferred_crops or "").lower():
                continue
            buyers.append({
                "id": bu.id,
                "name": bu.name,
                "phone": bu.phone,
                "business_name": bp.business_name,
                "business_type": bp.business_type,
                "location": bp.location,
                "preferred_crops": bp.preferred_crops,
                "min_order_kg": bp.min_order_kg,
                "verified": bp.verified,
            })

    tab1, tab2, tab3, tab4 = st.tabs([
        f"🌾 Farmer Produce ({len(listings)})",
        f"👥 Bulk Collective Lots ({len(collectives)})",
        f"🧪 Agri-Input Inventory ({len(inv_all)})",
        f"🏢 Verified Buyers ({len(buyers)})",
    ])

    # 1. Farmer Produce
    with tab1:
        if not listings:
            st.info("No active produce listings match your filters.")
        else:
            cols = st.columns(3)
            for idx, l in enumerate(listings):
                with cols[idx % 3]:
                    with st.container(border=True):
                        if l.get("image_url"):
                            img_path = l["image_url"].lstrip("/") if l["image_url"].startswith("/uploads/") else l["image_url"]
                            try:
                                st.image(img_path, use_container_width=True)
                            except Exception:
                                pass
                        auc_tag = f" • Auction ({l['bid_count']} bids)" if l["is_auction"] else ""
                        st.markdown(f"**{l['crop_name']} — {l['variety']}**")
                        st.caption(f"{l['quality_grade']}{auc_tag}")
                        st.write(l["description"] or "")
                        st.markdown(
                            f"👨‍🌾 **{l['farmer_name']}**  \n"
                            f"📍 {l['location']}  \n"
                            f"📦 **{l['quantity_kg']} kg** • Harvest: {l['harvest_date']}  \n"
                            f"💰 **₹{l['expected_price_per_kg']}/kg** (₹{l['expected_price_per_qtl']}/Qtl)"
                        )
                        if user["role"] == "buyer":
                            with st.expander("💬 Send Enquiry"):
                                with st.form(f"enq_form_{l['id']}"):
                                    off_p = st.number_input("Offer Price (₹/kg)", value=float(l["expected_price_per_kg"]), step=0.5)
                                    req_q = st.number_input("Quantity (kg)", value=float(l["quantity_kg"]), min_value=1.0)
                                    msg = st.text_area("Message *", value=f"Interested in purchasing {l['crop_name']} ({l['variety']}).")
                                    if st.form_submit_button("Send Enquiry", use_container_width=True):
                                        with db_session() as db:
                                            db.add(BuyerEnquiry(
                                                listing_id=l["id"],
                                                buyer_id=user["id"],
                                                farmer_id=l["farmer_id"],
                                                offered_price_per_kg=off_p,
                                                requested_qty_kg=req_q,
                                                message=msg.strip(),
                                                status="open",
                                            ))
                                            db.add(Notification(
                                                user_id=l["farmer_id"],
                                                title=f"New Buyer Enquiry on {l['crop_name']}",
                                                message=f"{user['name']} enquired about {l['crop_name']}: {msg[:100]}",
                                                category="enquiry",
                                                related_id=l["id"],
                                            ))
                                            db.commit()
                                        show_toast("Enquiry sent to farmer and persisted!")
                                        st.rerun()

                            with st.expander("🛍️ Buy Now"):
                                with st.form(f"buy_prod_{l['id']}"):
                                    b_qty = st.number_input("Quantity (kg)", min_value=1.0, max_value=float(l["quantity_kg"]), value=float(l["quantity_kg"]))
                                    default_loc = (user.get("buyer_profile") or {}).get("location") or "Pune APMC"
                                    b_addr = st.text_input("Delivery / Pickup Destination *", value=default_loc)
                                    b_pay = st.selectbox("Payment Method", ["upi", "bank_transfer", "cod"], format_func=lambda m: m.upper())
                                    if st.form_submit_button("Confirm & Place Order", type="primary", use_container_width=True):
                                        try:
                                            onum = _create_order_in_db("produce", user["id"], user["name"], {
                                                "listing_id": l["id"],
                                                "quantity_kg": b_qty,
                                                "shipping_address": b_addr,
                                                "payment_method": b_pay,
                                            })
                                            show_toast(f"Order {onum} confirmed!")
                                            navigate_to("orders")
                                            st.rerun()
                                        except Exception as exc:
                                            st.error(str(exc))
                        else:
                            target = "auctions" if l["is_auction"] else "sell"
                            btn_lbl = "View Auction" if l["is_auction"] else "Manage Lots"
                            if st.button(btn_lbl, key=f"mkt_goto_{l['id']}", use_container_width=True):
                                navigate_to(target)
                                st.rerun()

    # 2. Collective Bulk Lots
    with tab2:
        if not collectives:
            st.info("No collective bulk lots available.")
        else:
            for c in collectives:
                with st.container(border=True):
                    top_c1, top_c2 = st.columns([4, 1])
                    with top_c1:
                        st.markdown(f"**{c['title']}**  \n`{c['crop_name']} • {c['quality_grade']}` • 📍 {c['location']}")
                    with top_c2:
                        st.markdown(f"**Status:** `{c['status'].upper()}`")
                    st.progress(min(100, int(c["progress_pct"])) / 100.0, text=f"Pooled: {c['total_quantity_kg']} / {c['target_quantity_kg']} kg ({c['contributor_count']} farmers)")
                    for ct in c["contributions"]:
                        st.caption(f"• {ct['farmer_name']}: **{ct['quantity_kg']} kg** ({ct['quality_grade']})")
                    st.markdown(f"**Asking ₹{c['asking_price_per_kg']}/kg** (₹{c['asking_price_per_qtl']}/Qtl)")

                    if user["role"] == "buyer" and c["status"] != "sold":
                        with st.expander("🛒 Buy Bulk Lot"):
                            with st.form(f"buy_coll_{c['id']}"):
                                c_addr = st.text_input("Delivery Destination *", value=(user.get("buyer_profile") or {}).get("location") or "Coimbatore Hub")
                                c_pay = st.selectbox("Payment Method", ["bank_transfer", "upi", "cod"])
                                if st.form_submit_button("Confirm Bulk Purchase", type="primary"):
                                    try:
                                        onum = _create_order_in_db("collective", user["id"], user["name"], {
                                            "collective_id": c["id"],
                                            "quantity_kg": c["total_quantity_kg"],
                                            "shipping_address": c_addr,
                                            "payment_method": c_pay,
                                        })
                                        show_toast(f"Order {onum} confirmed!")
                                        navigate_to("orders")
                                        st.rerun()
                                    except Exception as exc:
                                        st.error(str(exc))

    # 3. Agri-Input Inventory & Cart Checkout
    with tab3:
        inv_cat = st.radio(
            "Category",
            ["all", "seeds", "fertilizers", "crop_protection", "equipment"],
            horizontal=True,
            format_func=lambda x: {
                "all": "All Inputs",
                "seeds": "Seeds",
                "fertilizers": "Fertilizers",
                "crop_protection": "Crop Protection",
                "equipment": "Harvest Crates & Gear",
            }[x],
        )
        filtered_inv = [p for p in inv_all if inv_cat == "all" or p["category"] == inv_cat]

        inv_col, cart_col = st.columns([7, 3], gap="large")
        with inv_col:
            gcols = st.columns(2)
            for idx, item in enumerate(filtered_inv):
                with gcols[idx % 2]:
                    with st.container(border=True):
                        if item.get("image_url"):
                            try:
                                st.image(item["image_url"], use_container_width=True)
                            except Exception:
                                pass
                        st.caption(f"{item.get('badge') or item['category']} • Stock: {item['stock_qty']}")
                        st.markdown(f"**{item['name']}**")
                        st.write(item["description"])
                        st.caption(f"Unit: {item['unit']} • Crops: {item['crops']}")
                        st.markdown(f"**₹{item['price']}** ~~₹{item['mrp']}~~")
                        if st.button("➕ Add to Cart", key=f"add_cart_{item['id']}", use_container_width=True):
                            add_to_cart(item, 1)
                            st.rerun()

        with cart_col:
            with st.container(border=True):
                cart = st.session_state.get("cart", [])
                st.markdown(f"### 🛍️ Agri-Input Cart ({sum(i['quantity'] for i in cart)})")
                if not cart:
                    st.caption("Your cart is empty. Add seeds, fertilizers, or harvest crates.")
                else:
                    subtotal = 0.0
                    for idx, ci in enumerate(list(cart)):
                        line = ci["price"] * ci["quantity"]
                        subtotal += line
                        c_name, c_minus, c_plus = st.columns([4, 1, 1])
                        with c_name:
                            st.markdown(f"**{ci['name']}**  \n₹{ci['price']} × {ci['quantity']} = ₹{line}")
                        with c_minus:
                            if st.button("−", key=f"cart_dec_{ci['id']}"):
                                ci["quantity"] -= 1
                                st.session_state.cart = [x for x in cart if x["quantity"] > 0]
                                st.rerun()
                        with c_plus:
                            if st.button("+", key=f"cart_inc_{ci['id']}"):
                                ci["quantity"] += 1
                                st.session_state.cart = cart
                                st.rerun()

                    delivery_fee = 0.0 if subtotal >= 1000 else 80.0
                    total = subtotal + delivery_fee
                    st.divider()
                    st.write(f"Subtotal: **₹{subtotal:.2f}**")
                    st.write(f"Delivery (Free ≥ ₹1000): **₹{delivery_fee:.2f}**")
                    st.markdown(f"**Total: ₹{total:.2f}**")

                    fp = user.get("farmer_profile") or {}
                    default_addr = f"{fp.get('village', 'Kupwad')}, {fp.get('district', 'Sangli')}, {fp.get('state', 'Maharashtra')}"
                    with st.form("cart_checkout_form"):
                        ship_addr = st.text_input("Delivery Address *", value=default_addr)
                        pay_method = st.selectbox("Payment Method", ["upi", "cod", "card"], format_func=lambda x: {"upi": "UPI Instant Pay", "cod": "Cash on Delivery", "card": "Kisan Credit / Debit Card"}[x])
                        if st.form_submit_button(f"✅ Confirm & Pay ₹{total:.0f}", type="primary", use_container_width=True):
                            try:
                                onum = _create_order_in_db("agri_input", user["id"], user["name"], {
                                    "items": [{"product_id": i["id"], "quantity": i["quantity"]} for i in cart],
                                    "shipping_address": ship_addr,
                                    "payment_method": pay_method,
                                })
                                st.session_state.cart = []
                                show_toast(f"Order {onum} confirmed!")
                                navigate_to("orders")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc))

    # 4. Verified Buyers Directory
    with tab4:
        bcols = st.columns(2)
        for idx, b in enumerate(buyers):
            with bcols[idx % 2]:
                with st.container(border=True):
                    badge = " ✅ Verified" if b["verified"] else ""
                    st.markdown(f"**🏢 {b['business_name']}**{badge}")
                    st.caption(f"{b['name']} • {b['business_type']}")
                    st.markdown(
                        f"📍 **Location:** {b['location']}  \n"
                        f"🌾 **Buying Crops:** {b['preferred_crops']}  \n"
                        f"📦 **Min Order:** {b['min_order_kg']} kg • 📞 {b['phone']}"
                    )
