"""SQLAlchemy ORM models for Kisan Vigyaan + AgriMarket."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from backend.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String(20), nullable=False, default="farmer")  # farmer | buyer
    name = Column(String(120), nullable=False)
    username = Column(String(80), unique=True, index=True, nullable=False)
    phone = Column(String(30), unique=True, index=True, nullable=False)
    email = Column(String(120), nullable=True)
    password_hash = Column(String(255), nullable=False)
    avatar = Column(String(20), default="👨‍🌾")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    farmer_profile = relationship("FarmerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    buyer_profile = relationship("BuyerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    preferences = relationship("FarmerPreferences", back_populates="user", uselist=False, cascade="all, delete-orphan")
    listings = relationship("CropListing", back_populates="farmer", cascade="all, delete-orphan")
    bids = relationship("Bid", back_populates="buyer", cascade="all, delete-orphan")
    voice_history = relationship("VoiceCommandHistory", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    state = Column(String(80), default="Maharashtra")
    district = Column(String(80), default="Sangli")
    tehsil = Column(String(80), default="Miraj")
    village = Column(String(100), default="Kupwad")
    pincode = Column(String(12), default="416416")
    latitude = Column(Float, default=16.8524)
    longitude = Column(Float, default=74.5815)
    primary_crops = Column(String(200), default="Tomato, Onion, Cotton")
    acreage = Column(String(60), default="6.5 Acres")
    kisan_card_number = Column(String(60), default="")
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="farmer_profile")


class BuyerProfile(Base):
    __tablename__ = "buyer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name = Column(String(160), nullable=False)
    business_type = Column(String(80), default="Wholesale Mandi Trader")
    gst_license = Column(String(60), default="")
    state = Column(String(80), default="Maharashtra")
    district = Column(String(80), default="Pune")
    location = Column(String(160), default="Pune APMC Market Yard")
    preferred_crops = Column(String(240), default="Tomato, Onion, Rice, Cotton")
    min_order_kg = Column(Float, default=100.0)
    verified = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="buyer_profile")


class Market(Base):
    __tablename__ = "markets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False, index=True)
    state = Column(String(80), nullable=False)
    district = Column(String(80), nullable=False)
    location_label = Column(String(160), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    commission_percent = Column(Float, default=2.0)
    unloading_fee_per_qtl = Column(Float, default=25.0)
    packaging_fee_per_qtl = Column(Float, default=40.0)
    created_at = Column(DateTime, default=utcnow)

    prices = relationship("MarketPrice", back_populates="market", cascade="all, delete-orphan")


class MarketPrice(Base):
    __tablename__ = "market_prices"

    id = Column(Integer, primary_key=True, index=True)
    market_id = Column(Integer, ForeignKey("markets.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(80), nullable=False, index=True)
    regional_names = Column(String(240), default="")
    variety = Column(String(80), default="Standard")
    min_price_qtl = Column(Float, nullable=False)
    max_price_qtl = Column(Float, nullable=False)
    modal_price_qtl = Column(Float, nullable=False)
    arrivals_qtl = Column(Float, default=0.0)
    price_date = Column(String(20), nullable=False, index=True)  # YYYY-MM-DD
    source = Column(String(80), default="DEMO DATA (AGMARKNET Schema)")
    is_demo = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    market = relationship("Market", back_populates="prices")


class CropListing(Base):
    __tablename__ = "crop_listings"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(80), nullable=False, index=True)
    variety = Column(String(120), default="Standard")
    quantity_kg = Column(Float, nullable=False)
    expected_price_per_kg = Column(Float, nullable=False)
    expected_price_per_qtl = Column(Float, nullable=False)
    harvest_date = Column(String(40), nullable=False)
    location = Column(String(160), nullable=False)
    district = Column(String(80), default="")
    state = Column(String(80), default="")
    quality_grade = Column(String(80), default="Grade A")
    description = Column(Text, default="")
    image_url = Column(String(500), default="")
    is_auction = Column(Boolean, default=False)
    auction_end_date = Column(String(40), nullable=True)
    status = Column(String(30), default="active", index=True)  # active | paused | sold | closed
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    farmer = relationship("User", back_populates="listings")
    bids = relationship("Bid", back_populates="listing", cascade="all, delete-orphan")
    enquiries = relationship("BuyerEnquiry", back_populates="listing", cascade="all, delete-orphan")


class Bid(Base):
    __tablename__ = "bids"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    offer_price_per_kg = Column(Float, nullable=False)
    offer_price_per_qtl = Column(Float, nullable=False)
    quantity_kg = Column(Float, nullable=False)
    message = Column(Text, default="")
    status = Column(String(30), default="pending", index=True)  # pending | accepted | rejected
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    listing = relationship("CropListing", back_populates="bids")
    buyer = relationship("User", back_populates="bids")


class BuyerEnquiry(Base):
    __tablename__ = "buyer_enquiries"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    offered_price_per_kg = Column(Float, nullable=True)
    requested_qty_kg = Column(Float, nullable=True)
    message = Column(Text, nullable=False)
    reply_message = Column(Text, nullable=True)
    status = Column(String(30), default="open")  # open | replied | closed
    created_at = Column(DateTime, default=utcnow)

    listing = relationship("CropListing", back_populates="enquiries")
    buyer = relationship("User", foreign_keys=[buyer_id])
    farmer = relationship("User", foreign_keys=[farmer_id])


class CollectiveListing(Base):
    __tablename__ = "collective_listings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False)
    crop_name = Column(String(80), nullable=False, index=True)
    variety = Column(String(120), default="Mixed Grade A")
    target_quantity_kg = Column(Float, nullable=False)
    total_quantity_kg = Column(Float, default=0.0)
    asking_price_per_kg = Column(Float, nullable=False)
    location = Column(String(160), nullable=False)
    quality_grade = Column(String(80), default="Grade A Pooled")
    status = Column(String(30), default="open")  # open | ready | sold
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    contributions = relationship("CollectiveContribution", back_populates="collective", cascade="all, delete-orphan")


class CollectiveContribution(Base):
    __tablename__ = "collective_contributions"

    id = Column(Integer, primary_key=True, index=True)
    collective_id = Column(Integer, ForeignKey("collective_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    quantity_kg = Column(Float, nullable=False)
    quality_grade = Column(String(80), default="Grade A")
    notes = Column(String(240), default="")
    joined_at = Column(DateTime, default=utcnow)

    collective = relationship("CollectiveListing", back_populates="contributions")
    farmer = relationship("User")


class InventoryProduct(Base):
    __tablename__ = "inventory_products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(40), unique=True, nullable=False)
    name = Column(String(180), nullable=False)
    category = Column(String(60), nullable=False, index=True)  # seeds | fertilizers | crop_protection | equipment
    price = Column(Float, nullable=False)
    mrp = Column(Float, nullable=False)
    subsidy_discount = Column(Float, default=0.0)
    unit = Column(String(60), nullable=False)
    stock_qty = Column(Integer, default=50)
    crops = Column(String(240), default="")
    description = Column(Text, default="")
    dosage = Column(String(180), default="")
    badge = Column(String(80), default="")
    image_url = Column(String(500), default="")
    created_at = Column(DateTime, default=utcnow)


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(40), unique=True, nullable=False, index=True)
    buyer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    seller_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    order_type = Column(String(30), nullable=False)  # produce | auction | collective | agri_input
    listing_id = Column(Integer, ForeignKey("crop_listings.id", ondelete="SET NULL"), nullable=True)
    collective_id = Column(Integer, ForeignKey("collective_listings.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    items_json = Column(Text, default="[]")
    quantity_kg = Column(Float, default=0.0)
    subtotal = Column(Float, nullable=False)
    delivery_fee = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    shipping_address = Column(String(300), default="")
    notes = Column(Text, default="")
    status = Column(String(30), default="confirmed", index=True)  # confirmed | packed | in_transit | delivered | cancelled
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    buyer = relationship("User", foreign_keys=[buyer_id])
    seller = relationship("User", foreign_keys=[seller_id])
    delivery = relationship("Delivery", back_populates="order", uselist=False, cascade="all, delete-orphan")
    payment = relationship("PaymentStatus", back_populates="order", uselist=False, cascade="all, delete-orphan")


class Delivery(Base):
    __tablename__ = "deliveries"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    tracking_number = Column(String(60), unique=True, nullable=False)
    pickup_location = Column(String(200), default="")
    drop_location = Column(String(200), default="")
    carrier_name = Column(String(120), default="Kisan AgriLogistics Express")
    distance_km = Column(Float, default=35.0)
    status = Column(String(30), default="confirmed")  # confirmed | packed | in_transit | delivered | cancelled
    estimated_delivery = Column(String(60), default="24-48 Hours")
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    order = relationship("Order", back_populates="delivery")


class PaymentStatus(Base):
    __tablename__ = "payment_statuses"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    method = Column(String(40), default="upi")  # upi | bank_transfer | cod | card
    transaction_ref = Column(String(80), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(30), default="pending")  # pending | paid | failed | refunded
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    order = relationship("Order", back_populates="payment")


class VoiceCommandHistory(Base):
    __tablename__ = "voice_command_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    language = Column(String(12), default="en")
    transcript = Column(Text, nullable=False)
    detected_intent = Column(String(80), nullable=False)
    action_name = Column(String(80), nullable=False)
    params_json = Column(Text, default="{}")
    execution_status = Column(String(30), default="executed")  # executed | needs_confirmation | needs_clarification | error
    response_text = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="voice_history")


class FarmerPreferences(Base):
    __tablename__ = "farmer_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    preferred_language = Column(String(12), default="en")
    default_location = Column(String(120), default="Sangli, Maharashtra")
    default_state = Column(String(80), default="Maharashtra")
    default_district = Column(String(80), default="Sangli")
    transport_rate_per_km = Column(Float, default=18.0)
    theme = Column(String(16), default="light")
    voice_auto_speak = Column(Boolean, default=True)
    speech_rate = Column(Float, default=0.95)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="preferences")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(40), default="marketplace")  # bid | order | enquiry | collective | system
    is_read = Column(Boolean, default=False)
    related_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="notifications")
