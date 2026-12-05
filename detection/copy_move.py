"""
Copy-move forgery detection.

Detects whether a region of the certificate has been duplicated elsewhere
in the same image — a common low-effort forgery move (e.g. copying part of
a genuine seal/signature/stamp to cover an edited name or date).

Approach: ORB keypoint detection + brute-force matching within the SAME
image, then looking for clusters of matched keypoints that are spatially
far apart but visually near-identical. This runs fully on CPU with OpenCV,
no GPU or downloaded model weights required — important given the low-power
dev machine constraint.

This is a heuristic screen, not a pixel-perfect forensic tool: it is tuned
to catch obvious, unsophisticated duplication rather than expertly blended
edits.
"""

import cv2
import numpy as np


MIN_MATCH_DISTANCE_PX = 40   # matches closer than this are just natural neighboring keypoints, ignore
GOOD_MATCH_RATIO = 0.75
SUSPICIOUS_MATCH_COUNT = 8


def detect_copy_move(file_path):
    img = cv2.imread(file_path)
    if img is None:
        return {"score": 0.5, "flags": ["Could not read image for copy-move check"]}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create(nfeatures=1500)
    keypoints, descriptors = orb.detectAndCompute(gray, None)

    if descriptors is None or len(keypoints) < 10:
        return {"score": 0.0, "matches_found": 0, "flags": ["Not enough keypoints to evaluate (low-detail image)"]}

    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    matches = bf.knnMatch(descriptors, descriptors, k=3)

    suspicious_pairs = 0
    for match_group in matches:
        # match_group[0] is always a point matching itself (distance 0) -> skip it
        for m in match_group[1:]:
            if m.distance < 40:  # visually near-identical descriptor
                pt1 = np.array(keypoints[m.queryIdx].pt)
                pt2 = np.array(keypoints[m.trainIdx].pt)
                spatial_dist = np.linalg.norm(pt1 - pt2)
                if spatial_dist > MIN_MATCH_DISTANCE_PX:
                    suspicious_pairs += 1

    flags = []
    score = 0.0

    if suspicious_pairs >= SUSPICIOUS_MATCH_COUNT:
        flags.append(
            f"Found {suspicious_pairs} keypoint matches between distant, visually-identical "
            "regions — possible copy-pasted element (signature, stamp, or text block)"
        )
        # scale score with how far past the threshold we are, capped at 1.0
        score = min(0.4 + 0.05 * (suspicious_pairs - SUSPICIOUS_MATCH_COUNT), 1.0)

    return {
        "score": round(score, 3),
        "matches_found": suspicious_pairs,
        "flags": flags,
    }
