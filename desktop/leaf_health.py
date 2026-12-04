"""
Simple colour-based leaf health check (OpenCV, no AI).

IMPORTANT: this is an estimate from colours, NOT a disease diagnosis.
Shadows, coloured light, a green background or several overlapping leaves will
confuse it. Best results: one leaf filling most of the photo, even daylight,
plain light background.

Steps:
  1. Find the leaf: keep pixels that are "plant coloured", tidy them up, and take
     the biggest blob. Its outline is filled in, so brown spots INSIDE the leaf count.
  2. Sort every leaf pixel into green / yellow / brown (greyish pixels such as reflections are left out).
  3. Score = 100 minus penalties for yellow and brown, and turn it into a label.

analyse() returns plain data (numbers + images), so the interface does not need to
know how it works. A trained model could later replace this file with the same
analyse() function.
"""

import cv2
import numpy as np

import analysis_config as cfg

# Overlay colours (OpenCV uses Blue, Green, Red order)
_GREEN_BGR = (60, 180, 60)
_YELLOW_BGR = (0, 220, 255)
_BROWN_BGR = (30, 60, 140)


def load_image(path):
    """cv2.imread cannot open paths with non-English letters on Windows; this can."""
    data = np.fromfile(str(path), dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"could not read image {path}")
    return image


def _resize(image):
    h, w = image.shape[:2]
    scale = cfg.WORK_SIZE / max(h, w)
    if scale < 1:
        image = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return image


def find_leaf(hsv):
    """Returns a 0/255 mask of the leaf (or None if no leaf-sized blob was found)."""
    h, s, v = cv2.split(hsv)
    plant = ((h >= cfg.LEAF_HUE_MIN) & (h <= cfg.LEAF_HUE_MAX)
             & (s >= cfg.LEAF_SAT_MIN) & (v >= cfg.LEAF_VAL_MIN))
    mask = plant.astype(np.uint8) * 255

    # Close small gaps, then remove specks of noise.
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (cfg.MORPH_KERNEL, cfg.MORPH_KERNEL))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    leaf = max(contours, key=cv2.contourArea)
    if cv2.contourArea(leaf) < cfg.MIN_LEAF_FRACTION * mask.size:
        return None

    # Fill the whole outline, so holes (dark spots, lesions) inside the leaf are included.
    filled = np.zeros_like(mask)
    cv2.drawContours(filled, [leaf], -1, 255, thickness=cv2.FILLED)
    return filled


def classify_pixels(hsv, leaf_mask):
    """Split the leaf into green, yellow, brown and unclear boolean masks."""
    h, s, v = cv2.split(hsv)
    leaf = leaf_mask > 0

    dark = leaf & (v < cfg.DARK_VAL)
    # Too grey to judge (light reflections, the blurry leaf edge): left out of the sums.
    unclear = leaf & ~dark & (s < cfg.CLASS_SAT_MIN)
    coloured = leaf & ~dark & ~unclear

    green = coloured & (h >= cfg.GREEN_HUE_MIN) & (h <= cfg.GREEN_HUE_MAX)
    # "& ~green" so a pixel exactly on the border hue is counted only once (as green).
    yellow = coloured & (h >= cfg.YELLOW_HUE_MIN) & (h <= cfg.YELLOW_HUE_MAX) & ~green
    # Everything else: dark (dead) tissue, plus coloured pixels that are neither
    # green nor yellow (brown, orange, red).
    brown = dark | (coloured & ~green & ~yellow)
    return green, yellow, brown, unclear


def count_spots(brown_mask, leaf_area):
    """Number of separate brown patches big enough to matter."""
    mask = brown_mask.astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    min_area = cfg.MIN_SPOT_FRACTION * leaf_area
    # Label 0 is the background, so skip it.
    return int(sum(1 for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= min_area))


def score_to_label(score):
    if score >= cfg.HEALTHY_MIN_SCORE:
        return "Healthy"
    if score >= cfg.MILD_STRESS_MIN_SCORE:
        return "Mild stress"
    return "Unhealthy"


def analyse(image_bgr):
    """Analyse one photo. Returns a dict:
        found         True if a leaf was found
        green_pct, yellow_pct, brown_pct   share of the judged leaf area, 0-100
        spots         number of brown patches
        score         0-100
        label         "Healthy" / "Mild stress" / "Unhealthy" / "No leaf found"
        leaf_fraction how much of the photo the leaf covers, 0-1
        image         the resized photo (BGR)
        mask          the leaf mask (0/255)
        overlay       the photo with green/yellow/brown areas coloured in
    """
    image = _resize(image_bgr)
    # A light blur removes camera noise so single pixels do not get mis-sorted.
    hsv = cv2.cvtColor(cv2.GaussianBlur(image, (5, 5), 0), cv2.COLOR_BGR2HSV)

    leaf_mask = find_leaf(hsv)
    if leaf_mask is None:
        return {
            "found": False, "green_pct": 0.0, "yellow_pct": 0.0, "brown_pct": 0.0,
            "spots": 0, "score": None, "label": "No leaf found", "leaf_fraction": 0.0,
            "image": image, "mask": np.zeros(image.shape[:2], np.uint8), "overlay": image.copy(),
        }

    green, yellow, brown, _unclear = classify_pixels(hsv, leaf_mask)
    judged = int(green.sum() + yellow.sum() + brown.sum())  # leaf pixels we could judge
    judged = max(judged, 1)
    green_pct = 100.0 * green.sum() / judged
    yellow_pct = 100.0 * yellow.sum() / judged
    brown_pct = 100.0 * brown.sum() / judged

    score = 100.0 - cfg.YELLOW_WEIGHT * yellow_pct - cfg.BROWN_WEIGHT * brown_pct
    score = max(0.0, min(100.0, score))

    # Overlay: tint each class with its colour at 45 %, and outline the leaf.
    tint = image.copy()
    tint[green] = _GREEN_BGR
    tint[yellow] = _YELLOW_BGR
    tint[brown] = _BROWN_BGR
    overlay = cv2.addWeighted(image, 0.55, tint, 0.45, 0)
    contours, _ = cv2.findContours(leaf_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, contours, -1, (255, 255, 255), 2)

    leaf_area = int((leaf_mask > 0).sum())
    return {
        "found": True,
        "green_pct": round(green_pct, 1),
        "yellow_pct": round(yellow_pct, 1),
        "brown_pct": round(brown_pct, 1),
        "spots": count_spots(brown, leaf_area),
        "score": round(score),
        "label": score_to_label(score),
        "leaf_fraction": round(leaf_area / leaf_mask.size, 3),
        "image": image,
        "mask": leaf_mask,
        "overlay": overlay,
    }


def analyse_file(path):
    return analyse(load_image(path))
