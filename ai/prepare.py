"""
Step 1: turn the downloaded datasets into small, ready-to-train image arrays.

    python ai/prepare.py --data /path/to/downloads --out /path/to/cache

Expects (from Hugging Face, see ai/README.md):
    <data>/pv/*.parquet   PlantVillage   (geraldmc/plantvillage-full, lab photos)
    <data>/pd/*.parquet   PlantDoc       (geraldmc/plantdoc-full, field photos)
    <data>/extra/<class key>/*.jpg       optional: your OWN photos, one folder per class

Writes <out>/train.npz, <out>/test_pv.npz, <out>/test_pd.npz, <out>/test_extra.npz.
Each holds `x` (N x 256 x 256 x 3 uint8 pictures), `y` (class numbers) and `field`
(True = real-world photo, False = PlantVillage lab photo).

WHY we shrink everything to 256 px now: decoding thousands of big JPEGs every epoch would take
longer than the training itself on a 4-core CPU. 256 px leaves room for a random 224 px crop.
"""

import argparse
import glob
import io
import os
import random
from multiprocessing import Pool

import numpy as np
from PIL import Image

from classes import CLASSES

STORE = 256
PV_TRAIN_MAX = 750     # images per class from PlantVillage (it has up to 4000; 750 is plenty and fast)
PV_TEST_MAX = 120      # held-out lab photos per class
EXTRA_TEST_EVERY = 5   # every 5th of your own photos is kept back for testing


def square(img_bytes):
    """Any photo -> 256 x 256 RGB: shrink so the short side is 256, cut out the centre."""
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    w, h = im.size
    s = STORE / min(w, h)
    im = im.resize((max(STORE, round(w * s)), max(STORE, round(h * s))), Image.BILINEAR)
    w, h = im.size
    left, top = (w - STORE) // 2, (h - STORE) // 2
    return np.asarray(im.crop((left, top, left + STORE, top + STORE)), dtype=np.uint8)


def read_parquet_rows(folder):
    """Yield (class_label, split, image bytes) for every row of every parquet file in a folder."""
    import pyarrow.parquet as pq
    for path in sorted(glob.glob(os.path.join(folder, "*.parquet"))):
        f = pq.ParquetFile(path)
        for g in range(f.num_row_groups):
            t = f.read_row_group(g, columns=["image", "class_label", "split"]).to_pydict()
            for img, label, split in zip(t["image"], t["class_label"], t["split"]):
                yield label, split, img["bytes"]


def to_arrays(items):
    """items = list of (bytes, class number) -> (x, y) arrays, decoded on all CPU cores."""
    with Pool() as pool:
        x = pool.map(square, [b for b, _ in items], chunksize=32)
    return np.stack(x), np.array([c for _, c in items], dtype=np.int64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rnd = random.Random(42)   # fixed seed: the same photos land in train/test every time

    pv_class = {c["pv"]: i for i, c in enumerate(CLASSES)}
    pd_class = {name: i for i, c in enumerate(CLASSES) for name in c["pd"]}

    # --- PlantVillage: its own leaf-grouped split, so no leaf is in both train and test
    pv = {}
    for label, split, b in read_parquet_rows(os.path.join(args.data, "pv")):
        if label in pv_class:
            pv.setdefault((pv_class[label], split), []).append(b)
    train, test_pv = [], []
    for (c, split), imgs in sorted(pv.items()):
        rnd.shuffle(imgs)
        if split == "train":
            train += [(b, c) for b in imgs[:PV_TRAIN_MAX]]
        else:
            test_pv += [(b, c) for b in imgs[:PV_TEST_MAX]]

    lab_count = len(train)   # everything added to `train` after this point is a real-world (field) photo

    # --- PlantDoc: real field photos; keep its official test split for testing
    test_pd = []
    for label, split, b in read_parquet_rows(os.path.join(args.data, "pd")):
        if label in pd_class:
            (train if split == "train" else test_pd).append((b, pd_class[label]))

    # --- your own photos (optional): <data>/extra/<key>/*.jpg
    test_extra = []
    keys = {c["key"]: i for i, c in enumerate(CLASSES)}
    for key, c in keys.items():
        files = sorted(glob.glob(os.path.join(args.data, "extra", key, "*")))
        for n, path in enumerate(files):
            with open(path, "rb") as fh:
                (test_extra if n % EXTRA_TEST_EVERY == 0 else train).append((fh.read(), c))

    for name, items in [("train", train), ("test_pv", test_pv), ("test_pd", test_pd), ("test_extra", test_extra)]:
        if not items:
            continue
        x, y = to_arrays(items)
        field = np.arange(len(y)) >= lab_count if name == "train" else np.ones(len(y), bool) * (name != "test_pv")
        np.savez(os.path.join(args.out, name + ".npz"), x=x, y=y, field=field)
        print(f"{name}: {len(y)} images, per class {np.bincount(y, minlength=len(CLASSES)).tolist()}")


if __name__ == "__main__":
    main()
