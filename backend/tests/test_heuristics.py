import pytest
from app.services.heuristics.tlds import is_suspicious_tld
from app.services.heuristics.typosquat import check_typosquatting
from app.services.heuristics.homoglyph import is_homoglyph
from app.services.heuristics.engine import run_heuristics

def test_suspicious_tld():
    assert is_suspicious_tld("example.zip") is True
    assert is_suspicious_tld("example.mov") is True
    assert is_suspicious_tld("example.com") is False
    assert is_suspicious_tld("google.com") is False

def test_typosquatting():
    assert check_typosquatting("rnicrosoft.com") == "microsoft.com"
    assert check_typosquatting("g00gle.com") == "google.com"
    assert check_typosquatting("google.com") is None
    assert check_typosquatting("example.com") is None

def test_homoglyph():
    # Punycode for apple.com (with a cyrillic 'a')
    assert is_homoglyph("xn--pple-43d.com") is True
    assert is_homoglyph("apple.com") is False

@pytest.mark.asyncio
async def test_run_heuristics_safe():
    result = await run_heuristics("https://google.com")
    assert result.verdict == "SAFE"
    assert result.score == 0
    assert len(result.reasons) == 0

@pytest.mark.asyncio
async def test_run_heuristics_suspicious_tld():
    result = await run_heuristics("https://login.zip")
    assert result.verdict == "SUSPICIOUS"
    assert any(r.code == "suspicious_tld" for r in result.reasons)

@pytest.mark.asyncio
async def test_run_heuristics_typosquat():
    result = await run_heuristics("https://rnicrosoft.com")
    assert result.verdict == "SUSPICIOUS"
    assert any(r.code == "typosquatting" for r in result.reasons)
