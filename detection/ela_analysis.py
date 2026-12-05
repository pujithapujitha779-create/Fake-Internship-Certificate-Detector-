"""
Error Level Analysis (ELA)

Idea: JPEG compression is lossy and roughly uniform across an untouched
image, because the whole image has been through the same number of
save/compress cycles. If someone edits a region (pastes a fake signature,
changes a number, adds a stamp) and re-saves, that region gets a *different*
compression history than the rest of the image, so re-compressing it again
at a known quality and diffing against the original reveals brighter
"hot spots" exactly where the edit happened.

This is a classic, lightweight, well-documented forensic technique — no
GPU or trained model needed, which fits a low-power dev machine.

Note: ELA is far more informative on JPEGs. For PNGs (lossless) we still
run it but weight it lower in the classifier, and flag it as less reliable.
"""

import os
import numpy as np
from PIL import Image, ImageChops


ELA_QUALITY = 90
RESAVE_PATH_SUFFIX = "_ela_resave.jpg"


def run_ela(file_path):
    original = Image.open(file_path).convert("RGB")

    tmp_path = file_path + RESAVE_PATH_SUFFIX
    original.save(tmp_path, "JPEG", quality=ELA_QUALITY)
    resaved = Image.open(tmp_path)

    diff = ImageChops.difference(original, resaved)
    diff_array = np.array(diff).astype(float)

    # Cleanup temp file
    try:
        os.remove(tmp_path)
    except OSError:
        pass

    max_diff = diff_array.max()
    mean_diff = diff_array.mean()

    if max_diff == 0:
        # Perfectly consistent compression (or a flat image) — normalize safely
        normalized_std = 0.0
    else:
        scale = 255.0 / max_diff
        normalized = diff_array * scale
        normalized_std = float(np.std(normalized))

    # Look for localized hot spots: split into a grid and compare region
    # error levels to the image-wide average. A big spread suggests one
    # region was edited/recompressed independently of the rest.
    region_scores = _grid_region_variance(diff_array)

    flags = []
    # Heuristic thresholds tuned for typical scanned/exported certificates.
    # These are intentionally conservative — ELA alone should nudge the
    # verdict, not decide it on its own.
    tampering_score = 0.0

    if region_scores["max_region_ratio"] > 3.0:
        flags.append("Localized high-error region detected (possible pasted/edited element)")
        tampering_score += 0.5

    if normalized_std > 40:
        flags.append("High overall compression-error variance across image")
        tampering_score += 0.3

    if mean_diff < 0.5 and max_diff < 5:
        flags.append("Unusually flat error signature — could indicate a re-saved/screenshotted or synthetically generated image rather than an original scan")
        tampering_score += 0.2

    tampering_score = min(tampering_score, 1.0)

    return {
        "score": round(tampering_score, 3),
        "mean_diff": round(float(mean_diff), 3),
        "max_diff": round(float(max_diff), 3),
        "normalized_std": round(normalized_std, 3),
        "max_region_ratio": round(region_scores["max_region_ratio"], 3),
        "flags": flags,
    }


def _grid_region_variance(diff_array, grid=6):
    h, w, _ = diff_array.shape
    cell_h, cell_w = max(1, h // grid), max(1, w // grid)

    means = []
    for i in range(grid):
        for j in range(grid):
            cell = diff_array[i * cell_h:(i + 1) * cell_h, j * cell_w:(j + 1) * cell_w]
            if cell.size > 0:
                means.append(cell.mean())

    if not means:
        return {"max_region_ratio": 1.0}

    overall_mean = np.mean(means) if np.mean(means) > 0 else 1e-6
    max_region_ratio = float(max(means) / overall_mean)

    return {"max_region_ratio": max_region_ratio}
