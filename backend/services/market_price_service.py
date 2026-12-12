"""Market Price Discovery Service with configurable AGMARKNET/OGD/e-NAM connectors and DEMO DATA fallback."""

import logging
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import requests
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.config import AGMARKNET_RESOURCE_ID, DATA_GOV_IN_API_KEY, ENAM_API_KEY, ENAM_API_URL
from backend.models import Market, MarketPrice

logger = logging.getLogger(__name__)

# Regional language crop aliases so farmers can search in Tamil, Hindi, Marathi, Telugu, Kannada, Malayalam
CROP_REGIONAL_MAP = {
    "tomato": ["tomato", "thakkali", "தக்காளி", "tamatar", "टमाटर", "टोमॅटो", "टमाटा", "టమోటా", "ಟೊಮೆಟೊ", "തക്കാളി"],
    "onion": ["onion", "vengayam", "வெங்காயம்", "pyaz", "प्याज", "कांदा", "kanda", "ఉల్లిపాయ", "ಈರುಳ್ಳಿ", "ഉള്ളി"],
    "rice": ["rice", "paddy", "arisi", "nellu", "அரிசி", "நெல்", "chawal", "चावल", "धान", "तांदूळ", "bhat", "వరి", "ಅಕ್ಕಿ", "അരി"],
    "wheat": ["wheat", "godhumai", "கோதுமை", "gehu", "गेहूं", "गहू", "gahu", "గోధుమ", "ಗೋಧಿ", "ഗോതമ്പ്"],
    "maize": ["maize", "corn", "makka", "makka cholam", "மக்காச்சோளம்", "मक्का", "मका", "మొక్కజొన్న", "ಮೆಕ್ಕೆಜೋಳ"],
    "cotton": ["cotton", "paruthi", "பருத்தி", "kapas", "कपास", "कापूस", "పత్తి", "ಹತ್ತಿ"],
    "groundnut": ["groundnut", "peanut", "verkadalai", "நிலக்கடலை", "mungfali", "मूंगफली", "भुईमूग", "వేరుశనగ", "ಕಡಲೆಕಾಯಿ"],
    "coconut": ["coconut", "thengai", "தேங்காய்", "nariyal", "नारियल", "खोबरे", "కొబ్బరి", "ತೆಂಗಿನಕಾಯಿ", "തേങ്ങ"],
    "potato": ["potato", "urulaikizhangu", "உருளைக்கிழங்கு", "aloo", "आलू", "बटाटा", "batata", "బంగాళాదుంప", "ಆಲೂಗಡ್ಡೆ"],
    "brinjal": ["brinjal", "eggplant", "kathirikai", "கத்திரிக்காய்", "baingan", "बैंगन", "वांगी", "వంకాయ", "ಬದನೆಕಾಯಿ"],
    "chilli": ["chilli", "chili", "milagai", "மிளகாய்", "mirch", "मिर्च", "मिरची", "మిరపకాయ", "ಮೆಣಸಿನಕಾಯಿ"],
}


