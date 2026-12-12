"""FastAPI Backend Server for Kisan Vigyaan + AgriMarket Platform."""

import json
import logging
import secrets
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import desc
from sqlalchemy.orm import Session
import uvicorn

from backend.auth import (
    create_access_token,
    get_current_user,
    get_current_user_optional,
    hash_password,
    require_role,
    verify_password,
)
from backend.config import HOST, MAX_UPLOAD_SIZE_BYTES, PORT, PROJECT_ROOT, UPLOAD_DIR
from backend.database import SessionLocal, get_db, init_db
from backend.models import (
    Bid,
    BuyerEnquiry,
    BuyerProfile,
    CollectiveContribution,
    CollectiveListing,
    CropListing,
    Delivery,
    FarmerPreferences,
    FarmerProfile,
    InventoryProduct,
    Market,
    Notification,
    Order,
    PaymentStatus,
    User,
    VoiceCommandHistory,
)
from backend.schemas import (
    BidCreate,
    BidDecision,
    CollectiveCreate,
    CollectiveJoin,
    CropListingCreate,
    CropListingUpdate,
    EnquiryCreate,
    EnquiryReply,
    LoginRequest,
    OrderCreate,
    OrderStatusUpdate,
    PreferencesUpdateRequest,
    ProfileUpdateRequest,
    ProfitComparisonRequest,
    SignupRequest,
    VoiceCommandRequest,
)
from backend.seed import seed_database
from backend.services.market_price_service import get_market_prices, get_price_trends
from backend.services.profit_service import compare_market_net_profit
from backend.services.voice_service import (
    SUPPORTED_VOICE_LANGUAGES,
    execute_voice_command,
    transcribe_audio_with_groq,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("kisan-agrimarket")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Kisan Vigyaan + AgriMarket API",
    description="Agricultural Price Discovery, Farmer-Buyer Marketplace, Reverse Auctions, Collective Selling, Inventory, Profit Advisor & Kisan Voice Controller.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


# ---------------------------------------------------------------------------
# Serialization Helpers
# ---------------------------------------------------------------------------

def _serialize_user(user: User) -> Dict[str, Any]:
    fp = user.farmer_profile
    bp = user.buyer_profile
    prefs = user.preferences
    return {
        "id": user.id,
        "role": user.role,
        "name": user.name,
        "username": user.username,
        "phone": user.phone,
        "email": user.email,
        "avatar": user.avatar,
        "farmer_profile": {
            "state": fp.state,
            "district": fp.district,
            "tehsil": fp.tehsil,
            "village": fp.village,
            "pincode": fp.pincode,
            "latitude": fp.latitude,
            "longitude": fp.longitude,
            "primary_crops": fp.primary_crops,
            "acreage": fp.acreage,
            "kisan_card_number": fp.kisan_card_number,
        } if fp else None,
        "buyer_profile": {
            "business_name": bp.business_name,
            "business_type": bp.business_type,
            "gst_license": bp.gst_license,
            "state": bp.state,
            "district": bp.district,
            "location": bp.location,
            "preferred_crops": bp.preferred_crops,
            "min_order_kg": bp.min_order_kg,
            "verified": bp.verified,
        } if bp else None,
        "preferences": {
            "preferred_language": prefs.preferred_language,
            "default_location": prefs.default_location,
            "default_state": prefs.default_state,
            "default_district": prefs.default_district,
            "transport_rate_per_km": prefs.transport_rate_per_km,
            "theme": prefs.theme,
            "voice_auto_speak": prefs.voice_auto_speak,
            "speech_rate": prefs.speech_rate,
        } if prefs else None,
    }


def _serialize_listing(listing: CropListing) -> Dict[str, Any]:
    bids_sorted = sorted(listing.bids, key=lambda b: b.offer_price_per_kg, reverse=True)
    return {
        "id": listing.id,
        "farmer_id": listing.farmer_id,
        "farmer_name": listing.farmer.name if listing.farmer else "Farmer",
        "farmer_phone": listing.farmer.phone if listing.farmer else "",
        "crop_name": listing.crop_name,
        "variety": listing.variety,
        "quantity_kg": listing.quantity_kg,
        "expected_price_per_kg": listing.expected_price_per_kg,
        "expected_price_per_qtl": listing.expected_price_per_qtl,
        "harvest_date": listing.harvest_date,
        "location": listing.location,
        "district": listing.district,
        "state": listing.state,
        "quality_grade": listing.quality_grade,
        "description": listing.description,
        "image_url": listing.image_url,
        "is_auction": listing.is_auction,
        "auction_end_date": listing.auction_end_date,
        "status": listing.status,
        "bid_count": len(bids_sorted),
        "highest_bid_per_kg": bids_sorted[0].offer_price_per_kg if bids_sorted else None,
        "enquiry_count": len(listing.enquiries),
        "created_at": listing.created_at.isoformat() if listing.created_at else None,
    }


def _serialize_order(order: Order) -> Dict[str, Any]:
    try:
        items = json.loads(order.items_json or "[]")
    except Exception:
        items = []
    return {
        "id": order.id,
        "order_number": order.order_number,
        "buyer_id": order.buyer_id,
        "buyer_name": order.buyer.name if order.buyer else "Buyer",
        "seller_id": order.seller_id,
        "seller_name": order.seller.name if order.seller else "Kisan AgriMarket",
        "order_type": order.order_type,
        "listing_id": order.listing_id,
        "collective_id": order.collective_id,
        "title": order.title,
        "items": items,
        "quantity_kg": order.quantity_kg,
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "total_amount": order.total_amount,
        "shipping_address": order.shipping_address,
        "notes": order.notes,
        "status": order.status,
        "delivery": {
            "tracking_number": order.delivery.tracking_number,
            "pickup_location": order.delivery.pickup_location,
            "drop_location": order.delivery.drop_location,
            "carrier_name": order.delivery.carrier_name,
            "distance_km": order.delivery.distance_km,
            "status": order.delivery.status,
            "estimated_delivery": order.delivery.estimated_delivery,
            "updated_at": order.delivery.updated_at.isoformat() if order.delivery.updated_at else None,
        } if order.delivery else None,
        "payment": {
            "method": order.payment.method,
            "transaction_ref": order.payment.transaction_ref,
            "amount": order.payment.amount,
            "status": order.payment.status,
            "updated_at": order.payment.updated_at.isoformat() if order.payment.updated_at else None,
        } if order.payment else None,
        "created_at": order.created_at.isoformat() if order.created_at else None,
    }


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/api/health")
@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "Kisan Vigyaan + AgriMarket Backend",
        "database": "sqlite",
    }


