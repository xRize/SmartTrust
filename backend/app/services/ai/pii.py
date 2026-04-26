import re

# Regex for common PII patterns
EMAIL_PATTERN = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
# Simple credit card pattern (13-16 digits with optional spaces/hyphens)
CC_PATTERN = r'\b(?:\d[ -]*?){13,16}\b'
# Very simple phone number pattern
PHONE_PATTERN = r'\b(?:\+?\d{1,3}[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}\b'

def strip_pii(text: str) -> str:
    """Strips common PII from the text using regex."""
    if not text:
        return text
        
    text = re.sub(EMAIL_PATTERN, '[EMAIL]', text)
    text = re.sub(CC_PATTERN, '[CREDIT_CARD]', text)
    text = re.sub(PHONE_PATTERN, '[PHONE]', text)
    
    return text
