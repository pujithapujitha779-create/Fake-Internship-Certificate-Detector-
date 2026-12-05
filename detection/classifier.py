"""
Final classifier.

Combines the independent signal scores (each already 0.0-1.0, where higher
means "more suspicious") into one weighted authenticity score, then maps
that score onto one of four labels:

    Likely Genuine
    Possibly AI-Generated
    Likely Altered / Tampered
    Likely Fake

The weighting below is a starting point for your report/demo — a natural
"future work" section is to replace these hand-tuned weights with ones
learned from a labeled dataset of real vs fake/altered/AI certificates.
"""

WEIGHTS = {
    "ela": 0.30,
    "metadata": 0.15,
    "copy_move": 0.25,
    "text_verification": 0.30,
}


def classify(signals):
    weighted_sum = 0.0
    weight_total = 0.0
    all_flags = []

    for key, weight in WEIGHTS.items():
        sig = signals.get(key, {})
        score = sig.get("score")
        if score is None:
            continue  # signal was skipped (e.g. ELA on a PDF)
        weighted_sum += score * weight
        weight_total += weight
        all_flags.extend(sig.get("flags", []))

    if weight_total == 0:
        final_score = 0.5
    else:
        final_score = weighted_sum / weight_total

    # Decide which "flavor" of suspicious this most resembles, based on
    # which specific signals fired hardest — not just the aggregate score.
    ela_score = (signals.get("ela") or {}).get("score") or 0
    copy_move_score = (signals.get("copy_move") or {}).get("score") or 0
    metadata_score = (signals.get("metadata") or {}).get("score") or 0
    text_score = (signals.get("text_verification") or {}).get("score") or 0

    ai_generated_signal = metadata_score >= 0.7 or (text_score >= 0.35 and ela_score < 0.2)
    tampering_signal = ela_score >= 0.4 or copy_move_score >= 0.4

    if final_score < 0.25:
        label = "Likely Genuine"
    elif ai_generated_signal and final_score >= 0.25 and not tampering_signal:
        label = "Possibly AI-Generated"
    elif tampering_signal:
        label = "Likely Altered / Tampered"
    elif final_score >= 0.6:
        label = "Likely Fake"
    else:
        label = "Likely Altered / Tampered"

    confidence = round(abs(final_score - 0.5) * 2, 3)  # distance from the "uncertain" midpoint, 0-1
    confidence = max(confidence, 0.15)  # never claim near-zero confidence

    summary = _build_summary(label, final_score, all_flags)

    return {
        "label": label,
        "confidence": confidence,
        "raw_score": round(final_score, 3),
        "summary": summary,
    }


def _build_summary(label, final_score, flags):
    if not flags:
        return f"Verdict: {label}. No significant red flags were found across image forensics, metadata, or text checks."

    top_flags = flags[:4]
    bullet_text = "; ".join(top_flags)
    return f"Verdict: {label}. Key indicators: {bullet_text}."