# ---------------------------------------------------------------------------
# Authentication & User Accounts
# ---------------------------------------------------------------------------

@app.post("/api/auth/signup", status_code=status.HTTP_201_CREATED)
def signup(req: SignupRequest, db: Session = Depends(get_db)):
    clean_phone = "".join(ch for ch in req.phone if ch.isdigit())[-10:]
    if len(clean_phone) < 10:
        raise HTTPException(status_code=400, detail="Enter a valid 10-digit mobile number.")

    username = (req.username or f"{req.role}_{clean_phone[-4:]}_{secrets.token_hex(2)}").strip().lower()
    existing = db.query(User).filter((User.username == username) | (User.phone == clean_phone)).first()
    if existing:
        raise HTTPException(status_code=409, detail="Username or mobile number is already registered.")

    user = User(
        role=req.role,
        name=req.name.strip(),
        username=username,
        phone=clean_phone,
        email=req.email or f"{username}@kisanmarket.in",
        password_hash=hash_password(req.password),
        avatar="🏢" if req.role == "buyer" else "👨‍🌾",
    )
    db.add(user)
    db.flush()

    if req.role == "farmer":
        db.add(FarmerProfile(
            user_id=user.id,
            state=req.state,
            district=req.district,
            village=req.village or req.district,
            primary_crops=req.primary_crops or "Tomato, Onion",
            acreage=req.acreage or "5.0 Acres",
        ))
    else:
        db.add(BuyerProfile(
            user_id=user.id,
            business_name=req.business_name or f"{req.name.strip()} Agro Traders",
            business_type=req.business_type or "Wholesale Mandi Trader",
            gst_license=req.gst_license or "",
            state=req.state,
            district=req.district,
            location=f"{req.district}, {req.state}",
            preferred_crops=req.preferred_crops or "Tomato, Onion, Rice, Cotton",
        ))

    db.add(FarmerPreferences(
        user_id=user.id,
        preferred_language=req.preferred_language or "en",
        default_location=f"{req.district}, {req.state}",
        default_state=req.state,
        default_district=req.district,
    ))
    db.commit()
    db.refresh(user)

    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@app.post("/api/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    ident = req.identifier.strip().lower()
    digits = "".join(ch for ch in ident if ch.isdigit())[-10:]
    user = db.query(User).filter(
        (User.username == ident)
        | (User.email == ident)
        | (User.phone == (digits if len(digits) == 10 else ident))
    ).first()

    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials. Please check your username/phone and password.")

    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@app.get("/api/auth/me")
def get_me(user: User = Depends(get_current_user)):
    return _serialize_user(user)


@app.get("/api/auth/demo-accounts")
def list_demo_accounts(db: Session = Depends(get_db)):
    """Expose non-sensitive demo account identifiers for quick evaluation login."""
    users = db.query(User).order_by(User.id.asc()).limit(6).all()
    return [
        {
            "id": u.id,
            "role": u.role,
            "name": u.name,
            "username": u.username,
            "avatar": u.avatar,
            "location": (
                f"{u.farmer_profile.district}, {u.farmer_profile.state}"
                if u.farmer_profile
                else (u.buyer_profile.location if u.buyer_profile else "")
            ),
        }
        for u in users
    ]


@app.put("/api/profile")
def update_profile(
    req: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.name:
        user.name = req.name.strip()
    if req.phone:
        digits = "".join(ch for ch in req.phone if ch.isdigit())[-10:]
        if len(digits) == 10:
            user.phone = digits
    if req.email is not None:
        user.email = req.email

    if user.role == "farmer" and user.farmer_profile:
        fp = user.farmer_profile
        for field in ("state", "district", "tehsil", "village", "pincode", "primary_crops", "acreage", "kisan_card_number"):
            val = getattr(req, field)
            if val is not None:
                setattr(fp, field, val)
    elif user.role == "buyer" and user.buyer_profile:
        bp = user.buyer_profile
        for field in ("business_name", "business_type", "gst_license", "state", "district", "location", "preferred_crops"):
            val = getattr(req, field)
            if val is not None:
                setattr(bp, field, val)

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@app.put("/api/preferences")
def update_preferences(
    req: PreferencesUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = user.preferences
    if not prefs:
        prefs = FarmerPreferences(user_id=user.id)
        db.add(prefs)

    for field in (
        "preferred_language",
        "default_location",
        "default_state",
        "default_district",
        "transport_rate_per_km",
        "theme",
        "voice_auto_speak",
        "speech_rate",
    ):
        val = getattr(req, field)
        if val is not None:
            setattr(prefs, field, val)

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


# ---------------------------------------------------------------------------
# Secure File Upload
# ---------------------------------------------------------------------------

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@app.post("/api/uploads/image")
async def upload_image(
    file: UploadFile = File(...),
    _user: User = Depends(get_current_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, or WEBP crop images are allowed.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds maximum allowed size.")

    safe_name = f"crop_{uuid.uuid4().hex[:12]}{ext}"
    dest = UPLOAD_DIR / safe_name
    dest.write_bytes(content)
    return {"image_url": f"/uploads/{safe_name}", "filename": safe_name}


# ---------------------------------------------------------------------------
# Market Price Discovery & Net Profit Engine
# ---------------------------------------------------------------------------

@app.get("/api/markets")
def list_markets(db: Session = Depends(get_db)):
    markets = db.query(Market).order_by(Market.state.asc(), Market.name.asc()).all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "state": m.state,
            "district": m.district,
            "location": m.location_label,
            "latitude": m.latitude,
            "longitude": m.longitude,
            "commission_percent": m.commission_percent,
            "unloading_fee_per_qtl": m.unloading_fee_per_qtl,
            "packaging_fee_per_qtl": m.packaging_fee_per_qtl,
        }
        for m in markets
    ]


@app.get("/api/market-prices")
def market_prices_endpoint(
    crop: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    market_id: Optional[int] = Query(None),
    lat: Optional[float] = Query(None),
    lon: Optional[float] = Query(None),
    db: Session = Depends(get_db),
):
    return get_market_prices(db=db, crop=crop, state=state, market_id=market_id, user_lat=lat, user_lon=lon)


@app.get("/api/market-prices/trends")
def market_price_trends_endpoint(
    crop: str = Query("Tomato"),
    market_id: Optional[int] = Query(None),
    period: str = Query("daily", pattern="^(daily|weekly|monthly)$"),
    db: Session = Depends(get_db),
):
    return get_price_trends(db=db, crop=crop, market_id=market_id, period=period)


@app.post("/api/profit/recommend")
def profit_recommend_endpoint(req: ProfitComparisonRequest, db: Session = Depends(get_db)):
    return compare_market_net_profit(db=db, req=req)


# ---------------------------------------------------------------------------
# Farmer Produce Listings, Enquiries & Buyers
# ---------------------------------------------------------------------------

@app.get("/api/listings")
def list_crop_listings(
    crop: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    grade: Optional[str] = Query(None),
    min_qty_kg: Optional[float] = Query(None),
    max_price_kg: Optional[float] = Query(None),
    auction_only: Optional[bool] = Query(None),
    mine: bool = Query(False),
    status_filter: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    q = db.query(CropListing)
    if mine:
        if not user:
            raise HTTPException(status_code=401, detail="Sign in to view your listings.")
        q = q.filter(CropListing.farmer_id == user.id)
    elif status_filter:
        q = q.filter(CropListing.status == status_filter)
    else:
        q = q.filter(CropListing.status == "active")

    if crop:
        q = q.filter(CropListing.crop_name.ilike(f"%{crop.strip()}%"))
    if location:
        q = q.filter(CropListing.location.ilike(f"%{location.strip()}%"))
    if grade:
        q = q.filter(CropListing.quality_grade.ilike(f"%{grade.strip()}%"))
    if min_qty_kg is not None:
        q = q.filter(CropListing.quantity_kg >= min_qty_kg)
    if max_price_kg is not None:
        q = q.filter(CropListing.expected_price_per_kg <= max_price_kg)
    if auction_only is True:
        q = q.filter(CropListing.is_auction == True)  # noqa: E712

    total = q.count()
    items = q.order_by(desc(CropListing.created_at)).offset((page - 1) * limit).limit(limit).all()
    return {"total": total, "page": page, "limit": limit, "items": [_serialize_listing(l) for l in items]}


@app.post("/api/listings", status_code=status.HTTP_201_CREATED)
def create_crop_listing(
    req: CropListingCreate,
    user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    if not req.confirmed:
        raise HTTPException(status_code=400, detail="Explicit farmer confirmation is required before publishing a crop listing.")

    listing = CropListing(
        farmer_id=user.id,
        crop_name=req.crop_name.strip().title(),
        variety=req.variety.strip(),
        quantity_kg=req.quantity_kg,
        expected_price_per_kg=req.expected_price_per_kg,
        expected_price_per_qtl=round(req.expected_price_per_kg * 100.0, 2),
        harvest_date=req.harvest_date,
        location=req.location.strip(),
        district=req.district or (user.farmer_profile.district if user.farmer_profile else ""),
        state=req.state or (user.farmer_profile.state if user.farmer_profile else ""),
        quality_grade=req.quality_grade,
        description=req.description or "",
        image_url=req.image_url or "",
        is_auction=req.is_auction,
        auction_end_date=req.auction_end_date,
        status="active",
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return _serialize_listing(listing)


@app.put("/api/listings/{listing_id}")
def update_crop_listing(
    listing_id: int,
    req: CropListingUpdate,
    user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Crop listing not found.")
    if listing.farmer_id != user.id:
        raise HTTPException(status_code=403, detail="You can only modify your own listings.")

    for field in ("crop_name", "variety", "quantity_kg", "harvest_date", "location", "quality_grade", "description", "image_url", "is_auction", "status"):
        val = getattr(req, field)
        if val is not None:
            setattr(listing, field, val)
    if req.expected_price_per_kg is not None:
        listing.expected_price_per_kg = req.expected_price_per_kg
        listing.expected_price_per_qtl = round(req.expected_price_per_kg * 100.0, 2)

    db.commit()
    db.refresh(listing)
    return _serialize_listing(listing)


@app.delete("/api/listings/{listing_id}")
def delete_crop_listing(
    listing_id: int,
    user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")
    if listing.farmer_id != user.id:
        raise HTTPException(status_code=403, detail="You can only delete your own listings.")
    db.delete(listing)
    db.commit()
    return {"deleted": True, "listing_id": listing_id}


@app.get("/api/buyers")
def list_buyers(crop: Optional[str] = Query(None), db: Session = Depends(get_db)):
    rows = db.query(BuyerProfile, User).join(User, BuyerProfile.user_id == User.id).all()
    buyers = []
    for bp, u in rows:
        if crop and crop.lower() not in (bp.preferred_crops or "").lower():
            continue
        buyers.append({
            "id": u.id,
            "name": u.name,
            "phone": u.phone,
            "email": u.email,
            "business_name": bp.business_name,
            "business_type": bp.business_type,
            "location": bp.location,
            "state": bp.state,
            "district": bp.district,
            "preferred_crops": bp.preferred_crops,
            "min_order_kg": bp.min_order_kg,
            "verified": bp.verified,
        })
    return buyers


@app.get("/api/listings/{listing_id}/enquiries")
def list_enquiries(
    listing_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")
    q = db.query(BuyerEnquiry).filter(BuyerEnquiry.listing_id == listing_id)
    if user.role == "buyer":
        q = q.filter(BuyerEnquiry.buyer_id == user.id)
    elif listing.farmer_id != user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view enquiries for another farmer's listing.")

    return [
        {
            "id": e.id,
            "listing_id": e.listing_id,
            "buyer_id": e.buyer_id,
            "buyer_name": e.buyer.name if e.buyer else "Buyer",
            "buyer_business": e.buyer.buyer_profile.business_name if (e.buyer and e.buyer.buyer_profile) else "",
            "offered_price_per_kg": e.offered_price_per_kg,
            "requested_qty_kg": e.requested_qty_kg,
            "message": e.message,
            "reply_message": e.reply_message,
            "status": e.status,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in q.order_by(desc(BuyerEnquiry.created_at)).all()
    ]


@app.post("/api/listings/{listing_id}/enquiries", status_code=status.HTTP_201_CREATED)
def create_enquiry(
    listing_id: int,
    req: EnquiryCreate,
    user: User = Depends(require_role("buyer")),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing or listing.status != "active":
        raise HTTPException(status_code=404, detail="Active crop listing not found.")

    enq = BuyerEnquiry(
        listing_id=listing.id,
        buyer_id=user.id,
        farmer_id=listing.farmer_id,
        offered_price_per_kg=req.offered_price_per_kg,
        requested_qty_kg=req.requested_qty_kg,
        message=req.message.strip(),
        status="open",
    )
    db.add(enq)
    db.add(Notification(
        user_id=listing.farmer_id,
        title=f"New Buyer Enquiry on {listing.crop_name}",
        message=f"{user.name} enquired about {listing.crop_name}: {req.message[:100]}",
        category="enquiry",
        related_id=listing.id,
    ))
    db.commit()
    db.refresh(enq)
    return {"id": enq.id, "status": enq.status, "message": enq.message}


@app.post("/api/enquiries/{enquiry_id}/reply")
def reply_enquiry(
    enquiry_id: int,
    req: EnquiryReply,
    user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    enq = db.query(BuyerEnquiry).filter(BuyerEnquiry.id == enquiry_id).first()
    if not enq or enq.farmer_id != user.id:
        raise HTTPException(status_code=404, detail="Enquiry not found.")
    enq.reply_message = req.reply_message.strip()
    enq.status = "replied"
    db.add(Notification(
        user_id=enq.buyer_id,
        title="Farmer Replied to Your Enquiry",
        message=f"{user.name}: {enq.reply_message[:120]}",
        category="enquiry",
        related_id=enq.listing_id,
    ))
    db.commit()
    return {"id": enq.id, "status": enq.status, "reply_message": enq.reply_message}


# ---------------------------------------------------------------------------
# Reverse Auctions & Bidding
# ---------------------------------------------------------------------------

@app.get("/api/auctions")
def list_auctions(db: Session = Depends(get_db)):
    auctions = db.query(CropListing).filter(CropListing.is_auction == True).order_by(desc(CropListing.created_at)).all()  # noqa: E712
    results = []
    for l in auctions:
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
                "created_at": b.created_at.isoformat() if b.created_at else None,
            }
            for b in sorted(l.bids, key=lambda x: x.created_at, reverse=True)
        ]
        results.append(item)
    return results


@app.post("/api/listings/{listing_id}/bids", status_code=status.HTTP_201_CREATED)
def place_bid(
    listing_id: int,
    req: BidCreate,
    user: User = Depends(require_role("buyer")),
    db: Session = Depends(get_db),
):
    listing = db.query(CropListing).filter(CropListing.id == listing_id).first()
    if not listing or listing.status != "active":
        raise HTTPException(status_code=404, detail="Active listing not found for bidding.")
    if not listing.is_auction:
        raise HTTPException(status_code=400, detail="This listing is not open for reverse auction bidding.")
    if req.quantity_kg > listing.quantity_kg:
        raise HTTPException(status_code=400, detail=f"Requested quantity exceeds available {listing.quantity_kg} kg.")

    bid = Bid(
        listing_id=listing.id,
        buyer_id=user.id,
        offer_price_per_kg=req.offer_price_per_kg,
        offer_price_per_qtl=round(req.offer_price_per_kg * 100.0, 2),
        quantity_kg=req.quantity_kg,
        message=req.message or "",
        status="pending",
    )
    db.add(bid)
    db.add(Notification(
        user_id=listing.farmer_id,
        title=f"New Bid on {listing.crop_name}",
        message=f"{user.name} offered ₹{req.offer_price_per_kg}/kg for {req.quantity_kg} kg.",
        category="bid",
        related_id=listing.id,
    ))
    db.commit()
    db.refresh(bid)
    return {
        "id": bid.id,
        "listing_id": bid.listing_id,
        "buyer_id": bid.buyer_id,
        "buyer_name": user.name,
        "offer_price_per_kg": bid.offer_price_per_kg,
        "offer_price_per_qtl": bid.offer_price_per_qtl,
        "quantity_kg": bid.quantity_kg,
        "status": bid.status,
        "created_at": bid.created_at.isoformat() if bid.created_at else None,
    }


@app.post("/api/bids/{bid_id}/decision")
def decide_bid(
    bid_id: int,
    req: BidDecision,
    user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    bid = db.query(Bid).filter(Bid.id == bid_id).first()
    if not bid:
        raise HTTPException(status_code=404, detail="Bid not found.")
    listing = bid.listing
    if listing.farmer_id != user.id:
        raise HTTPException(status_code=403, detail="Only the listing owner can accept or reject bids.")
    if bid.status != "pending":
        raise HTTPException(status_code=400, detail=f"Bid has already been {bid.status}.")

    if req.action == "accept":
        if not req.confirmed:
            raise HTTPException(status_code=400, detail="Explicit confirmation required to accept a bid.")
        bid.status = "accepted"
        listing.status = "sold"
        # Reject remaining pending bids on the sold lot
        for other in listing.bids:
            if other.id != bid.id and other.status == "pending":
                other.status = "rejected"

        subtotal = round(bid.offer_price_per_kg * bid.quantity_kg, 2)
        delivery_fee = 450.0
        order_num = f"KM-{secrets.randbelow(900000) + 100000}"
        order = Order(
            order_number=order_num,
            buyer_id=bid.buyer_id,
            seller_id=listing.farmer_id,
            order_type="auction",
            listing_id=listing.id,
            title=f"{listing.crop_name} ({listing.variety}) - {bid.quantity_kg:.0f} kg [Auction]",
            items_json=json.dumps([{"name": listing.crop_name, "quantity_kg": bid.quantity_kg, "unit_price": bid.offer_price_per_kg}]),
            quantity_kg=bid.quantity_kg,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=round(subtotal + delivery_fee, 2),
            shipping_address=bid.buyer.buyer_profile.location if (bid.buyer and bid.buyer.buyer_profile) else "Buyer Warehouse",
            notes=f"Accepted bid #{bid.id}",
            status="confirmed",
        )
        db.add(order)
        db.flush()
        db.add(Delivery(
            order_id=order.id,
            tracking_number=f"TRK-{secrets.randbelow(900000) + 100000}",
            pickup_location=listing.location,
            drop_location=order.shipping_address,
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
            user_id=bid.buyer_id,
            title=f"Your Bid Was Accepted! ({listing.crop_name})",
            message=f"{user.name} accepted your bid of ₹{bid.offer_price_per_kg}/kg. Order {order_num} created.",
            category="order",
            related_id=order.id,
        ))
        db.commit()
        return {"bid_id": bid.id, "status": "accepted", "order_number": order_num}

    bid.status = "rejected"
    db.add(Notification(
        user_id=bid.buyer_id,
        title=f"Bid Update ({listing.crop_name})",
        message=f"Your bid of ₹{bid.offer_price_per_kg}/kg on {listing.crop_name} was not accepted.",
        category="bid",
        related_id=listing.id,
    ))
    db.commit()
    return {"bid_id": bid.id, "status": "rejected"}


# ---------------------------------------------------------------------------
# Collective Selling for Small Farmers
# ---------------------------------------------------------------------------

def _serialize_collective(c: CollectiveListing) -> Dict[str, Any]:
    return {
        "id": c.id,
        "title": c.title,
        "crop_name": c.crop_name,
        "variety": c.variety,
        "target_quantity_kg": c.target_quantity_kg,
        "total_quantity_kg": c.total_quantity_kg,
        "progress_pct": min(100, round((c.total_quantity_kg / c.target_quantity_kg) * 100, 1)) if c.target_quantity_kg else 0,
        "asking_price_per_kg": c.asking_price_per_kg,
        "asking_price_per_qtl": round(c.asking_price_per_kg * 100.0, 2),
        "location": c.location,
        "quality_grade": c.quality_grade,
        "status": c.status,
        "contributor_count": len(c.contributions),
        "contributions": [
            {
                "id": ct.id,
                "farmer_id": ct.farmer_id,
                "farmer_name": ct.farmer.name if ct.farmer else "Farmer",
                "quantity_kg": ct.quantity_kg,
                "quality_grade": ct.quality_grade,
                "notes": ct.notes,
                "joined_at": ct.joined_at.isoformat() if ct.joined_at else None,
            }
            for ct in c.contributions
        ],
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@app.get("/api/collectives")
def list_collectives(crop: Optional[str] = Query(None), db: Session = Depends(get_db)):
    q = db.query(CollectiveListing)
    if crop:
        q = q.filter(CollectiveListing.crop_name.ilike(f"%{crop.strip()}%"))
    return [_serialize_collective(c) for c in q.order_by(desc(CollectiveListing.created_at)).all()]


@app.post("/api/collectives", status_code=status.HTTP_201_CREATED)
def create_collective(
    req: CollectiveCreate,
    user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    c = CollectiveListing(
        title=req.title.strip(),
        crop_name=req.crop_name.strip().title(),
        variety=req.variety.strip(),
        target_quantity_kg=req.target_quantity_kg,
        total_quantity_kg=req.initial_quantity_kg,
        asking_price_per_kg=req.asking_price_per_kg,
        location=req.location.strip(),
        quality_grade=req.quality_grade,
        status="ready" if req.initial_quantity_kg >= req.target_quantity_kg else "open",
        created_by_id=user.id,
    )
    db.add(c)
    db.flush()
    db.add(CollectiveContribution(
        collective_id=c.id,
        farmer_id=user.id,
        quantity_kg=req.initial_quantity_kg,
        quality_grade=req.quality_grade,
        notes="Pool initiator",
    ))
    db.commit()
    db.refresh(c)
    return _serialize_collective(c)


@app.post("/api/collectives/{collective_id}/join")
def join_collective(
    collective_id: int,
    req: CollectiveJoin,
    user: User = Depends(require_role("farmer")),
    db: Session = Depends(get_db),
):
    c = db.query(CollectiveListing).filter(CollectiveListing.id == collective_id).first()
    if not c or c.status == "sold":
        raise HTTPException(status_code=404, detail="Collective pool not found or already sold.")

    db.add(CollectiveContribution(
        collective_id=c.id,
        farmer_id=user.id,
        quantity_kg=req.quantity_kg,
        quality_grade=req.quality_grade,
        notes=req.notes or "",
    ))
    c.total_quantity_kg = round(c.total_quantity_kg + req.quantity_kg, 2)
    if c.total_quantity_kg >= c.target_quantity_kg:
        c.status = "ready"
    db.commit()
    db.refresh(c)
    return _serialize_collective(c)


# ---------------------------------------------------------------------------
# Agri-Input Inventory & Orders / Delivery / Payment Tracking
# ---------------------------------------------------------------------------

@app.get("/api/inventory")
def list_inventory(category: Optional[str] = Query(None), q: Optional[str] = Query(None), db: Session = Depends(get_db)):
    query = db.query(InventoryProduct)
    if category and category != "all":
        query = query.filter(InventoryProduct.category == category)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (InventoryProduct.name.ilike(like))
            | (InventoryProduct.crops.ilike(like))
            | (InventoryProduct.description.ilike(like))
        )
    items = query.order_by(InventoryProduct.id.asc()).all()
    return [
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "category": p.category,
            "price": p.price,
            "mrp": p.mrp,
            "subsidy_discount": p.subsidy_discount,
            "unit": p.unit,
            "stock_qty": p.stock_qty,
            "crops": p.crops,
            "description": p.description,
            "dosage": p.dosage,
            "badge": p.badge,
            "image_url": p.image_url,
        }
        for p in items
    ]


@app.get("/api/orders")
def list_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = (
        db.query(Order)
        .filter((Order.buyer_id == user.id) | (Order.seller_id == user.id))
        .order_by(desc(Order.created_at))
        .all()
    )
    return [_serialize_order(o) for o in orders]


@app.post("/api/orders", status_code=status.HTTP_201_CREATED)
def create_order(
    req: OrderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order_num = f"KM-{secrets.randbelow(900000) + 100000}"

    if req.order_type == "agri_input":
        if not req.items:
            raise HTTPException(status_code=400, detail="Cart items are required.")
        items_detail = []
        subtotal = 0.0
        for item_in in req.items:
            prod = db.query(InventoryProduct).filter(InventoryProduct.id == item_in.product_id).first()
            if not prod:
                raise HTTPException(status_code=404, detail=f"Product #{item_in.product_id} not found.")
            if prod.stock_qty < item_in.quantity:
                raise HTTPException(status_code=400, detail=f"Insufficient stock for {prod.name}.")
            prod.stock_qty -= item_in.quantity
            line_total = round(prod.price * item_in.quantity, 2)
            subtotal += line_total
            items_detail.append({
                "product_id": prod.id,
                "name": prod.name,
                "quantity": item_in.quantity,
                "unit_price": prod.price,
                "line_total": line_total,
            })
        delivery_fee = 0.0 if subtotal >= 1000 else 80.0
        order = Order(
            order_number=order_num,
            buyer_id=user.id,
            seller_id=None,
            order_type="agri_input",
            title=items_detail[0]["name"] + (f" + {len(items_detail) - 1} more" if len(items_detail) > 1 else ""),
            items_json=json.dumps(items_detail),
            quantity_kg=0.0,
            subtotal=round(subtotal, 2),
            delivery_fee=delivery_fee,
            total_amount=round(subtotal + delivery_fee, 2),
            shipping_address=req.shipping_address.strip(),
            notes=req.notes or "",
            status="confirmed",
        )
        pickup_loc = "Kisan Vigyaan Agri-Input Hub"
    elif req.order_type == "collective":
        coll = db.query(CollectiveListing).filter(CollectiveListing.id == req.collective_id).first()
        if not coll or coll.status == "sold":
            raise HTTPException(status_code=404, detail="Collective lot not available.")
        qty = req.quantity_kg or coll.total_quantity_kg
        subtotal = round(qty * coll.asking_price_per_kg, 2)
        delivery_fee = 550.0
        coll.status = "sold"
        order = Order(
            order_number=order_num,
            buyer_id=user.id,
            seller_id=coll.created_by_id,
            order_type="collective",
            collective_id=coll.id,
            title=f"{coll.title} ({qty:.0f} kg)",
            items_json=json.dumps([{"name": coll.crop_name, "quantity_kg": qty, "unit_price": coll.asking_price_per_kg}]),
            quantity_kg=qty,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=round(subtotal + delivery_fee, 2),
            shipping_address=req.shipping_address.strip(),
            notes=req.notes or "",
            status="confirmed",
        )
        pickup_loc = coll.location
    else:
        listing = db.query(CropListing).filter(CropListing.id == req.listing_id).first()
        if not listing or listing.status != "active":
            raise HTTPException(status_code=404, detail="Active crop listing not found.")
        qty = req.quantity_kg or listing.quantity_kg
        if qty > listing.quantity_kg:
            raise HTTPException(status_code=400, detail=f"Requested quantity exceeds available {listing.quantity_kg} kg.")
        subtotal = round(qty * listing.expected_price_per_kg, 2)
        delivery_fee = 350.0
        listing.quantity_kg = round(listing.quantity_kg - qty, 2)
        if listing.quantity_kg <= 0:
            listing.status = "sold"
        order = Order(
            order_number=order_num,
            buyer_id=user.id,
            seller_id=listing.farmer_id,
            order_type="produce",
            listing_id=listing.id,
            title=f"{listing.crop_name} ({listing.variety}) - {qty:.0f} kg",
            items_json=json.dumps([{"name": listing.crop_name, "quantity_kg": qty, "unit_price": listing.expected_price_per_kg}]),
            quantity_kg=qty,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total_amount=round(subtotal + delivery_fee, 2),
            shipping_address=req.shipping_address.strip(),
            notes=req.notes or "",
            status="confirmed",
        )
        pickup_loc = listing.location

    db.add(order)
    db.flush()
    db.add(Delivery(
        order_id=order.id,
        tracking_number=f"TRK-{secrets.randbelow(900000) + 100000}",
        pickup_location=pickup_loc,
        drop_location=req.shipping_address.strip(),
        status="confirmed",
    ))
    db.add(PaymentStatus(
        order_id=order.id,
        method=req.payment_method,
        transaction_ref=f"TXN-{secrets.randbelow(9000000) + 1000000}",
        amount=order.total_amount,
        status="pending" if req.payment_method == "cod" else "paid",
    ))
    if order.seller_id:
        db.add(Notification(
            user_id=order.seller_id,
            title=f"New Order Confirmed ({order.order_number})",
            message=f"{user.name} placed an order for {order.title}.",
            category="order",
            related_id=order.id,
        ))
    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@app.put("/api/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    req: OrderStatusUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if user.id not in (order.buyer_id, order.seller_id):
        raise HTTPException(status_code=403, detail="Not authorized to update this order.")
    if req.status == "cancelled" and not req.confirmed:
        raise HTTPException(status_code=400, detail="Explicit confirmation required to cancel order.")

    order.status = req.status
    if order.delivery:
        order.delivery.status = req.status
    if order.payment and req.status == "cancelled" and order.payment.status == "paid":
        order.payment.status = "refunded"
    elif order.payment and req.status == "delivered" and order.payment.status == "pending":
        order.payment.status = "paid"

    db.commit()
    db.refresh(order)
    return _serialize_order(order)


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

@app.get("/api/notifications")
def get_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.user_id == user.id).order_by(desc(Notification.created_at)).limit(30).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "is_read": n.is_read,
            "related_id": n.related_id,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@app.post("/api/notifications/read-all")
def mark_notifications_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read == False).update({"is_read": True})  # noqa: E712
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Kisan Voice Assistant (ASR Proxy + Allowlisted Action Controller + History)
# ---------------------------------------------------------------------------

@app.get("/api/voice/languages")
def voice_languages():
    return SUPPORTED_VOICE_LANGUAGES


@app.post("/api/voice/transcribe")
async def voice_transcribe(
    file: UploadFile = File(...),
    language: Optional[str] = Form(None),
    _user: Optional[User] = Depends(get_current_user_optional),
):
    audio_bytes = await file.read()
    return transcribe_audio_with_groq(audio_bytes, file.filename or "voice.webm", language=language)


@app.post("/api/voice/command")
def voice_command(
    req: VoiceCommandRequest,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    return execute_voice_command(
        db=db,
        transcript=req.transcript,
        requested_lang=req.language,
        current_page=req.current_page or "home",
        user=user,
        context_data=req.context_data,
    )


@app.get("/api/voice/history")
def voice_history(
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    q = db.query(VoiceCommandHistory)
    if user:
        q = q.filter(VoiceCommandHistory.user_id == user.id)
    rows = q.order_by(desc(VoiceCommandHistory.created_at)).limit(25).all()
    return [
        {
            "id": r.id,
            "language": r.language,
            "transcript": r.transcript,
            "detected_intent": r.detected_intent,
            "action_name": r.action_name,
            "execution_status": r.execution_status,
            "response_text": r.response_text,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


if __name__ == "__main__":
    uvicorn.run("backend.main:app", host=HOST, port=PORT, reload=True)
