"""
Step 1: turn the downloaded datasets into small, ready-to-train image arrays.

    python ai/prepare.py --data /path/to/downloads --out /path/to/cache

Expects (from Hugging Face, see ai/README.md "Data"):
    <data>/pvzip/data.zip       PlantVillage (mohanty/PlantVillage), lab photos; we use raw/segmented/
    <data>/pvzip/leaf-map.json  which photos show the same physical leaf (same repo, leaf_grouping/)
    <data>/pd/*.parquet         PlantDoc (geraldmc/plantdoc-full), real field photos
    <data>/extra/<class key>/*.jpg   optional: your OWN photos, one folder per class

Every picture is stored with a BLACK background, because that is what the app gives the model:
PlantVillage "segmented" photos already are; field photos get the colour mask from leafmask.py.

Writes <out>/train.npz, test_pv.npz, test_pd.npz (and test_extra.npz if you have own photos).
Each holds `x` (N x 256 x 256 x 3 uint8), `y` (class numbers), `field` (True = real-world photo)
and `src` (where the photo came from, so we can find the original again).

WHY we shrink everything to 256 px now: decoding thousands of JPEGs every epoch would take longer
than the training itself on a 4-core CPU. 256 px leaves room for a random 224 px crop.
"""

import argparse
import glob
import io
import json
import os
import random
import re
import zipfile
import zlib
from multiprocessing import Pool

import numpy as np
from PIL import Image

from classes import CLASSES
from leafmask import cut_out

STORE = 256
PV_TRAIN_MAX = 750     # photos per class from PlantVillage (it has up to 5000; 750 is plenty and fast)
PV_TEST_MAX = 120      # held-out lab photos per class
TEST_SHARE = 5         # 1 leaf in 5 goes to the test set
EXTRA_TEST_EVERY = 5   # every 5th of your own photos is kept back for testing
MIN_COVERAGE = 0.03    # field photo where the colour mask finds (almost) no leaf: skip it


def square(img_bytes, mask=False):
    """Any photo -> 256 x 256 RGB: shrink so the short side is 256, cut out the centre.
    mask=True: also paint the background black with the colour mask (for field photos)."""
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    w, h = im.size
    s = STORE / min(w, h)
    im = im.resize((max(STORE, round(w * s)), max(STORE, round(h * s))), Image.BILINEAR)
    w, h = im.size
    left, top = (w - STORE) // 2, (h - STORE) // 2
    rgb = np.asarray(im.crop((left, top, left + STORE, top + STORE)), dtype=np.uint8)
    if not mask:
        return rgb, 1.0
    return cut_out(rgb)


def _square_job(job):
    return square(*job)


def leaf_group(path, leaf_map):
    """Photos of the same physical leaf must ALL be in train or ALL in test, otherwise the test is too easy.
    'raw/segmented/X/uuid___RS_Erly.B 7758_final_masked.jpg' -> look up 'rs_erly.b 7758' in leaf-map.json."""
    name = os.path.basename(path).split("___", 1)[-1].replace("_final_masked.jpg", "")
    for ext in (".jpg", ".JPG", ".png", ".jpeg"):   # not os.path.splitext: "RS_Erly.B 7758" has a dot in the name
        name = name.removesuffix(ext)
    name = re.sub(r" copy( \d+)?$", "", name.lower())   # "R.S_HL 0599 copy 2" is the same photo as "R.S_HL 0599"
    cls = path.split("/")[-2]
    for entry in leaf_map.get(name, []):
        if entry.startswith(cls + ":::"):
            return entry
    return cls + ":::" + name      # unknown leaf: its own group


def is_test(group):
    return zlib.crc32(group.encode()) % TEST_SHARE == 0     # same answer on every run and every computer


