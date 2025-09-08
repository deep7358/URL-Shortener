import random, string
from urllib.parse import urlparse
import uuid

CHARS = string.ascii_letters + string.digits

def generate_shortcode(length=6):
    return ''.join(random.choices(CHARS, k=length))

def is_valid_custom_shortcode(s: str) -> bool:
    return s.isalnum() and 3 <= len(s) <= 64

def normalize_url(url: str):
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url
        parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return url


def log(stack: str, level: str, package: str, message: str):
    # Placeholder helper to mirror required interface; in real usage this would
    # call an external service. Here we just return a generated id.
    return {
        "logID": str(uuid.uuid4()),
        "message": "log created successfully"
    }
