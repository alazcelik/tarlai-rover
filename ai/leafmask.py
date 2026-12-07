"""
Cut the leaves out of a photo: everything that is not leaf becomes black.

WHY: the owner saw models "find disease" in the dirt and the background. So the app first finds the
leaves (a small segmentation model, or this colour rule as a fallback) and paints everything else
black, and the classifier is trained on pictures that look exactly like that. PlantVillage already
ships such pictures ("segmented"); for the field photos (PlantDoc) we make the mask here.

The colour rule:
  1. leaf-coloured pixels = green to yellow hue with some colour in them (not grey soil, not sky)
  2. close small gaps and fill holes, so brown/black disease spots INSIDE a leaf are kept
  3. throw away tiny specks
"""

import cv2
import numpy as np

HUE_MIN, HUE_MAX = 22, 95    # OpenCV hue is 0-180: 22 ~ yellow, 60 ~ green, 95 ~ blue-green
SAT_MIN, VAL_MIN = 45, 35
MIN_PART = 0.01              # pieces smaller than 1 % of the picture are noise


def colour_mask(rgb):
    """rgb: H x W x 3 uint8 -> H x W uint8 mask, 1 = leaf, 0 = background."""
    h, w = rgb.shape[:2]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    hue, sat, val = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    leafy = (hue >= HUE_MIN) & (hue <= HUE_MAX) & (sat >= SAT_MIN) & (val >= VAL_MIN)
    mask = leafy.astype(np.uint8)

    # Close gaps a few % of the picture wide (disease spots break the green area into pieces).
    k = max(3, int(min(h, w) * 0.03) | 1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))

    # Fill holes: anything fully surrounded by leaf is leaf (a brown spot in the middle of a leaf).
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(mask)
    for c in contours:
        if cv2.contourArea(c) >= MIN_PART * h * w:
            cv2.drawContours(filled, [c], -1, 1, thickness=cv2.FILLED)
    return filled


def black_background(rgb, mask):
    """Paint every pixel outside the mask black (0, 0, 0), like PlantVillage's segmented photos."""
    return rgb * mask[..., None].astype(rgb.dtype)


def cut_out(rgb):
    """Colour mask + black background in one go. Returns (picture, coverage 0-1).
    Coverage below ~0.03 means "no leaf found" (the app then gives no diagnosis)."""
    mask = colour_mask(rgb)
    return black_background(rgb, mask), float(mask.mean())
