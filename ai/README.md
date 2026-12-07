# tarlAI AI Training Pipeline

This folder contains the dataset preparation, training, and ONNX export scripts for tarlAI's offline leaf-disease classifier and leaf cut-out segmenter.

The app already ships with a built-in 38-class model (`app/web/models/leaf.onnx`). Use this pipeline whenever you want to:
- Train a smaller, field-adapted model focused on Tomato, Pepper, Potato, and Corn (`core_17`) or Tomato only (`tomato_only`).
- Include **your own farm photos** (`extra/`) so the model learns your greenhouse lighting, soil, and local varieties.
- Train or update the optional neural leaf cut-out model (`ai/seg/`).

---

## Option A — Train in Google Colab (Recommended, Free T4 GPU)

Open [`ai/tarlai_train_colab.ipynb`](tarlai_train_colab.ipynb) in Google Colab:

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/alazcelik/tarlai-rover/blob/main-za4pms/ai/tarlai_train_colab.ipynb)

1. Switch the Colab runtime to **T4 GPU** (**Runtime → Change runtime type**).
2. Pick a model pack (`core_17`, `tomato_only`, or `all_38`) and optionally mount Google Drive to include your own photos.
3. Run all cells. At the end, Colab downloads **`tarlai-custom-model.zip`** containing `leaf.onnx` and `leaf.json`.

---

## Option B — Train Locally (CPU or GPU)

### 1. Install Python dependencies

```bash
pip install torch torchvision onnx onnxruntime opencv-python-headless pillow numpy scipy pyarrow huggingface_hub
```

### 2. Download datasets

Create a data directory (e.g. `~/tarlai_data`) with:

- **PlantVillage** (lab leaf photos, segmented + leaf-grouping manifest):
  Download `data.zip` and `leaf_grouping/leaf-map.json` from [`mohanty/PlantVillage`](https://huggingface.co/datasets/mohanty/PlantVillage) into `~/tarlai_data/pvzip/`:
  - `~/tarlai_data/pvzip/data.zip`
  - `~/tarlai_data/pvzip/leaf-map.json`
- **PlantDoc** (real-world field photos):
  Download the `.parquet` shards from [`geraldmc/plantdoc-full`](https://huggingface.co/datasets/geraldmc/plantdoc-full) into `~/tarlai_data/pd/*.parquet`.
- **Your own photos (optional)**:
  Put `.jpg` / `.png` photos inside `~/tarlai_data/extra/<class_key>/` (see *Adding your own field photos* below).

### 3. Prepare cached image arrays (`ai/prepare.py`)

```bash
python ai/prepare.py --data ~/tarlai_data --out ~/tarlai_cache
```

Why this step exists:
- Keeps all photos of the same physical leaf together using `leaf-map.json` so test accuracy is honest.
- Cuts out backgrounds on field photos using [`ai/leafmask.py`](leafmask.py) (`colour_mask` + black background) so the model learns from leaf symptoms instead of soil or sky.
- Resizes images to `256 x 256` RGB arrays (`train.npz`, `test_pv.npz`, `test_pd.npz`, and `test_extra.npz` if custom photos exist) so CPU training does not spend most of its time decoding JPEGs.

### 4. Train the classifier (`ai/train.py`)

```bash
python ai/train.py --cache ~/tarlai_cache --out ai/checkpoints --epochs 8
```

- Fine-tunes `MobileNetV3-Small` (pretrained on ImageNet) on the 17 classes defined in [`ai/classes.py`](classes.py).
- Oversamples rare classes and gives PlantDoc field photos a `3x` sampling weight (`FIELD_WEIGHT = 3.0`).
- Saves `ai/checkpoints/last.pt` after every epoch (~4 minutes/epoch on a 4-core CPU).

### 5. Export to ONNX (`ai/export.py`)

```bash
python ai/export.py --ckpt ai/checkpoints/last.pt --out ./exported_model --quantize
```

- Exports a single self-contained `leaf.onnx` (opset 17, no external `.data` sidecar).
- With `--quantize`, applies dynamic `QUInt8` weight quantization (`~2.5 MB`, compatible with `onnxruntime-web` 1.17.3 WASM).
- Writes `leaf.json` from `ai/classes.py` with `"mask": true` (matching black-background training).
- Runs a sanity forward pass in `onnxruntime` to confirm output shape `[1, 17]`.

---

## Adding Your Own Field Photos (`extra/`)

To adapt the model to your own crops, camera, and local lighting:

1. Create folders named after the `key` values in [`ai/classes.py`](classes.py), for example:
   ```text
   ~/tarlai_data/extra/
     tomato_healthy/
       leaf_001.jpg
       leaf_002.jpg
     tomato_early_blight/
       spot_001.jpg
     pepper_bacterial_spot/
       pep_001.jpg
   ```
2. Keep one main leaf centered in good, even light so `ai/leafmask.py` finds it cleanly (photos with `< 3%` detected leaf area are skipped automatically).
3. `ai/prepare.py` holds out every 5th custom photo into `test_extra.npz` so you can measure accuracy on your own plants.

---

## Leaf Cut-Out Segmentation Model (`ai/seg/`)

The app uses a fast HSV colour mask (`ai/leafmask.py` / `js/leaf.js`) by default to cut leaves out of the background. To train a neural cut-out model (`MobileNetV3-Small` encoder + lightweight UNet/FPN decoder) that separates leaves even under harsh shadows or yellowing:

```bash
# 1. Build (leaf, mask) pairs and filter non-plant background textures (soil, bark, stone, concrete)
python ai/seg/prepare.py --zip ~/tarlai_data/pvzip/data.zip --tex /path/to/textures --out ~/tarlai_seg_cache

# 2. Composite leaves onto random textures and train (BCE + Dice loss, evaluated by test IoU)
python ai/seg/train.py --cache ~/tarlai_seg_cache --out ai/checkpoints --epochs 12

# 3. Export self-contained leafseg.onnx + leafseg.json (1x3x256x256 -> 1x1x256x256 logits)
python ai/seg/export.py --ckpt ai/checkpoints/leafseg.pt --out ./exported_model --quantize
```

---

## Importing Your Model into tarlAI

Once you have `leaf.onnx` and `leaf.json` (either from Colab's `tarlai-custom-model.zip` or `ai/export.py`):

1. Open the **tarlAI** phone app or **tarlAI Studio** in your browser.
2. Go to **Settings → Model Library** (or **Ayarlar → Model Kütüphanesi**).
3. Choose **Import custom model** and select both `leaf.onnx` and `leaf.json`.
4. Your model is validated and saved locally in browser IndexedDB (`tarlai-models`), so it continues working completely offline.
