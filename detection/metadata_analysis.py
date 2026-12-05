"""
Metadata analysis.

Checks embedded EXIF/file metadata for signs of editing software
(Photoshop, GIMP, Canva, Snapseed, etc.) or AI-generation tool signatures,
and flags images with suspiciously absent metadata (common when a design
tool exports a "clean" file with stripped metadata to hide its origin —
though also common for plain phone-camera scans, so this is a soft signal).
"""

from PIL import Image
from PIL.ExifTags import TAGS

EDITING_SOFTWARE_KEYWORDS = [
    "photoshop", "gimp", "canva", "snapseed", "lightroom",
    "pixlr", "affinity", "picsart", "paint.net",
]

AI_TOOL_KEYWORDS = [
    "midjourney", "dall-e", "dalle", "stable diffusion", "stablediffusion",
    "firefly", "leonardo.ai", "ideogram", "runway",
]


def analyze_metadata(file_path):
    img = Image.open(file_path)
    exif_data = {}
    flags = []
    score = 0.0

    raw_exif = img.getexif()
    if raw_exif:
        for tag_id, value in raw_exif.items():
            tag_name = TAGS.get(tag_id, tag_id)
            exif_data[str(tag_name)] = str(value)

    combined_text = " ".join(exif_data.values()).lower()

    for kw in AI_TOOL_KEYWORDS:
        if kw in combined_text:
            flags.append(f"Metadata references an AI image-generation tool ('{kw}')")
            score += 0.9

    for kw in EDITING_SOFTWARE_KEYWORDS:
        if kw in combined_text:
            flags.append(f"Metadata shows the file was processed with editing software ('{kw}')")
            score += 0.4

    if not exif_data:
        flags.append("No EXIF metadata present (common for screenshots, exports, or stripped files — not conclusive alone)")
        score += 0.1

    score = min(score, 1.0)

    return {
        "score": round(score, 3),
        "exif_fields_found": len(exif_data),
        "raw_fields": exif_data,
        "flags": flags,
    }
