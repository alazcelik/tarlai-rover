"""
Step 1 for the leaf cut-out model: build training pairs (photo, leaf mask) and background textures.

    python ai/seg/prepare.py --zip /path/PlantVillage-data.zip --tex /path/textures --out /path/cache

--zip   the PlantVillage-Dataset repository zip (github.com/spMohanty/PlantVillage-Dataset). It holds
        raw/color/<class>/<photo>.JPG and raw/segmented/<class>/<photo>_final_masked.jpg: the same photo
        with everything that is not leaf painted black. "Not black" = our leaf mask.
--tex   a folder of background pictures WITHOUT plants: soil, gravel, mud, bark mulch, stone, concrete,
        wood (we used free CC0 textures from ambientcg.com). Leaves get pasted onto these so the model
        learns that dirt is NOT leaf.
--out   writes pv.npz (x: N x 256 x 256 x 3 photos, m: N x 256 x 256 masks 0/1, test: True = held back)
        and tex.npz (backgrounds shrunk to 384 x 384).
"""
import argparse
import io
import os
import random
import re
import zipfile
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy import ndimage

PER_CLASS = 230       # photo pairs per PlantVillage class (38 classes -> ~8 700 pairs)
TEST_SHARE = 0.06     # this share is never trained on, only used to measure IoU
SIZE = 256
TEX_SIZE = 384

ZIP = None


def clean_mask(seg_rgb):
    """Segmented photo -> tidy 0/1 mask. JPEG noise makes 'black' a little grey, so we use > 28,
    fill holes (dark lesions inside a leaf are still leaf) and keep only the big pieces."""
    m = seg_rgb.max(axis=2) > 28
    m = ndimage.binary_opening(m, iterations=1)
    m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        keep = [i + 1 for i, s in enumerate(sizes) if s >= max(200, 0.15 * sizes.max())]
        m = np.isin(lab, keep)
    return m.astype(np.uint8)


def load_pair(names):
    global ZIP
    if ZIP is None:
        ZIP = zipfile.ZipFile(ARGS.zip)
    col, seg = names
    try:
        a = Image.open(io.BytesIO(ZIP.read(col))).convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
        b = Image.open(io.BytesIO(ZIP.read(seg))).convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
    except Exception:
        return None
    m = clean_mask(np.asarray(b))
    if m.mean() < 0.03 or m.mean() > 0.95:      # broken segmentation: skip
        return None
    return np.asarray(a, dtype=np.uint8), m


def load_tex(path):
    im = Image.open(path).convert("RGB")
    return np.asarray(im.resize((TEX_SIZE, TEX_SIZE), Image.LANCZOS), dtype=np.uint8)


def main():
    z = zipfile.ZipFile(ARGS.zip)
    names = z.namelist()
    segs = {}
    for n in names:
        mm = re.match(r"raw/segmented/([^/]+)/(.+)_final_masked\.jpg$", n, re.I)
        if mm:
            segs[(mm.group(1), mm.group(2).lower())] = n
    by_class = {}
    for n in names:
        mm = re.match(r"raw/color/([^/]+)/(.+)\.(jpe?g|png)$", n, re.I)
        if mm and (mm.group(1), mm.group(2).lower()) in segs:
            by_class.setdefault(mm.group(1), []).append((n, segs[(mm.group(1), mm.group(2).lower())]))
    rnd = random.Random(7)
    pairs = []
    for c in sorted(by_class):
        lst = by_class[c]
        rnd.shuffle(lst)
        pairs += lst[:PER_CLASS]
    print(len(by_class), "classes,", len(pairs), "pairs")
    with Pool(4) as pool:
        out = [r for r in pool.map(load_pair, pairs, chunksize=32) if r is not None]
    x = np.stack([o[0] for o in out])
    m = np.stack([o[1] for o in out])
    test = np.array([rnd.random() < TEST_SHARE for _ in out])
    os.makedirs(ARGS.out, exist_ok=True)
    np.savez(os.path.join(ARGS.out, "pv.npz"), x=x, m=m, test=test)
    print("pv.npz", x.shape, "test", test.sum(), "mean leaf share %.2f" % m.mean())

    texs = sorted(os.path.join(ARGS.tex, f) for f in os.listdir(ARGS.tex) if f.lower().endswith((".jpg", ".png")))
    with Pool(4) as pool:
        t = np.stack(pool.map(load_tex, texs))
    # Reject textures with real green in them (grass, moss): those would teach "green = background".
    f = t.astype(np.float32) / 255
    exg = 2 * f[..., 1] - f[..., 0] - f[..., 2]
    ok = (exg > 0.08).mean(axis=(1, 2)) < 0.02
    print("textures", len(t), "kept", ok.sum(), "dropped", [os.path.basename(texs[i]) for i in np.where(~ok)[0]])
    np.savez(os.path.join(ARGS.out, "tex.npz"), t=t[ok], names=np.array([os.path.basename(p) for p in texs])[ok])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--tex", required=True)
    ap.add_argument("--out", required=True)
    ARGS = ap.parse_args()
    main()
