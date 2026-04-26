from Levenshtein import distance

# A list of high-value brands that are common targets for typosquatting.
BRAND_DOMAINS = [
    "google.com",
    "microsoft.com",
    "apple.com",
    "amazon.com",
    "facebook.com",
    "netflix.com",
    "paypal.com",
    "yahoo.com",
    "twitter.com",
    "instagram.com",
    "linkedin.com",
    "dropbox.com",
    "github.com",
    "bitbucket.org",
    "gitlab.com",
    "adobe.com",
    "salesforce.com",
    "oracle.com",
    "ibm.com",
    "intel.com",
    "cisco.com",
    "chase.com",
    "bankofamerica.com",
    "wellsfargo.com",
    "citibank.com",
    "hsbc.com",
    "outlook.com",
    "gmail.com",
    "proton.me",
    "binance.com",
    "coinbase.com",
]

def check_typosquatting(domain: str, threshold: int = 2) -> str | None:
    """
    Checks if a domain is a potential typosquatted version of a known brand.
    Returns the original brand domain if it's a suspicious match, otherwise None.
    """
    domain = domain.lower()
    
    # If it's already in the brand list, it's not typosquatting (it's the real thing)
    if domain in BRAND_DOMAINS:
        return None
        
    for brand in BRAND_DOMAINS:
        # We only check domains with similar lengths to optimize
        if abs(len(domain) - len(brand)) > threshold:
            continue
            
        d = distance(domain, brand)
        if 0 < d <= threshold:
            # Additional check: if they have different TLDs but same name, 
            # might still be suspicious but distance handles it if they are close.
            return brand
            
    return None