def normalize_crop_name(query: str) -> str:
    """Resolve English or regional crop query to canonical crop name if matched."""
    q = (query or "").strip().lower()
    if not q:
        return ""
    for canonical, aliases in CROP_REGIONAL_MAP.items():
        for alias in aliases:
            if alias in q or q in alias:
                return canonical.title()
    return query.strip().title()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two GPS coordinates in kilometers."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def _fetch_live_ogd_agmarknet(crop: Optional[str] = None, state: Optional[str] = None) -> Optional[List[Dict[str, Any]]]:
    """Optional live fetch from Open Government Data Platform India (data.gov.in AGMARKNET API)."""
    import os
    api_key = (os.getenv("DATA_GOV_IN_API_KEY") or DATA_GOV_IN_API_KEY or "").strip()
    if not api_key:
        return None

    url = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}"
    params: Dict[str, Any] = {
        "api-key": api_key,
        "format": "json",
        "limit": 40,
    }
    if crop:
        params["filters[commodity]"] = crop
    if state:
        params["filters[state]"] = state

    try:
        resp = requests.get(url, params=params, timeout=6)
        if not resp.ok:
            logger.warning("OGD AGMARKNET API returned HTTP %s", resp.status_code)
            return None
        records = resp.json().get("records") or []
        if not records:
            return None

        normalized = []
        now_iso = datetime.now(timezone.utc).isoformat()
        for r in records:
            try:
                min_q = float(r.get("min_price") or 0)
                max_q = float(r.get("max_price") or 0)
                mod_q = float(r.get("modal_price") or 0)
                if mod_q <= 0:
                    continue
                normalized.append({
                    "crop_name": r.get("commodity", crop or "Unknown"),
                    "variety": r.get("variety", "Standard"),
                    "market_name": r.get("market", "APMC Mandi"),
                    "district": r.get("district", ""),
                    "state": r.get("state", ""),
                    "location": f"{r.get('district', '')}, {r.get('state', '')}".strip(", "),
                    "min_price_qtl": min_q,
                    "max_price_qtl": max_q,
                    "modal_price_qtl": mod_q,
                    "min_price_kg": round(min_q / 100.0, 2),
                    "max_price_kg": round(max_q / 100.0, 2),
                    "modal_price_kg": round(mod_q / 100.0, 2),
                    "arrivals_qtl": None,
                    "price_date": r.get("arrival_date", ""),
                    "updated_at": now_iso,
                    "source": "Open Government Data India (AGMARKNET Live API)",
                    "is_demo": False,
                })
            except (TypeError, ValueError):
                continue
        return normalized or None
    except Exception as exc:
        logger.warning("OGD AGMARKNET fetch failed (%s); falling back to local dataset", exc)
        return None


