import httpx
from typing import Optional, Set

KNOWN_SHORTENERS: Set[str] = {
    "bit.ly",
    "t.co",
    "tinyurl.com",
    "rebrand.ly",
    "is.gd",
    "buff.ly",
    "goo.gl",
    "ow.ly",
    "shorte.st",
    "cutt.ly",
}

async def expand_url(url: str, timeout: float = 2.0) -> Optional[str]:
    """
    Follows redirects for known URL shorteners to find the final destination.
    Returns the final URL if it was a shortener, otherwise None.
    """
    try:
        domain = url.split("//")[-1].split("/")[0].lower()
        if domain not in KNOWN_SHORTENERS:
            return None
            
        async with httpx.AsyncClient() as client:
            response = await client.head(url, follow_redirects=True, timeout=timeout)
            if str(response.url) != url:
                return str(response.url)
    except Exception:
        pass
        
    return None
