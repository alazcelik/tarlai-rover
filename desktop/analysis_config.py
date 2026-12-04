"""
Every threshold and weight used by the leaf health check, in one place, so you can tune them.

Colours are in OpenCV's HSV format:
    H (hue)        0-179   (OpenCV halves the usual 0-360 degrees)
                   ~0-10 red/brown, ~10-25 orange/brown, ~25-35 yellow, ~35-85 green
    S (saturation) 0-255   0 = grey, 255 = very strong colour
    V (value)      0-255   0 = black, 255 = bright
"""

# Photos are shrunk so their longest side is this many pixels before analysis.
# Full 8-megapixel photos would be slow and give the same answer.
WORK_SIZE = 1024

# ---------------------------------------------------------------- finding the leaf
# A pixel can belong to a leaf if it is coloured enough (not grey/white background)
# and its hue is somewhere between brown-orange and green.
LEAF_HUE_MIN = 10
LEAF_HUE_MAX = 90
LEAF_SAT_MIN = 40
LEAF_VAL_MIN = 40

# The leaf must cover at least this fraction of the photo, or we say "no leaf found".
MIN_LEAF_FRACTION = 0.03

# Size (pixels) of the clean-up filter that closes small gaps in the leaf outline.
MORPH_KERNEL = 7

# ---------------------------------------------------------------- colour classes inside the leaf
GREEN_HUE_MIN = 35       # hue 35-90 with enough saturation = healthy green
GREEN_HUE_MAX = 90
YELLOW_HUE_MIN = 22      # hue 22-35 = yellowing (chlorosis)
YELLOW_HUE_MAX = 35
CLASS_SAT_MIN = 50       # below this saturation a pixel is too grey to judge: left out
DARK_VAL = 60            # darker than this = dead / necrotic tissue (counted as brown)
# Every other coloured pixel inside the leaf (reddish, orange, brown) counts as brown.

# ---------------------------------------------------------------- spots
# Brown patches bigger than this fraction of the leaf area are counted as spots.
MIN_SPOT_FRACTION = 0.001

# ---------------------------------------------------------------- score
# score = 100 - YELLOW_WEIGHT * yellow% - BROWN_WEIGHT * brown%   (then kept within 0-100)
# Brown (dead tissue) counts more than yellow (stress that may recover).
YELLOW_WEIGHT = 1.0
BROWN_WEIGHT = 2.0

# Labels from the score
HEALTHY_MIN_SCORE = 80
MILD_STRESS_MIN_SCORE = 55
