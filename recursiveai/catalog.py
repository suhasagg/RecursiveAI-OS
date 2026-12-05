"""Fixed synthetic support classification task; no executable user input."""
import hashlib
import json
import re

LABELS = ("billing", "access", "delivery", "other")
VARIANTS = ("baseline", "normalized", "expanded")
KEYWORDS = {
    "billing": {"invoice", "payment", "refund"},
    "access": {"password", "login", "account"},
    "delivery": {"shipment", "tracking", "parcel"},
}
EXTRA = {
    "billing": {"charge", "receipt", "charged"},
    "access": {"signin", "locked", "credentials"},
    "delivery": {"package", "courier", "dispatch"},
}
# Public, synthetic integration fixture, not a held-out research benchmark.
FIXTURE = (
    ("invoice missing", "billing"), ("payment failed", "billing"),
    ("REFUND requested", "billing"), ("invoice?", "billing"),
    ("password forgotten", "access"), ("login failed", "access"),
    ("ACCOUNT locked", "access"), ("password!", "access"),
    ("shipment delayed", "delivery"), ("tracking unavailable", "delivery"),
    ("PARCEL missing", "delivery"), ("tracking?", "delivery"),
    ("thank you", "other"), ("hello team", "other"),
    ("general question", "other"), ("feedback received", "other"),
    ("charge disputed", "billing"), ("credentials expired", "access"),
    ("courier delayed", "delivery"), ("good morning", "other"),
)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def classify(text, variant):
    if variant not in VARIANTS:
        raise ValueError("unknown variant")
    tokens = text.split() if variant == "baseline" else re.findall(r"[a-z]+", text.lower())
    words = {label: keys | EXTRA[label] if variant == "expanded" else keys
             for label, keys in KEYWORDS.items()}
    scores = {label: sum(token in keys for token in tokens) for label, keys in words.items()}
    best = max(scores, key=scores.get)
    return (best if scores[best] else "other"), len(tokens) * len(words)
