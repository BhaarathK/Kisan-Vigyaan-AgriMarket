"""Intelligent Net Profit & Smart Market Recommendation Engine."""

from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.schemas import ProfitComparisonRequest
from backend.services.market_price_service import (
    get_market_prices,
    get_price_trends,
    normalize_crop_name,
)

# Common Indian origin coordinate presets when farmer selects city/district text
ORIGIN_PRESETS = {
    "sangli": (16.8524, 74.5815),
    "kolhapur": (16.7050, 74.2433),
    "pune": (18.5204, 73.8567),
    "nashik": (19.9975, 73.7898),
    "coimbatore": (11.0168, 76.9558),
    "pollachi": (10.6609, 77.0048),
    "erode": (11.3410, 77.7172),
    "chennai": (13.0827, 80.2707),
    "dindigul": (10.3624, 77.9695),
}


def resolve_origin_coords(origin_location: Optional[str], lat: Optional[float], lon: Optional[float]) -> tuple[float, float]:
    if origin_location:
        low = origin_location.lower()
        for key, coords in ORIGIN_PRESETS.items():
            if key in low:
                return coords
    return (lat if lat is not None else 16.8524, lon if lon is not None else 74.5815)


def compare_market_net_profit(db: Session, req: ProfitComparisonRequest) -> Dict[str, Any]:
    """
    Compare all available markets for a crop by ESTIMATED NET PROFIT rather than raw selling price.

    Formulas:
      Saleable Quantity = quantity_kg * (1 - spoilage_loss_percent / 100)
      Gross Revenue = selling_price_per_kg * Saleable Quantity
      Total Expenses = Transport + Loading/Unloading + Packaging + Market Commission + Other Expenses
      Estimated Net Profit = Gross Revenue - Total Expenses
    """
    canonical_crop = normalize_crop_name(req.crop_name) or req.crop_name
    origin_lat, origin_lon = resolve_origin_coords(req.origin_location, req.origin_lat, req.origin_lon)

    price_bundle = get_market_prices(
        db=db,
        crop=canonical_crop,
        user_lat=origin_lat,
        user_lon=origin_lon,
    )
    markets = price_bundle["prices"]

    if not markets:
        return {
            "crop_name": canonical_crop,
            "quantity_kg": req.quantity_kg,
            "origin_location": req.origin_location,
            "is_demo": True,
            "disclaimer": "No matching markets found for this crop. Try Tomato, Onion, Rice, Wheat, Cotton, Groundnut, or Coconut.",
            "recommendations": [],
            "best_market": None,
            "trend_indicator": "insufficient_data",
        }

    saleable_qty_kg = round(req.quantity_kg * (1.0 - (req.spoilage_loss_percent / 100.0)), 2)
    quintals = req.quantity_kg / 100.0

    # Get historical trend indicator (honest check: only if >= 3 data points)
    trend_data = get_price_trends(db, crop=canonical_crop, period="daily")
    trend_indicator = trend_data.get("trend_summary", "insufficient_data")

    comparisons: List[Dict[str, Any]] = []
    highest_selling_price = max(m["modal_price_kg"] for m in markets)

    for m in markets:
        selling_price_kg = req.custom_selling_price_per_kg or m["modal_price_kg"]
        distance_km = m["distance_km"] if m["distance_km"] is not None else 35.0
        # Round-trip / payload transport cost calculation
        transport_cost = round(distance_km * req.transport_cost_per_km, 2)
        loading_cost = round(req.loading_unloading_cost if req.loading_unloading_cost > 0 else m["unloading_fee_per_qtl"] * quintals, 2)
        packaging_cost = round(req.packaging_cost if req.packaging_cost > 0 else m["packaging_fee_per_qtl"] * quintals, 2)
        comm_pct = req.commission_percent if req.commission_percent is not None else m["commission_percent"]

        gross_revenue = round(selling_price_kg * saleable_qty_kg, 2)
        commission_cost = round(gross_revenue * (comm_pct / 100.0), 2)
        other_cost = round(req.other_expenses, 2)
        total_expenses = round(transport_cost + loading_cost + packaging_cost + commission_cost + other_cost, 2)
        estimated_net_profit = round(gross_revenue - total_expenses, 2)
        spoilage_loss_value = round((req.quantity_kg - saleable_qty_kg) * selling_price_kg, 2)

        comparisons.append({
            "market_id": m["market_id"],
            "market_name": m["market_name"],
            "location": m["location"],
            "distance_km": distance_km,
            "selling_price_per_kg": selling_price_kg,
            "selling_price_per_qtl": round(selling_price_kg * 100.0, 2),
            "is_highest_selling_price": selling_price_kg >= highest_selling_price,
            "saleable_quantity_kg": saleable_qty_kg,
            "spoilage_loss_kg": round(req.quantity_kg - saleable_qty_kg, 2),
            "spoilage_loss_value": spoilage_loss_value,
            "gross_revenue": gross_revenue,
            "expenses": {
                "transportation": transport_cost,
                "loading_unloading": loading_cost,
                "packaging": packaging_cost,
                "commission": commission_cost,
                "commission_percent": comm_pct,
                "other": other_cost,
                "total_expenses": total_expenses,
            },
            "estimated_net_profit": estimated_net_profit,
            "net_profit_per_kg": round(estimated_net_profit / req.quantity_kg, 2),
            "trend_indicator": trend_indicator,
            "is_demo": m.get("is_demo", True),
            "source": m.get("source", "DEMO DATA"),
            "recommended": False,
            "explanation": "",
        })

    # Rank strictly by Estimated Net Profit descending
    comparisons.sort(key=lambda x: -x["estimated_net_profit"])

    best = comparisons[0]
    best["recommended"] = True

    highest_price_market = max(comparisons, key=lambda x: x["selling_price_per_kg"])
    if highest_price_market["market_id"] != best["market_id"]:
        profit_diff = round(best["estimated_net_profit"] - highest_price_market["estimated_net_profit"], 2)
        best["explanation"] = (
            f"Recommended: {best['market_name']} yields the highest estimated net profit of "
            f"₹{best['estimated_net_profit']:,.0f} (₹{profit_diff:,.0f} more than {highest_price_market['market_name']}, "
            f"which has a higher raw rate of ₹{highest_price_market['selling_price_per_kg']}/kg but costs ₹{highest_price_market['expenses']['total_expenses']:,.0f} in transport/mandi expenses over {highest_price_market['distance_km']} km)."
        )
    else:
        second = comparisons[1] if len(comparisons) > 1 else None
        extra_note = (
            f" That is ₹{best['estimated_net_profit'] - second['estimated_net_profit']:,.0f} more net profit than {second['market_name']}."
            if second
            else ""
        )
        best["explanation"] = (
            f"Recommended: {best['market_name']} combines strong price (₹{best['selling_price_per_kg']}/kg) with manageable "
            f"expenses (₹{best['expenses']['total_expenses']:,.0f} over {best['distance_km']} km) for an estimated net profit of "
            f"₹{best['estimated_net_profit']:,.0f}.{extra_note}"
        )

    for idx, comp in enumerate(comparisons):
        if idx > 0:
            diff = round(best["estimated_net_profit"] - comp["estimated_net_profit"], 2)
            comp["explanation"] = (
                f"Estimated ₹{diff:,.0f} lower net profit than {best['market_name']} "
                f"(Total expenses: ₹{comp['expenses']['total_expenses']:,.0f} over {comp['distance_km']} km)."
            )

    return {
        "crop_name": canonical_crop,
        "quantity_kg": req.quantity_kg,
        "saleable_quantity_kg": saleable_qty_kg,
        "origin_location": req.origin_location,
        "is_demo": price_bundle.get("is_demo", True),
        "source": price_bundle.get("source", "DEMO DATA"),
        "trend_indicator": trend_indicator,
        "disclaimer": (
            "Estimated costs, spoilage, and mandi prices are indicative projections for planning only and are NOT guaranteed values. "
            "Verify live mandi arrivals and transport quotes before dispatch."
        ),
        "best_market": best,
        "recommendations": comparisons,
    }