def get_market_prices(
    db: Session,
    crop: Optional[str] = None,
    state: Optional[str] = None,
    market_id: Optional[int] = None,
    user_lat: Optional[float] = None,
    user_lon: Optional[float] = None,
) -> Dict[str, Any]:
    """Return latest market prices with per-kg & per-qtl metrics, trend deltas, and explicit source status."""
    canonical_crop = normalize_crop_name(crop) if crop else None

    import os
    active_ogd_key = (os.getenv("DATA_GOV_IN_API_KEY") or DATA_GOV_IN_API_KEY or "").strip()
    active_enam_url = (os.getenv("ENAM_API_URL") or ENAM_API_URL or "").strip()
    active_enam_key = (os.getenv("ENAM_API_KEY") or ENAM_API_KEY or "").strip()

    # 1. Attempt live AGMARKNET/OGD API if key configured and no specific local market_id requested
    if active_ogd_key and not market_id:
        live_rows = _fetch_live_ogd_agmarknet(crop=canonical_crop, state=state)
        if live_rows:
            return {
                "is_demo": False,
                "source": "Open Government Data India (AGMARKNET Live API)",
                "last_updated": datetime.now(timezone.utc).isoformat(),
                "count": len(live_rows),
                "prices": live_rows,
            }

    # 2. Query local SQLite MarketPrice records (explicitly marked DEMO DATA when is_demo=True)
    latest_date_row = db.query(MarketPrice.price_date).order_by(desc(MarketPrice.price_date)).first()
    latest_date = latest_date_row[0] if latest_date_row else None

    query = db.query(MarketPrice, Market).join(Market, MarketPrice.market_id == Market.id)
    if latest_date:
        query = query.filter(MarketPrice.price_date == latest_date)
    if canonical_crop:
        like_term = f"%{canonical_crop.lower()}%"
        raw_like = f"%{(crop or '').strip().lower()}%"
        query = query.filter(
            (MarketPrice.crop_name.ilike(like_term))
            | (MarketPrice.regional_names.ilike(raw_like))
        )
    if state:
        query = query.filter(Market.state.ilike(f"%{state.strip()}%"))
    if market_id:
        query = query.filter(Market.id == market_id)

    rows = query.all()

    # Fetch previous day prices for trend delta calculation
    prev_map: Dict[tuple, float] = {}
    if latest_date:
        prev_date_row = (
            db.query(MarketPrice.price_date)
            .filter(MarketPrice.price_date < latest_date)
            .order_by(desc(MarketPrice.price_date))
            .first()
        )
        if prev_date_row:
            prev_rows = db.query(MarketPrice).filter(MarketPrice.price_date == prev_date_row[0]).all()
            for pr in prev_rows:
                prev_map[(pr.market_id, pr.crop_name)] = pr.modal_price_qtl

    results = []
    for mp, mkt in rows:
        prev_modal = prev_map.get((mp.market_id, mp.crop_name))
        change_qtl = round(mp.modal_price_qtl - prev_modal, 2) if prev_modal else 0.0
        change_pct = round((change_qtl / prev_modal) * 100.0, 2) if prev_modal else 0.0
        distance = (
            haversine_km(user_lat, user_lon, mkt.latitude, mkt.longitude)
            if user_lat is not None and user_lon is not None
            else None
        )
        results.append({
            "id": mp.id,
            "market_id": mkt.id,
            "market_name": mkt.name,
            "district": mkt.district,
            "state": mkt.state,
            "location": mkt.location_label,
            "latitude": mkt.latitude,
            "longitude": mkt.longitude,
            "distance_km": distance,
            "crop_name": mp.crop_name,
            "regional_names": mp.regional_names,
            "variety": mp.variety,
            "min_price_qtl": mp.min_price_qtl,
            "max_price_qtl": mp.max_price_qtl,
            "modal_price_qtl": mp.modal_price_qtl,
            "min_price_kg": round(mp.min_price_qtl / 100.0, 2),
            "max_price_kg": round(mp.max_price_qtl / 100.0, 2),
            "modal_price_kg": round(mp.modal_price_qtl / 100.0, 2),
            "arrivals_qtl": mp.arrivals_qtl,
            "change_qtl": change_qtl,
            "change_pct": change_pct,
            "trend_direction": "up" if change_qtl > 5 else ("down" if change_qtl < -5 else "stable"),
            "price_date": mp.price_date,
            "updated_at": mp.updated_at.isoformat() if mp.updated_at else datetime.now(timezone.utc).isoformat(),
            "source": mp.source,
            "is_demo": mp.is_demo,
            "commission_percent": mkt.commission_percent,
            "unloading_fee_per_qtl": mkt.unloading_fee_per_qtl,
            "packaging_fee_per_qtl": mkt.packaging_fee_per_qtl,
        })

    # Sort by highest modal price or nearest if distance available
    results.sort(key=lambda item: (-item["modal_price_qtl"], item["distance_km"] or 9999))

    return {
        "is_demo": True if not active_ogd_key else all(r["is_demo"] for r in results),
        "source": (
            "DEMO DATA (AGMARKNET / e-NAM Sample Schema — configure DATA_GOV_IN_API_KEY or ENAM_API_URL in .env for live feed)"
            if not active_ogd_key
            else "Local Cache / Demo Fallback"
        ),
        "api_integration_status": {
            "agmarknet_ogd_configured": bool(active_ogd_key),
            "enam_configured": bool(active_enam_url and active_enam_key),
        },
        "last_updated": results[0]["updated_at"] if results else datetime.now(timezone.utc).isoformat(),
        "count": len(results),
        "prices": results,
    }


