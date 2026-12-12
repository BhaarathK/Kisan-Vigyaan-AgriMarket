"""Pydantic request and response schemas for Kisan Vigyaan + AgriMarket."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Auth & Profiles
# ---------------------------------------------------------------------------

class SignupRequest(BaseModel):
    role: str = Field("farmer", pattern="^(farmer|buyer)$")
    name: str = Field(..., min_length=2, max_length=120)
    username: Optional[str] = Field(None, min_length=3, max_length=80)
    phone: str = Field(..., min_length=10, max_length=20)
    email: Optional[str] = None
    password: str = Field(..., min_length=4, max_length=128)
    preferred_language: str = "en"
    state: str = "Maharashtra"
    district: str = "Sangli"
    village: Optional[str] = "Kupwad"
    primary_crops: Optional[str] = "Tomato, Onion, Cotton"
    acreage: Optional[str] = "5.0 Acres"
    business_name: Optional[str] = None
    business_type: Optional[str] = "Wholesale Mandi Trader"
    gst_license: Optional[str] = ""
    preferred_crops: Optional[str] = "Tomato, Onion, Rice, Cotton"


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=2)
    password: str = Field(..., min_length=1)


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    tehsil: Optional[str] = None
    village: Optional[str] = None
    pincode: Optional[str] = None
    primary_crops: Optional[str] = None
    acreage: Optional[str] = None
    kisan_card_number: Optional[str] = None
    business_name: Optional[str] = None
    business_type: Optional[str] = None
    gst_license: Optional[str] = None
    location: Optional[str] = None
    preferred_crops: Optional[str] = None


class PreferencesUpdateRequest(BaseModel):
    preferred_language: Optional[str] = None
    default_location: Optional[str] = None
    default_state: Optional[str] = None
    default_district: Optional[str] = None
    transport_rate_per_km: Optional[float] = Field(None, ge=0)
    theme: Optional[str] = Field(None, pattern="^(light|dark)$")
    voice_auto_speak: Optional[bool] = None
    speech_rate: Optional[float] = Field(None, ge=0.5, le=2.0)


# ---------------------------------------------------------------------------
# Market Prices & Net Profit Recommendation
# ---------------------------------------------------------------------------

class ProfitComparisonRequest(BaseModel):
    crop_name: str = Field(..., min_length=1)
    quantity_kg: float = Field(..., gt=0)
    origin_location: Optional[str] = "Sangli, Maharashtra"
    origin_lat: Optional[float] = 16.8524
    origin_lon: Optional[float] = 74.5815
    transport_cost_per_km: float = Field(18.0, ge=0)
    loading_unloading_cost: float = Field(250.0, ge=0)
    packaging_cost: float = Field(300.0, ge=0)
    commission_percent: Optional[float] = Field(None, ge=0, le=25)
    other_expenses: float = Field(0.0, ge=0)
    spoilage_loss_percent: float = Field(2.0, ge=0, le=50)
    custom_selling_price_per_kg: Optional[float] = Field(None, gt=0)


# ---------------------------------------------------------------------------
# Crop Listings, Enquiries, Reverse Auctions, Collective Selling
# ---------------------------------------------------------------------------

class CropListingCreate(BaseModel):
    crop_name: str = Field(..., min_length=1, max_length=80)
    variety: str = Field("Standard", max_length=120)
    quantity_kg: float = Field(..., gt=0)
    expected_price_per_kg: float = Field(..., gt=0)
    harvest_date: str = Field(..., min_length=4, max_length=40)
    location: str = Field(..., min_length=2, max_length=160)
    district: Optional[str] = ""
    state: Optional[str] = ""
    quality_grade: str = Field("Grade A", max_length=80)
    description: Optional[str] = ""
    image_url: Optional[str] = ""
    is_auction: bool = False
    auction_end_date: Optional[str] = None
    confirmed: bool = False


class CropListingUpdate(BaseModel):
    crop_name: Optional[str] = None
    variety: Optional[str] = None
    quantity_kg: Optional[float] = Field(None, gt=0)
    expected_price_per_kg: Optional[float] = Field(None, gt=0)
    harvest_date: Optional[str] = None
    location: Optional[str] = None
    quality_grade: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    is_auction: Optional[bool] = None
    status: Optional[str] = Field(None, pattern="^(active|paused|sold|closed)$")


class EnquiryCreate(BaseModel):
    offered_price_per_kg: Optional[float] = Field(None, gt=0)
    requested_qty_kg: Optional[float] = Field(None, gt=0)
    message: str = Field(..., min_length=2, max_length=1000)


class EnquiryReply(BaseModel):
    reply_message: str = Field(..., min_length=1, max_length=1000)


class BidCreate(BaseModel):
    offer_price_per_kg: float = Field(..., gt=0)
    quantity_kg: float = Field(..., gt=0)
    message: Optional[str] = ""


class BidDecision(BaseModel):
    action: str = Field(..., pattern="^(accept|reject)$")
    confirmed: bool = False


class CollectiveCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=180)
    crop_name: str = Field(..., min_length=1, max_length=80)
    variety: str = Field("Grade A Pooled", max_length=120)
    target_quantity_kg: float = Field(..., gt=0)
    initial_quantity_kg: float = Field(..., gt=0)
    asking_price_per_kg: float = Field(..., gt=0)
    location: str = Field(..., min_length=2, max_length=160)
    quality_grade: str = "Grade A"


class CollectiveJoin(BaseModel):
    quantity_kg: float = Field(..., gt=0)
    quality_grade: str = "Grade A"
    notes: Optional[str] = ""


# ---------------------------------------------------------------------------
# Orders & Agri-Input Inventory Checkout
# ---------------------------------------------------------------------------

class OrderItemInput(BaseModel):
    product_id: int
    quantity: int = Field(..., ge=1)


class OrderCreate(BaseModel):
    order_type: str = Field("produce", pattern="^(produce|collective|agri_input)$")
    listing_id: Optional[int] = None
    collective_id: Optional[int] = None
    quantity_kg: Optional[float] = Field(None, gt=0)
    items: List[OrderItemInput] = Field(default_factory=list)
    shipping_address: str = Field(..., min_length=4, max_length=300)
    payment_method: str = Field("upi", pattern="^(upi|bank_transfer|cod|card)$")
    notes: Optional[str] = ""


class OrderStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(confirmed|packed|in_transit|delivered|cancelled)$")
    confirmed: bool = True


# ---------------------------------------------------------------------------
# Voice Assistant
# ---------------------------------------------------------------------------

class VoiceCommandRequest(BaseModel):
    transcript: str = Field(..., max_length=1000)
    language: Optional[str] = "en"
    current_page: Optional[str] = "home"
    context_data: Dict[str, Any] = Field(default_factory=dict)
