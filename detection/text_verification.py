"""
Text-content verification.

Works on the raw OCR'd text of the certificate and checks for:
  - presence of expected certificate fields (name, company, duration, role, signature/authority)
  - generic/templated AI-written phrasing patterns
  - garbled OCR output (can itself indicate a low-quality/composited image)
  - suspicious formatting artifacts

This is intentionally a rules/heuristics engine rather than a black-box
classifier — it's transparent, needs no training data or GPU, and is easy
to extend with your own institution's known-company list or letterhead
patterns for a stronger project demo.
"""

import re

EXPECTED_FIELD_KEYWORDS = {
    "company_or_org": ["pvt", "ltd", "llp", "inc", "technologies", "solutions", "company", "corp", "systems", "labs"],
    "duration": ["week", "month", "duration", "from", "to", "period", "days"],
    "role": ["intern", "internship", "trainee", "position", "role", "designation"],
    "authority": ["signature", "authorized", "hr", "manager", "director", "seal", "stamp", "certif"],
}

GENERIC_AI_PHRASES = [
    "we are pleased to certify",
    "in recognition of your dedication",
    "has successfully completed the internship program",
    "demonstrated exceptional skills and commitment",
    "we wish you all the best in your future endeavors",
    "this certificate is proudly presented to",
]


def verify_text(text):
    flags = []
    score = 0.0

    if not text or len(text.strip()) < 15:
        return {
            "score": 0.5,
            "flags": ["Little to no readable text extracted — could be a low-quality image, heavy tampering, or unreadable scan"],
            "fields_detected": [],
        }

    lower_text = text.lower()

    # 1. Check for expected structural fields
    fields_found = []
    for field, keywords in EXPECTED_FIELD_KEYWORDS.items():
        if any(kw in lower_text for kw in keywords):
            fields_found.append(field)

    missing_fields = [f for f in EXPECTED_FIELD_KEYWORDS if f not in fields_found]
    if len(missing_fields) >= 3:
        flags.append(f"Missing expected certificate fields: {', '.join(missing_fields)}")
        score += 0.3
    elif len(missing_fields) == 2:
        flags.append(f"Some expected fields not found: {', '.join(missing_fields)}")
        score += 0.15

    # 2. Generic/templated AI-style phrasing (common in AI-generated "certificates")
    phrase_hits = [p for p in GENERIC_AI_PHRASES if p in lower_text]
    if len(phrase_hits) >= 2:
        flags.append("Multiple generic templated phrases typical of auto-generated certificate text")
        score += 0.35
    elif len(phrase_hits) == 1:
        flags.append("Contains a common generic certificate phrase (not conclusive alone)")
        score += 0.1

    # 3. Garbled OCR / odd character noise (can indicate heavy compositing or low-quality forgery)
    non_alnum_ratio = _non_alnum_ratio(text)
    if non_alnum_ratio > 0.35:
        flags.append("High ratio of non-alphanumeric/garbled characters in extracted text")
        score += 0.15

    # 4. Repeated/odd whitespace patterns (can indicate pasted text blocks with different formatting)
    if re.search(r"\s{4,}", text):
        flags.append("Irregular large gaps in text spacing — may indicate pasted/edited text blocks")
        score += 0.1

    score = min(score, 1.0)

    return {
        "score": round(score, 3),
        "fields_detected": fields_found,
        "flags": flags,
    }


def _non_alnum_ratio(text):
    stripped = text.replace(" ", "").replace("\n", "")
    if not stripped:
        return 0.0
    non_alnum = sum(1 for c in stripped if not c.isalnum())
    return non_alnum / len(stripped)