def get_price_trends(
    db: Session,
    crop: str,
    market_id: Optional[int] = None,
    period: str = "daily",
) -> Dict[str, Any]:
    """Return historical daily, weekly, or monthly price trend series for a crop."""
    canonical = normalize_crop_name(crop) or crop
    query = db.query(MarketPrice, Market).join(Market, MarketPrice.market_id == Market.id).filter(
        MarketPrice.crop_name.ilike(f"%{canonical}%")
    )
    if market_id:
        query = query.filter(Market.id == market_id)

    rows = query.order_by(MarketPrice.price_date.asc()).all()
    if not rows:
        return {
            "crop": canonical,
            "period": period,
            "is_demo": True,
            "source": "DEMO DATA",
            "series": [],
            "trend_summary": "insufficient_data",
        }

    # Group by date across markets (or single market)
    by_date: Dict[str, List[MarketPrice]] = {}
    for mp, _mkt in rows:
        by_date.setdefault(mp.price_date, []).append(mp)

    daily_series = []
    for d in sorted(by_date.keys()):
        items = by_date[d]
        avg_min = round(sum(i.min_price_qtl for i in items) / len(items), 2)
        avg_max = round(sum(i.max_price_qtl for i in items) / len(items), 2)
        avg_modal = round(sum(i.modal_price_qtl for i in items) / len(items), 2)
        daily_series.append({
            "label": d,
            "min_price_qtl": avg_min,
            "max_price_qtl": avg_max,
            "modal_price_qtl": avg_modal,
            "modal_price_kg": round(avg_modal / 100.0, 2),
        })

    if period == "weekly" and len(daily_series) >= 2:
        mid = len(daily_series) // 2
        w1 = daily_series[:mid]
        w2 = daily_series[mid:]
        series = [
            {
                "label": f"Week 1 ({w1[0]['label']}..{w1[-1]['label']})",
                "min_price_qtl": round(sum(x["min_price_qtl"] for x in w1) / len(w1), 2),
                "max_price_qtl": round(sum(x["max_price_qtl"] for x in w1) / len(w1), 2),
                "modal_price_qtl": round(sum(x["modal_price_qtl"] for x in w1) / len(w1), 2),
                "modal_price_kg": round(sum(x["modal_price_kg"] for x in w1) / len(w1), 2),
            },
            {
                "label": f"Week 2 ({w2[0]['label']}..{w2[-1]['label']})",
                "min_price_qtl": round(sum(x["min_price_qtl"] for x in w2) / len(w2), 2),
                "max_price_qtl": round(sum(x["max_price_qtl"] for x in w2) / len(w2), 2),
                "modal_price_qtl": round(sum(x["modal_price_qtl"] for x in w2) / len(w2), 2),
                "modal_price_kg": round(sum(x["modal_price_kg"] for x in w2) / len(w2), 2),
            },
        ]
    elif period == "monthly":
        by_month: Dict[str, List[Dict[str, Any]]] = {}
        for pt in daily_series:
            by_month.setdefault(pt["label"][:7], []).append(pt)
        series = [
            {
                "label": m,
                "min_price_qtl": round(sum(x["min_price_qtl"] for x in pts) / len(pts), 2),
                "max_price_qtl": round(sum(x["max_price_qtl"] for x in pts) / len(pts), 2),
                "modal_price_qtl": round(sum(x["modal_price_qtl"] for x in pts) / len(pts), 2),
                "modal_price_kg": round(sum(x["modal_price_kg"] for x in pts) / len(pts), 2),
            }
            for m, pts in sorted(by_month.items())
        ]
    else:
        series = daily_series

    trend_summary = "insufficient_data"
    if len(daily_series) >= 3:
        first = daily_series[0]["modal_price_qtl"]
        last = daily_series[-1]["modal_price_qtl"]
        pct = ((last - first) / first) * 100 if first else 0
        if pct > 1.5:
            trend_summary = "rising"
        elif pct < -1.5:
            trend_summary = "falling"
        else:
            trend_summary = "stable"

    return {
        "crop": canonical,
        "period": period,
        "is_demo": True,
        "source": "DEMO DATA (14-Day Sample Mandi History)",
        "series": series,
        "trend_summary": trend_summary,
    }
