"""
Tiny check of the leaf analysis without needing any real photos.

    python tests/analyse_sample.py                (uses three drawn test leaves)
    python tests/analyse_sample.py my_leaf.jpg    (analyses your own photo)

It draws a healthy green leaf, a yellowing leaf and a spotty brown leaf on a white
background, analyses each one and checks the scores come out in the right order.
"""

import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import leaf_health  # noqa: E402


def draw_leaf(leaf_colour_bgr, spots=0, spot_colour=(30, 50, 90), yellow_half=False):
    image = np.full((600, 800, 3), 240, np.uint8)  # light grey background
    cv2.ellipse(image, (400, 300), (300, 170), 20, 0, 360, leaf_colour_bgr, -1)
    if yellow_half:
        # Yellow the leaf tip (only inside the leaf)
        leaf = np.zeros(image.shape[:2], np.uint8)
        cv2.ellipse(leaf, (400, 300), (300, 170), 20, 0, 360, 255, -1)
        tip = np.zeros_like(leaf)
        cv2.rectangle(tip, (450, 0), (800, 600), 255, -1)
        image[(leaf > 0) & (tip > 0)] = (40, 200, 220)
    rng = np.random.default_rng(1)
    for _ in range(spots):
        x, y = rng.integers(220, 580), rng.integers(220, 380)
        cv2.circle(image, (int(x), int(y)), int(rng.integers(12, 28)), spot_colour, -1)
    return image


def show(name, result):
    print(f"{name:16s} {result['label']:14s} score={result['score']}  "
          f"green={result['green_pct']}%  yellow={result['yellow_pct']}%  "
          f"brown={result['brown_pct']}%  spots={result['spots']}")


if len(sys.argv) > 1:
    show(os.path.basename(sys.argv[1]), leaf_health.analyse_file(sys.argv[1]))
    sys.exit(0)

healthy = leaf_health.analyse(draw_leaf((50, 150, 40)))
yellowing = leaf_health.analyse(draw_leaf((50, 150, 40), yellow_half=True))
spotty = leaf_health.analyse(draw_leaf((50, 150, 40), spots=18))
empty = leaf_health.analyse(np.full((600, 800, 3), 240, np.uint8))

show("healthy", healthy)
show("yellowing", yellowing)
show("brown spots", spotty)
show("no leaf", empty)

assert healthy["label"] == "Healthy", healthy["label"]
assert healthy["score"] > yellowing["score"], "yellow leaf should score lower than green"
assert healthy["score"] > spotty["score"], "spotty leaf should score lower than green"
assert spotty["spots"] > 0, "spots should be counted"
assert not empty["found"], "a blank photo should give 'No leaf found'"
print("All checks passed.")