def plantvillage(data, rnd):
    """-> (train items, test items); item = (bytes, class number, mask?, source)."""
    pv_class = {c["pv"]: i for i, c in enumerate(CLASSES)}
    with open(os.path.join(data, "pvzip", "leaf-map.json")) as fh:
        leaf_map = json.load(fh)
    z = zipfile.ZipFile(os.path.join(data, "pvzip", "data.zip"))
    by_class = {}
    for path in z.namelist():
        parts = path.split("/")
        if len(parts) == 4 and parts[1] == "segmented" and parts[2] in pv_class and parts[3]:
            by_class.setdefault(pv_class[parts[2]], []).append(path)
    train, test = [], []
    for c, paths in sorted(by_class.items()):
        paths.sort()
        rnd.shuffle(paths)
        tr = [p for p in paths if not is_test(leaf_group(p, leaf_map))][:PV_TRAIN_MAX]
        te = [p for p in paths if is_test(leaf_group(p, leaf_map))][:PV_TEST_MAX]
        train += [(z.read(p), c, False, "pv:" + p) for p in tr]
        test += [(z.read(p), c, False, "pv:" + p) for p in te]
    return train, test


def plantdoc(data):
    """PlantDoc keeps its own official train/test split."""
    import pyarrow.parquet as pq
    pd_class = {name: i for i, c in enumerate(CLASSES) for name in c["pd"]}
    train, test = [], []
    for path in sorted(glob.glob(os.path.join(data, "pd", "*.parquet"))):
        f = pq.ParquetFile(path)
        for g in range(f.num_row_groups):
            t = f.read_row_group(g, columns=["image", "class_label", "split", "filename"]).to_pydict()
            for img, label, split, fname in zip(t["image"], t["class_label"], t["split"], t["filename"]):
                if label in pd_class:
                    item = (img["bytes"], pd_class[label], True, f"pd:{split}/{label}/{fname}")
                    (train if split == "train" else test).append(item)
    return train, test


def own_photos(data):
    train, test = [], []
    for c, cls in enumerate(CLASSES):
        files = sorted(glob.glob(os.path.join(data, "extra", cls["key"], "*")))
        for n, path in enumerate(files):
            with open(path, "rb") as fh:
                item = (fh.read(), c, True, "extra:" + path)
            (test if n % EXTRA_TEST_EVERY == 0 else train).append(item)
    return train, test


def save(out, name, items):
    """Decode on all CPU cores, drop field photos without a leaf, write <out>/<name>.npz."""
    with Pool() as pool:
        done = pool.map(_square_job, [(b, m) for b, _, m, _ in items], chunksize=16)
    keep = [i for i, (_, cover) in enumerate(done) if cover >= MIN_COVERAGE]
    x = np.stack([done[i][0] for i in keep])
    y = np.array([items[i][1] for i in keep], dtype=np.int64)
    field = np.array([items[i][2] for i in keep], dtype=bool)
    src = np.array([items[i][3] for i in keep])
    np.savez(os.path.join(out, name + ".npz"), x=x, y=y, field=field, src=src)
    print(f"{name}: {len(y)} images ({len(items) - len(keep)} skipped, no leaf found), "
          f"per class {np.bincount(y, minlength=len(CLASSES)).tolist()}", flush=True)


def prepare(data, out):
    os.makedirs(out, exist_ok=True)
    rnd = random.Random(42)   # fixed seed: the same photos are picked every time
    pv_train, pv_test = plantvillage(data, rnd)
    pd_train, pd_test = plantdoc(data) if glob.glob(os.path.join(data, "pd", "*.parquet")) else ([], [])
    ex_train, ex_test = own_photos(data)
    save(out, "train", pv_train + pd_train + ex_train)
    save(out, "test_pv", pv_test)
    if pd_test:
        save(out, "test_pd", pd_test)
    if ex_test:
        save(out, "test_extra", ex_test)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="folder with pvzip/, pd/ and optional extra/")
    ap.add_argument("--out", required=True, help="where to write the .npz files")
    a = ap.parse_args()
    prepare(a.data, a.out)
