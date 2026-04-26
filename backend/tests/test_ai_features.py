import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.services.scan.pipeline import ScanPipeline
from app.services.cache import InMemoryLRUCache
from app.services.ai.base import AIVerdict
from app.db.models.scan import AIReport
from app.main import app

@pytest.mark.asyncio
@patch("app.services.scan.pipeline.MockBillingProvider")
@patch("app.services.scan.pipeline.OllamaProvider")
async def test_ai_report_generation(MockOllama, MockBilling):
    # Premium tier SHOULD run Tier 3 and generate AI report
    billing_mock = MockBilling.return_value
    billing_mock.get_user_tier = AsyncMock(return_value="premium")
    
    ai_mock = MockOllama.return_value
    ai_mock.classify = AsyncMock(return_value=AIVerdict(
        verdict="SUSPICIOUS", 
        confidence=0.8, 
        rationale="Suspicious patterns detected",
        relevancy=0.9,
        validity=0.4,
        heuristics_score=0.7,
        brief_report="This page looks like a phishing attempt because it mimics a login page."
    ))
    
    db = MagicMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=lambda: None))
    db.add = MagicMock()
    db.commit = AsyncMock()
    cache = InMemoryLRUCache()
    pipeline = ScanPipeline(cache, db)
    
    url = "https://example.com/login-phish"
    response = await pipeline.scan_url(url, user_id="user123", mode_override="local", wait_for_ai=True)
    
    assert response.verdict == "SUSPICIOUS"
    assert response.ai_report is not None
    assert response.ai_report.report_text == "This page looks like a phishing attempt because it mimics a login page."
    
    # Check if AIReport was added to DB
    ai_report_added = False
    for call in db.add.call_args_list:
        obj = call.args[0]
        if isinstance(obj, AIReport):
            ai_report_added = True
            assert obj.report_text == "This page looks like a phishing attempt because it mimics a login page."
    
    assert ai_report_added

@pytest.mark.asyncio
async def test_get_ai_reports_endpoint(client, db_engine):
    TestSession = async_sessionmaker(db_engine, expire_on_commit=False)
    async with TestSession() as db:
        # Add some dummy reports
        report1 = AIReport(
            scan_id="scan1",
            url="https://test1.com",
            report_text="Report 1",
            relevancy_score=0.1,
            validity_score=0.2,
            heuristics_score=0.3
        )
        db.add(report1)
        await db.commit()

    response = await client.get("/ai-report/")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["report_text"] == "Report 1"
