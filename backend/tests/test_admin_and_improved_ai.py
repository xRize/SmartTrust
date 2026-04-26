import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.db.models.subscription import Subscription
from app.services.scan.pipeline import ScanPipeline
from app.services.cache import InMemoryLRUCache
from app.services.ai.base import AIVerdict
from app.main import app

@pytest.mark.asyncio
async def test_admin_list_and_upgrade(client, db_engine):
    # 1. Signup a normal user
    user_resp = await client.post("/auth/signup", json={
        "email": "normal@user.com",
        "password": "password123"
    })
    assert user_resp.status_code == 201
    user_id = user_resp.json()["access_token"].split(".")[0] # Just a placeholder, we'll get it from DB
    
    # 2. Get user from DB to have real ID
    from sqlalchemy.ext.asyncio import async_sessionmaker
    TestSession = async_sessionmaker(db_engine, expire_on_commit=False)
    async with TestSession() as db:
        user = (await db.execute(select(User).where(User.email == "normal@user.com"))).scalar_one()
        user_id = user.id
        
        # 3. Signup an admin user (by providing org_name in this app)
        admin_resp = await client.post("/auth/signup", json={
            "email": "admin@user.com",
            "password": "password123",
            "org_name": "AdminOrg"
        })
        assert admin_resp.status_code == 201
        admin_token = admin_resp.json()["access_token"]
        
    # 4. List users as admin
    resp = await client.get("/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    users = resp.json()
    assert any(u["email"] == "normal@user.com" for u in users)
    
    # 5. Upgrade user as admin
    resp = await client.post(f"/admin/users/{user_id}/upgrade?tier=premium", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"
    
    # 6. Verify upgrade in DB
    async with TestSession() as db:
        sub = (await db.execute(select(Subscription).where(Subscription.user_id == user_id))).scalar_one()
        assert sub.tier == "premium"

@pytest.mark.asyncio
@patch("app.services.scan.pipeline.MockBillingProvider")
@patch("app.services.scan.pipeline.GoogleSafeBrowsingProvider")
@patch("app.services.scan.pipeline.VirusTotalProvider")
@patch("app.services.scan.pipeline.OllamaProvider")
@patch("app.services.scan.pipeline.run_heuristics")
async def test_premium_ai_report_even_if_dangerous(MockHeuristics, MockOllama, MockVT, MockGSB, MockBilling):
    # Setup mocks
    billing_mock = MockBilling.return_value
    billing_mock.get_user_tier = AsyncMock(return_value="premium")
    
    # Heuristics says SAFE
    MockHeuristics.return_value = MagicMock(verdict="SAFE", score=0, reasons=[], expanded_url="http://dangerous.com")
    
    # Intel says DANGEROUS
    gsb_mock = MockGSB.return_value
    gsb_mock.check_url = AsyncMock(return_value=MagicMock(source="gsb", code="malware", message_i18n_key="m", severity="danger", verdict="DANGEROUS"))
    vt_mock = MockVT.return_value
    vt_mock.check_url = AsyncMock(return_value=None)
    
    # AI should still be called because it's premium
    ai_mock = MockOllama.return_value
    ai_mock.classify = AsyncMock(return_value=AIVerdict(
        verdict="DANGEROUS", 
        confidence=1.0, 
        rationale="AI confirm malware",
        brief_report="AI report for dangerous link"
    ))
    
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    
    url = "http://dangerous.com"
    response = await pipeline.scan_url(url, user_id="user123", mode_override="local", wait_for_ai=True)
    
    assert response.verdict == "DANGEROUS"
    # Verify AI was called despite GSB saying DANGEROUS
    ai_mock.classify.assert_called_once()
    assert response.ai_report.report_text == "AI report for dangerous link"

def test_parse_ai_json():
    from app.services.ai.base import parse_ai_json
    
    # Test cases
    cases = [
        ('{"verdict": "SAFE"}', {"verdict": "SAFE"}),
        ('Here is the json: {"verdict": "SAFE"}', {"verdict": "SAFE"}),
        ('```json\n{"verdict": "SAFE"}\n```', {"verdict": "SAFE"}),
        ('Some text before\n```\n{"verdict": "SAFE"}\n```\nSome text after', {"verdict": "SAFE"}),
    ]
    
    for input_str, expected in cases:
        assert parse_ai_json(input_str) == expected

@pytest.mark.asyncio
async def test_admin_users_ui_html(client):
    # Request with Accept: text/html
    response = await client.get("/admin/users", headers={"Accept": "text/html"})
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "<title>SmartTrust Admin - Users</title>" in response.text
    assert "User Management" in response.text

@pytest.mark.asyncio
async def test_admin_users_api_json(client):
    # Request without Accept: text/html (default to JSON)
    response = await client.get("/admin/users")
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]
    assert isinstance(response.json(), list)
