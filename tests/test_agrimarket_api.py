"""Comprehensive API & service tests for Kisan Vigyaan + AgriMarket."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Use isolated temp SQLite database for test runs
_TEST_DB = Path(tempfile.gettempdir()) / "kisan_market_test.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"

from backend.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    if _TEST_DB.exists():
        try:
            _TEST_DB.unlink()
        except OSError:
            pass


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"identifier": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_and_seeded_prices(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"

    # Regional Tamil search "thakkali" resolves to Tomato
    prices_resp = client.get("/api/market-prices", params={"crop": "thakkali"})
    assert prices_resp.status_code == 200
    data = prices_resp.json()
    assert data["is_demo"] is True
    assert data["count"] >= 4
    assert all(p["crop_name"] == "Tomato" for p in data["prices"])
    assert "modal_price_kg" in data["prices"][0]

    trends_resp = client.get("/api/market-prices/trends", params={"crop": "Tomato", "period": "daily"})
    assert trends_resp.status_code == 200
    assert len(trends_resp.json()["series"]) >= 7


def test_net_profit_recommendation_engine(client: TestClient):
    resp = client.post(
        "/api/profit/recommend",
        json={
            "crop_name": "Tomato",
            "quantity_kg": 500,
            "origin_location": "Sangli, Maharashtra",
            "transport_cost_per_km": 22,
            "loading_unloading_cost": 200,
            "packaging_cost": 250,
            "spoilage_loss_percent": 2.0,
        },
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["best_market"] is not None
    recs = payload["recommendations"]
    assert len(recs) >= 4
    # Verify sorted descending by estimated_net_profit
    profits = [r["estimated_net_profit"] for r in recs]
    assert profits == sorted(profits, reverse=True)
    best = payload["best_market"]
    assert best["gross_revenue"] - best["expenses"]["total_expenses"] == pytest.approx(best["estimated_net_profit"], abs=0.05)


def test_rbac_listing_confirmation_and_reverse_auction(client: TestClient):
    farmer_token = _login(client, "ramesh_patil", "kisan123")
    buyer_token = _login(client, "suresh_buyer", "buyer123")

    # Buyer cannot create crop listing
    forbidden = client.post(
        "/api/listings",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={
            "crop_name": "Tomato",
            "variety": "Hybrid",
            "quantity_kg": 400,
            "expected_price_per_kg": 25,
            "harvest_date": "2026-12-01",
            "location": "Pune",
            "confirmed": True,
        },
    )
    assert forbidden.status_code == 403

    # Farmer cannot publish without confirmed=True
    unconfirmed = client.post(
        "/api/listings",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_name": "Tomato",
            "variety": "Hybrid",
            "quantity_kg": 400,
            "expected_price_per_kg": 25,
            "harvest_date": "2026-12-01",
            "location": "Sangli",
            "confirmed": False,
        },
    )
    assert unconfirmed.status_code == 400

    # Farmer creates confirmed auction listing
    created = client.post(
        "/api/listings",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_name": "Tomato",
            "variety": "Vaishali",
            "quantity_kg": 500,
            "expected_price_per_kg": 26,
            "harvest_date": "2026-12-01",
            "location": "Sangli, Maharashtra",
            "is_auction": True,
            "confirmed": True,
        },
    )
    assert created.status_code == 201
    listing_id = created.json()["id"]

    # Buyer places competitive bid
    bid_resp = client.post(
        f"/api/listings/{listing_id}/bids",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"offer_price_per_kg": 29.0, "quantity_kg": 500, "message": "Immediate pickup"},
    )
    assert bid_resp.status_code == 201
    bid_id = bid_resp.json()["id"]

    # Accepting without confirmation fails
    no_confirm_bid = client.post(
        f"/api/bids/{bid_id}/decision",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"action": "accept", "confirmed": False},
    )
    assert no_confirm_bid.status_code == 400

    # Accepting with confirmation creates order & marks listing sold
    accept_resp = client.post(
        f"/api/bids/{bid_id}/decision",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"action": "accept", "confirmed": True},
    )
    assert accept_resp.status_code == 200
    assert accept_resp.json()["status"] == "accepted"
    assert accept_resp.json()["order_number"].startswith("KM-")


def test_collective_selling_and_inventory_order(client: TestClient):
    farmer_token = _login(client, "ramesh_patil", "kisan123")

    # Create collective pool & join
    coll = client.post(
        "/api/collectives",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "title": "Sangli Onion Collective",
            "crop_name": "Onion",
            "variety": "Red Garwa",
            "target_quantity_kg": 1000,
            "initial_quantity_kg": 400,
            "asking_price_per_kg": 26,
            "location": "Sangli, Maharashtra",
        },
    )
    assert coll.status_code == 201
    cid = coll.json()["id"]

    joined = client.post(
        f"/api/collectives/{cid}/join",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"quantity_kg": 600, "quality_grade": "Grade A"},
    )
    assert joined.status_code == 200
    assert joined.json()["total_quantity_kg"] == 1000
    assert joined.json()["status"] == "ready"

    # Agri-Input Inventory checkout
    inv = client.get("/api/inventory")
    assert inv.status_code == 200
    prod_id = inv.json()[0]["id"]

    order = client.post(
        "/api/orders",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "order_type": "agri_input",
            "items": [{"product_id": prod_id, "quantity": 2}],
            "shipping_address": "Kupwad Shivar, Sangli",
            "payment_method": "upi",
        },
    )
    assert order.status_code == 201
    assert order.json()["payment"]["status"] == "paid"
    assert order.json()["delivery"]["tracking_number"].startswith("TRK-")


def test_kisan_voice_multilingual_actions(client: TestClient):
    farmer_token = _login(client, "murugan_tn", "kisan123")
    headers = {"Authorization": f"Bearer {farmer_token}"}

    # 1. Tamil-English price query
    r1 = client.post("/api/voice/command", headers=headers, json={"transcript": "Enakku tomato vilai sollu", "language": "ta"})
    assert r1.status_code == 200
    assert r1.json()["action"] == "get_market_prices"
    assert r1.json()["target_page"] == "prices"
    assert r1.json()["detected_language"] == "ta"

    # 2. Tamil-English crop registration slot filling (must require confirmation, never auto-publish)
    r2 = client.post("/api/voice/command", headers=headers, json={"transcript": "En kitta 500 kilo tomato irukku. Sell pannanum.", "language": "ta"})
    assert r2.status_code == 200
    assert r2.json()["action"] == "create_crop_listing"
    assert r2.json()["requires_confirmation"] is True
    assert r2.json()["data"]["prefill"]["crop_name"] == "Tomato"
    assert r2.json()["data"]["prefill"]["quantity_kg"] == 500.0

    # 3. Net profit question
    r3 = client.post("/api/voice/command", headers=headers, json={"transcript": "Enakku entha market la adhiga profit kidaikkum?", "language": "ta"})
    assert r3.status_code == 200
    assert r3.json()["action"] == "get_net_profit_recommendation"
    assert r3.json()["target_page"] == "profit"
    assert r3.json()["data"]["best_market"] is not None

    # 4. Unclear speech -> clarify
    r4 = client.post("/api/voice/command", headers=headers, json={"transcript": "...", "language": "ta"})
    assert r4.status_code == 200
    assert r4.json()["action"] == "clarify"
    assert r4.json()["execution_status"] == "needs_clarification"

    # 5. History logged
    hist = client.get("/api/voice/history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) >= 4
