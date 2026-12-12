"""Initial demo seed data for Kisan Vigyaan + AgriMarket.

All seeded market prices are explicitly tagged is_demo=True and labelled as DEMO DATA.
"""

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from backend.auth import hash_password
from backend.models import (
    Bid,
    BuyerProfile,
    CollectiveContribution,
    CollectiveListing,
    CropListing,
    Delivery,
    FarmerPreferences,
    FarmerProfile,
    InventoryProduct,
    Market,
    MarketPrice,
    Notification,
    Order,
    PaymentStatus,
    User,
)


def seed_database(db: Session) -> None:
    """Populate realistic starter data once if database is empty."""
    if db.query(User).count() > 0:
        return

    # 1. Users (Farmers + Buyers)
    farmer1 = User(
        role="farmer",
        name="Ramesh Patil",
        username="ramesh_patil",
        phone="9822455120",
        email="ramesh.patil@kisan.in",
        password_hash=hash_password("kisan123"),
        avatar="👨‍🌾",
    )
    farmer2 = User(
        role="farmer",
        name="Murugan Selvam",
        username="murugan_tn",
        phone="9840122334",
        email="murugan@kisan.in",
        password_hash=hash_password("kisan123"),
        avatar="🌾",
    )
    farmer3 = User(
        role="farmer",
        name="Lakshmi Narayanan",
        username="lakshmi_n",
        phone="9443211223",
        email="lakshmi@kisan.in",
        password_hash=hash_password("kisan123"),
        avatar="👩‍🌾",
    )
    buyer1 = User(
        role="buyer",
        name="Suresh Agro Traders",
        username="suresh_buyer",
        phone="9820011223",
        email="procurement@sureshagro.in",
        password_hash=hash_password("buyer123"),
        avatar="🏢",
    )
    buyer2 = User(
        role="buyer",
        name="Kaveri Fresh Exports",
        username="kaveri_exports",
        phone="9840556677",
        email="buying@kaverifresh.in",
        password_hash=hash_password("buyer123"),
        avatar="🚛",
    )
    db.add_all([farmer1, farmer2, farmer3, buyer1, buyer2])
    db.flush()

    # 2. Profiles & Preferences
    db.add_all([
        FarmerProfile(
            user_id=farmer1.id,
            state="Maharashtra",
            district="Sangli",
            tehsil="Miraj",
            village="Kupwad Shivar",
            pincode="416416",
            latitude=16.8524,
            longitude=74.5815,
            primary_crops="Tomato, Onion, Cotton, Soybean",
            acreage="8.5 Acres",
            kisan_card_number="MH-PMK-2026-88421",
        ),
        FarmerProfile(
            user_id=farmer2.id,
            state="Tamil Nadu",
            district="Coimbatore",
            tehsil="Pollachi",
            village="Kinathukadavu",
            pincode="642109",
            latitude=10.8160,
            longitude=77.0190,
            primary_crops="Tomato, Coconut, Rice, Onion",
            acreage="4.5 Acres",
            kisan_card_number="TN-PMK-2026-44109",
        ),
        FarmerProfile(
            user_id=farmer3.id,
            state="Tamil Nadu",
            district="Erode",
            tehsil="Gobichettipalayam",
            village="Modachur",
            pincode="638476",
            latitude=11.4549,
            longitude=77.4422,
            primary_crops="Tomato, Groundnut, Rice",
            acreage="3.0 Acres",
            kisan_card_number="TN-PMK-2026-55920",
        ),
        BuyerProfile(
            user_id=buyer1.id,
            business_name="Suresh Agro Wholesale & Commission Agency",
            business_type="APMC Wholesale Trader",
            gst_license="27AABCS1429B1Z5",
            state="Maharashtra",
            district="Pune",
            location="Pune Gultekdi APMC Market Yard",
            preferred_crops="Tomato, Onion, Soybean, Cotton",
            min_order_kg=200.0,
            verified=True,
        ),
        BuyerProfile(
            user_id=buyer2.id,
            business_name="Kaveri Fresh Agro Exports Pvt Ltd",
            business_type="FPO & Retail Procurement Partner",
            gst_license="33AAACK8812N1Z2",
            state="Tamil Nadu",
            district="Coimbatore",
            location="Mettupalayam Agro Logistics Hub, Coimbatore",
            preferred_crops="Tomato, Onion, Coconut, Rice, Groundnut",
            min_order_kg=150.0,
            verified=True,
        ),
        FarmerPreferences(user_id=farmer1.id, preferred_language="en", default_location="Sangli, Maharashtra", default_state="Maharashtra", default_district="Sangli"),
        FarmerPreferences(user_id=farmer2.id, preferred_language="ta", default_location="Coimbatore, Tamil Nadu", default_state="Tamil Nadu", default_district="Coimbatore"),
        FarmerPreferences(user_id=farmer3.id, preferred_language="ta", default_location="Erode, Tamil Nadu", default_state="Tamil Nadu", default_district="Erode"),
        FarmerPreferences(user_id=buyer1.id, preferred_language="en", default_location="Pune, Maharashtra", default_state="Maharashtra", default_district="Pune"),
        FarmerPreferences(user_id=buyer2.id, preferred_language="ta", default_location="Coimbatore, Tamil Nadu", default_state="Tamil Nadu", default_district="Coimbatore"),
    ])

    # 3. Markets (Mandis)
    markets = [
        Market(name="Sangli APMC Market Yard", state="Maharashtra", district="Sangli", location_label="Sangli, Maharashtra", latitude=16.8544, longitude=74.5642, commission_percent=2.0, unloading_fee_per_qtl=25.0, packaging_fee_per_qtl=40.0),
        Market(name="Kolhapur Laxmipuri Mandi", state="Maharashtra", district="Kolhapur", location_label="Kolhapur, Maharashtra", latitude=16.7050, longitude=74.2433, commission_percent=2.2, unloading_fee_per_qtl=30.0, packaging_fee_per_qtl=45.0),
        Market(name="Pune Gultekdi APMC", state="Maharashtra", district="Pune", location_label="Pune, Maharashtra", latitude=18.4900, longitude=73.8710, commission_percent=3.0, unloading_fee_per_qtl=45.0, packaging_fee_per_qtl=55.0),
        Market(name="Lasalgaon Onion & Veg Mandi", state="Maharashtra", district="Nashik", location_label="Nashik, Maharashtra", latitude=20.1459, longitude=74.2367, commission_percent=2.0, unloading_fee_per_qtl=28.0, packaging_fee_per_qtl=42.0),
        Market(name="Koyambedu Wholesale Market", state="Tamil Nadu", district="Chennai", location_label="Chennai, Tamil Nadu", latitude=13.0694, longitude=80.1948, commission_percent=3.5, unloading_fee_per_qtl=50.0, packaging_fee_per_qtl=60.0),
        Market(name="MGR Wholesale Market, Coimbatore", state="Tamil Nadu", district="Coimbatore", location_label="Coimbatore, Tamil Nadu", latitude=11.0168, longitude=76.9558, commission_percent=2.0, unloading_fee_per_qtl=25.0, packaging_fee_per_qtl=35.0),
        Market(name="Oddanchatram Vegetable Mandi", state="Tamil Nadu", district="Dindigul", location_label="Dindigul, Tamil Nadu", latitude=10.4833, longitude=77.7500, commission_percent=1.8, unloading_fee_per_qtl=20.0, packaging_fee_per_qtl=35.0),
        Market(name="Erode Turmeric & Grain Yard", state="Tamil Nadu", district="Erode", location_label="Erode, Tamil Nadu", latitude=11.3410, longitude=77.7172, commission_percent=2.0, unloading_fee_per_qtl=25.0, packaging_fee_per_qtl=40.0),
    ]
    db.add_all(markets)
    db.flush()

    # 4. Market Prices (14-day history per crop & market for genuine trend charts)
    base_crops = [
        ("Tomato", "thakkali, தக்காளி, टमाटर, टोमॅटो, టమోటా, ಟೊಮೆಟೊ, തക്കാളി", "Abhinav Hybrid", 2200, 2900, 2600, 420),
        ("Onion", "vengayam, வெங்காயம், प्याज, कांदा, ఉల్లిపాయ, ಈರುಳ್ಳಿ, ഉള്ളി", "Red Nasik", 2100, 2750, 2450, 850),
        ("Rice", "paddy, arisi, nellu, அரிசி, நெல், चावल, धान, तांदूळ, వరి, ಅಕ್ಕಿ, അരി", "Sona Masoori / Basmati", 3100, 3850, 3450, 1200),
        ("Wheat", "godhumai, கோதுமை, गेहूं, गहू, గోధుమ, ಗೋಧಿ, ഗോതമ്പ്", "Sharbati HD-3086", 2450, 2850, 2650, 960),
        ("Maize", "makka cholam, மக்காச்சோளம், मक्का, मका, మొక్కజొన్న, ಮೆಕ್ಕೆಜೋಳ", "Yellow Hybrid", 2050, 2400, 2240, 740),
        ("Cotton", "paruthi, பருத்தி, कपास, कापूस, పత్తి, ಹತ್ತಿ", "Medium Staple Bt", 7100, 7850, 7520, 510),
        ("Groundnut", "verkadalai, நிலக்கடலை, मूंगफली, भुईमूग, వేరుశనగ, ಕಡಲೆಕಾಯಿ", "Bold Pod K6", 6200, 6950, 6600, 390),
        ("Coconut", "thengai, தேங்காய், नारियल, खोबरे, కొబ్బరి, ತೆಂಗಿನಕಾಯಿ, തേങ്ങ", "Pollachi Tall (Grade A)", 3200, 3950, 3600, 680),
        ("Potato", "urulaikizhangu, உருளைக்கிழங்கு, आलू, बटाटा, బంగాళాదుంప, ಆಲೂಗಡ್ಡೆ", "Jyoti Table Grade", 1800, 2350, 2080, 610),
        ("Brinjal", "kathirikai, கத்திரிக்காய், बैंगन, वांगी, వంకాయ, ಬದನೆಕಾಯಿ", "Green Cluster", 2300, 3000, 2650, 280),
        ("Chilli", "milagai, மிளகாய், मिर्च, मिरची, మిరపకాయ, ಮೆಣಸಿನಕಾಯಿ", "Guntur Sannam / Teja", 11800, 14500, 13200, 210),
    ]

    today = datetime.now(timezone.utc).date()
    price_rows = []
    # Deterministic market & day variations so charts and comparisons are consistent and realistic
    for m_idx, mkt in enumerate(markets):
        mkt_factor = 1.0 + ((m_idx % 4) - 1) * 0.045  # slight mandi price spread (-4.5% to +9%)
        for c_idx, (crop_name, reg_names, variety, min_b, max_b, mod_b, arr_b) in enumerate(base_crops):
            for day_offset in range(13, -1, -1):
                d = (today - timedelta(days=day_offset)).isoformat()
                wave = (((14 - day_offset) * (c_idx + 2) + m_idx * 3) % 7 - 3) * 0.015
                trend_drift = (13 - day_offset) * (0.004 if c_idx % 2 == 0 else -0.002)
                factor = mkt_factor + wave + trend_drift
                min_p = round(min_b * factor, 2)
                max_p = round(max_b * factor, 2)
                mod_p = round(mod_b * factor, 2)
                arrivals = round(arr_b * (0.8 + ((m_idx + day_offset) % 5) * 0.1), 1)
                price_rows.append(
                    MarketPrice(
                        market_id=mkt.id,
                        crop_name=crop_name,
                        regional_names=reg_names,
                        variety=variety,
                        min_price_qtl=min_p,
                        max_price_qtl=max_p,
                        modal_price_qtl=mod_p,
                        arrivals_qtl=arrivals,
                        price_date=d,
                        source="DEMO DATA (AGMARKNET / e-NAM Sample Schema)",
                        is_demo=True,
                    )
                )
    db.add_all(price_rows)

    # 5. Farmer Crop Listings (Direct Sell + Reverse Auction)
    listing1 = CropListing(
        farmer_id=farmer1.id,
        crop_name="Tomato",
        variety="Abhinav Hybrid",
        quantity_kg=800.0,
        expected_price_per_kg=27.0,
        expected_price_per_qtl=2700.0,
        harvest_date=(today - timedelta(days=1)).isoformat(),
        location="Kupwad, Sangli, Maharashtra",
        district="Sangli",
        state="Maharashtra",
        quality_grade="Grade A Export",
        description="Freshly picked bright red tomatoes, sorted into 25kg crates. Farm gate loading ready.",
        image_url="https://images.unsplash.com/photo-1592924357228-91a4daadcfea?w=600&auto=format&fit=crop&q=70",
        is_auction=True,
        auction_end_date=(today + timedelta(days=2)).isoformat(),
        status="active",
    )
    listing2 = CropListing(
        farmer_id=farmer1.id,
        crop_name="Onion",
        variety="Nashik Red Garwa",
        quantity_kg=1500.0,
        expected_price_per_kg=25.0,
        expected_price_per_qtl=2500.0,
        harvest_date=(today - timedelta(days=4)).isoformat(),
        location="Miraj, Sangli, Maharashtra",
        district="Sangli",
        state="Maharashtra",
        quality_grade="Grade A Cured",
        description="Well-cured dry red onions, 50kg mesh bags, zero moisture damage.",
        image_url="https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?w=600&auto=format&fit=crop&q=70",
        is_auction=False,
        status="active",
    )
    listing3 = CropListing(
        farmer_id=farmer2.id,
        crop_name="Rice",
        variety="Ponni Boiled Paddy",
        quantity_kg=2200.0,
        expected_price_per_kg=35.0,
        expected_price_per_qtl=3500.0,
        harvest_date=(today - timedelta(days=3)).isoformat(),
        location="Pollachi, Coimbatore, Tamil Nadu",
        district="Coimbatore",
        state="Tamil Nadu",
        quality_grade="Grade A (<12% moisture)",
        description="Sun-dried high-yield Ponni paddy ready for rice mills.",
        image_url="https://images.unsplash.com/photo-1586201375761-83865001e31c?w=600&auto=format&fit=crop&q=70",
        is_auction=True,
        auction_end_date=(today + timedelta(days=3)).isoformat(),
        status="active",
    )
    listing4 = CropListing(
        farmer_id=farmer3.id,
        crop_name="Groundnut",
        variety="TMV-7 Bold Pod",
        quantity_kg=600.0,
        expected_price_per_kg=66.0,
        expected_price_per_qtl=6600.0,
        harvest_date=(today - timedelta(days=5)).isoformat(),
        location="Gobichettipalayam, Erode, Tamil Nadu",
        district="Erode",
        state="Tamil Nadu",
        quality_grade="Grade A Oilseed",
        description="Clean dry groundnut pods suitable for cold-press oil extraction.",
        image_url="https://images.unsplash.com/photo-1567892320421-1c657571ea4a?w=600&auto=format&fit=crop&q=70",
        is_auction=False,
        status="active",
    )
    db.add_all([listing1, listing2, listing3, listing4])
    db.flush()

    # 6. Reverse Auction Bids
    db.add_all([
        Bid(
            listing_id=listing1.id,
            buyer_id=buyer1.id,
            offer_price_per_kg=26.5,
            offer_price_per_qtl=2650.0,
            quantity_kg=800.0,
            message="Can pick up tomorrow 7 AM from Kupwad with own crate transport.",
            status="pending",
        ),
        Bid(
            listing_id=listing1.id,
            buyer_id=buyer2.id,
            offer_price_per_kg=28.0,
            offer_price_per_qtl=2800.0,
            quantity_kg=800.0,
            message="Export grade offer at Rs 28/kg, immediate UPI settlement on weighbridge.",
            status="pending",
        ),
        Bid(
            listing_id=listing3.id,
            buyer_id=buyer2.id,
            offer_price_per_kg=35.5,
            offer_price_per_qtl=3550.0,
            quantity_kg=2200.0,
            message="Full 2.2 Ton lot pickup from Pollachi.",
            status="pending",
        ),
    ])

    # 7. Collective Selling Pool
    coll = CollectiveListing(
        title="Coimbatore-Erode Small Farmers Tomato Collective Lot",
        crop_name="Tomato",
        variety="Nadu & Abhinav Hybrid",
        target_quantity_kg=1000.0,
        total_quantity_kg=500.0,
        asking_price_per_kg=27.5,
        location="Pollachi - Erode Cluster, Tamil Nadu",
        quality_grade="Grade A Pooled",
        status="open",
        created_by_id=farmer2.id,
    )
    db.add(coll)
    db.flush()
    db.add_all([
        CollectiveContribution(collective_id=coll.id, farmer_id=farmer2.id, quantity_kg=200.0, quality_grade="Grade A", notes="Crate packed"),
        CollectiveContribution(collective_id=coll.id, farmer_id=farmer3.id, quantity_kg=300.0, quality_grade="Grade A", notes="Morning harvest"),
    ])

    # 8. Agri-Input Marketplace Inventory (preserving cropshield-ai inventory catalog)
    inventory = [
        InventoryProduct(
            sku="SEED-TOM-01",
            name="Hybrid Tomato Seeds (Abhinav F1)",
            category="seeds",
            price=480.0,
            mrp=620.0,
            subsidy_discount=140.0,
            unit="10g Pack (3000 seeds)",
            stock_qty=120,
            crops="Tomato",
            description="High-yielding determinate hybrid with strong shelf life for long-distance transport.",
            dosage="60g per acre nursery",
            badge="High Market Demand",
            image_url="https://images.unsplash.com/photo-1592841200221-a6898f307baa?w=500&auto=format&fit=crop&q=60",
        ),
        InventoryProduct(
            sku="SEED-ONN-02",
            name="N-53 Red Onion Certified Seed",
            category="seeds",
            price=950.0,
            mrp=1250.0,
            subsidy_discount=300.0,
            unit="500g Tin",
            stock_qty=85,
            crops="Onion",
            description="Uniform bulb size, deep red skin, 92% germination tested.",
            dosage="3 kg per acre",
            badge="Govt Subsidy Eligible",
            image_url="https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?w=500&auto=format&fit=crop&q=60",
        ),
        InventoryProduct(
            sku="FERT-NPK-03",
            name="Water-Soluble NPK 19:19:19 + Micronutrients",
            category="fertilizers",
            price=185.0,
            mrp=240.0,
            subsidy_discount=55.0,
            unit="1 kg Pouch",
            stock_qty=240,
            crops="Tomato, Onion, Cotton, Rice",
            description="Balanced vegetative & fruiting booster for drip fertigation or foliar spray.",
            dosage="5g per Litre water",
            badge="Drip Compatible",
            image_url="https://images.unsplash.com/photo-1530836369250-ef72a3f5cda8?w=500&auto=format&fit=crop&q=60",
        ),
        InventoryProduct(
            sku="PROT-NEEM-04",
            name="Cold-Pressed Bio-Neem Oil 10,000 PPM",
            category="crop_protection",
            price=450.0,
            mrp=600.0,
            subsidy_discount=150.0,
            unit="1 Litre Bottle",
            stock_qty=95,
            crops="All Vegetables & Cereals",
            description="Organic anti-feedant pest shield with zero chemical residue for export grade produce.",
            dosage="3 ml per Litre water",
            badge="100% Organic",
            image_url="https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?w=500&auto=format&fit=crop&q=60",
        ),
        InventoryProduct(
            sku="EQUIP-CRATE-05",
            name="Ventilated HDPE Harvest Crates (25 kg)",
            category="equipment",
            price=320.0,
            mrp=410.0,
            subsidy_discount=90.0,
            unit="Per Heavy Crate",
            stock_qty=300,
            crops="Tomato, Onion, Fruits",
            description="Reduces post-harvest transit bruising & spoilage by up to 60%.",
            dosage="Reusable 5+ years",
            badge="Spoilage Reducer",
            image_url="https://images.unsplash.com/photo-1589923188900-85dae523342b?w=500&auto=format&fit=crop&q=60",
        ),
    ]
    db.add_all(inventory)
    db.flush()

    # 9. Sample Order, Delivery & Payment Status for Tracking Demo
    sample_order = Order(
        order_number="KM-2026-1001",
        buyer_id=buyer1.id,
        seller_id=farmer1.id,
        order_type="produce",
        listing_id=listing2.id,
        title="Onion (Nashik Red Garwa) - 400 kg",
        items_json='[{"name": "Onion (Nashik Red Garwa)", "quantity_kg": 400, "unit_price": 25.0}]',
        quantity_kg=400.0,
        subtotal=10000.0,
        delivery_fee=650.0,
        total_amount=10650.0,
        shipping_address="Gultekdi APMC Yard, Gate 4, Pune",
        notes="Sample seeded order (DEMO)",
        status="in_transit",
    )
    db.add(sample_order)
    db.flush()
    db.add_all([
        Delivery(
            order_id=sample_order.id,
            tracking_number="TRK-KM-884210",
            pickup_location="Miraj, Sangli, Maharashtra",
            drop_location="Pune Gultekdi APMC",
            carrier_name="Sahyadri Farm Logistics",
            distance_km=230.0,
            status="in_transit",
            estimated_delivery="Expected within 18 hours",
        ),
        PaymentStatus(
            order_id=sample_order.id,
            method="upi",
            transaction_ref="UPI-DEMO-993012",
            amount=10650.0,
            status="paid",
        ),
        Notification(
            user_id=farmer1.id,
            title="New Reverse Auction Bid on Tomato",
            message="Kaveri Fresh Agro Exports bid ₹28.0/kg (₹2,800/Qtl) for your 800 kg Tomato lot.",
            category="bid",
            related_id=listing1.id,
        ),
    ])

    db.commit()
