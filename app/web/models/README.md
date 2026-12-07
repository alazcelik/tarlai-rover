# tarlAI Offline AI Models

This directory holds the built-in ONNX leaf disease model and model library catalog used by `app/web/js/ai.js` and `app/web/js/models.js` inside the browser/WebView (via `onnxruntime-web` 1.17.3 WASM).

## Built-in Model (`leaf.onnx` + `leaf.json`)

- **Model**: `plantvillage-38-mobilenetv2` (MobileNetV2 `1.0`, `224x224`)
- **Upstream weights**: [`linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification`](https://huggingface.co/linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification)
- **ONNX conversion**: [`onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX`](https://huggingface.co/onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX) (`onnx/model_fp16.onnx`, 4,792,991 bytes / 4.8 MB)
- **Reported evaluation accuracy**: **95.41%** (`Cross Entropy Loss: 0.15`) across **38 classes** in **14 crops** (12 healthy + 26 disease classes) on PlantVillage.
- **Why FP16 (`model_fp16.onnx`)**:
  - `model_quantized.onnx` and `model_int8.onnx` use `ConvInteger(10)` which fails to load in `onnxruntime-web` 1.17.3 WASM (`Could not find an implementation for ConvInteger(10)`).
  - `model_uint8.onnx` loads slowly and suffers severe accuracy degradation (25% on sample validation vs 100% for FP16/FP32).
  - `model_fp16.onnx` cuts the model size nearly in half (4.8 MB vs 9.2 MB) while matching full-precision accuracy (12/12 on real PlantVillage test images in both Python `onnxruntime` and headless Chromium `ort-wasm-simd.wasm` 1.17.3).

### Input Preprocessing Specification

Defined in `leaf.json` under `"input"`:

```json
{
  "size": 224,
  "mean": [0.5, 0.5, 0.5],
  "std": [0.5, 0.5, 0.5],
  "layout": "NCHW",
  "resize": "center-crop",
  "mask": false
}
```

1. Resize photo so the shortest side is `256` (or proportional to `224`), then center-crop to `224 x 224` RGB.
2. Rescale pixel values to `[0, 1]` (`px / 255.0`), normalize `(x - 0.5) / 0.5` into `[-1, 1]`, and arrange as `NCHW` `[1, 3, 224, 224]` `float32`.
3. `mask` is `false` for the built-in PlantVillage MobileNetV2 weights because the upstream model was trained on raw/unmasked photos; empirical testing on 12 PlantVillage samples showed raw input achieved 12/12 (92.0% mean expected confidence in WASM) vs 10/12 (75.6% mean confidence) with black-background cut-outs. Models trained with `ai/train.py` + `ai/export.py` use `"mask": true` because they are trained on black-background leaf cut-outs.

## Model Library & Custom Models

- `library.json` lists the built-in model and downloadable/trainable Colab packs (such as `tarlai-leaf-v1` Core 17 Field + Lab, Tomato Specialist 10, and the MobileNetV3 UNet leaf cut-out segmenter).
- Users can train their own model in Google Colab (`ai/tarlai_train_colab.ipynb`) or locally (`ai/`), export `leaf.onnx` + `leaf.json`, and import both files in **Settings → Model Library**.
- `app/web/js/models.js` (`ModelLib`) validates imported `.onnx` and `.json` files, stores them locally in browser IndexedDB (`tarlai-models`), persists the selected model ID in `Settings` (`aiModel`), and works offline under both `http://` and single-file `file://` bundles (`window.assetUrl`).
