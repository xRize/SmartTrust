import idna

def is_homoglyph(domain: str) -> bool:
    """
    Checks if a domain contains homoglyphs by checking if it's a Punycode domain
    or if its IDNA decoding results in suspicious characters.
    """
    if domain.lower().startswith("xn--"):
        return True
    
    try:
        # If it can be encoded to idna and it's different from the original, 
        # it might contain non-ascii characters that are homoglyphs.
        decoded = domain.encode('ascii').decode('idna')
        if decoded != domain:
            return True
    except (UnicodeEncodeError, UnicodeDecodeError, idna.IDNAError):
        # If it's not pure ascii, it's already a candidate for homoglyph detection
        # in our context (simplification for MVP)
        return True
        
    return False

def get_unicode_domain(domain: str) -> str:
    """Returns the unicode representation of a Punycode domain."""
    try:
        return domain.encode('ascii').decode('idna')
    except Exception:
        return domain
