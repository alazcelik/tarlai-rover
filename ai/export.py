"""
Step 3: turn a trained PyTorch checkpoint into leaf.onnx + leaf.json for the app.

    python ai/export.py --ckpt ai/checkpoints/last.pt --out app/web/models
    python ai/export.py --ckpt ai/checkpoints/last.pt --out app/web/models --quantize

Exports a single self-contained ONNX file (no external .data sidecar, so users can upload
one .onnx + one .json file into tarlAI's Model Library), writes leaf.json with preprocessing
details (mask=True because train.py learns on black-background leaf cut-outs), and verifies
the exported model with a forward pass in onnxruntime.
"""

import argparse
import inspect
import json
import os
import sys
import tempfile

import numpy as np
import onnx
import onnxruntime as ort
import torch
import torch.nn as nn

# Make sibling modules (classes.py, train.py) importable when invoked from repo root.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from classes import CLASSES, MEAN, SIZE, STD  # noqa: E402
from train import build_model  # noqa: E402


EXPORT_FIELDS = ("key", "crop", "name", "tr", "healthy", "advice", "advice_tr")


def _load_checkpoint(ckpt_path):
    """Load checkpoint dict safely across PyTorch versions."""
    try:
        ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    except TypeError:
        ckpt = torch.load(ckpt_path, map_location="cpu")

    if isinstance(ckpt, dict) and "model" in ckpt:
        state_dict = ckpt["model"]
        meta = ckpt
    else:
        state_dict = ckpt
        meta = {}
    return state_dict, meta


def _resolve_classes(meta):
    """Match checkpoint keys/classes to metadata entries for leaf.json."""
    if isinstance(meta.get("classes"), list) and meta["classes"]:
        return meta["classes"]
    keys = meta.get("keys")
    if keys:
        by_key = {c["key"]: c for c in CLASSES}
        if all(k in by_key for k in keys):
            return [by_key[k] for k in keys]
    return CLASSES


def export_model(ckpt_path, out_dir, quantize=False, model_id=None, model_name=None):
    os.makedirs(out_dir, exist_ok=True)
    state_dict, meta = _load_checkpoint(ckpt_path)
    classes = _resolve_classes(meta)

    model = build_model(pretrained=False)
    # Support custom class counts (e.g. tomato_only or all_38 packs from Colab) while defaulting to CLASSES.
    if len(classes) != model.classifier[3].out_features:
        model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(classes))
    model.load_state_dict(state_dict)
    model.eval()

    dummy = torch.randn(1, 3, SIZE, SIZE, dtype=torch.float32)
    onnx_path = os.path.join(out_dir, "leaf.onnx")
    json_path = os.path.join(out_dir, "leaf.json")

    with tempfile.TemporaryDirectory() as tmpdir:
        raw_onnx = os.path.join(tmpdir, "leaf_fp32.onnx")
        export_kwargs = dict(
            opset_version=17,
            do_constant_folding=True,
            input_names=["input"],
            output_names=["logits"],
            dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}},
        )
        # Keep the classic TorchScript ONNX exporter when PyTorch 2.5+ exposes dynamo=True,
        # because opset 17 + MobileNetV3 exports cleanly and reliably with it.
        if "dynamo" in inspect.signature(torch.onnx.export).parameters:
            export_kwargs["dynamo"] = False

        torch.onnx.export(model, dummy, raw_onnx, **export_kwargs)

        # Inline any external tensor files so leaf.onnx is always a single self-contained file.
        proto = onnx.load(raw_onnx, load_external_data=True)
        onnx.checker.check_model(proto)
        single_onnx = os.path.join(tmpdir, "leaf_single.onnx")
        onnx.save_model(proto, single_onnx, save_as_external_data=False)

        if quantize:
            from onnxruntime.quantization import QuantType, quantize_dynamic

            # Pre-process shape inference where possible, then quantize weights to uint8
            # (QUInt8 is much better supported in onnxruntime-web WASM than signed int8 ConvInteger).
            quantize_dynamic(single_onnx, onnx_path, weight_type=QuantType.QUInt8)
        else:
            onnx.save_model(onnx.load(single_onnx), onnx_path, save_as_external_data=False)

    leaf_meta = {
        "model": model_id or meta.get("model_id") or "tarlai-leaf-v1",
        "name": model_name or meta.get("model_name") or f"tarlAI Leaf Classifier ({len(classes)} classes)",
        "version": "1.0",
        "input": {
            "size": SIZE,
            "mean": list(MEAN),
            "std": list(STD),
            "layout": "NCHW",
            "resize": "center-crop",
            "mask": True,
        },
        "classes": [{k: c[k] for k in EXPORT_FIELDS} for c in classes],
    }
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(leaf_meta, fh, indent=2, ensure_ascii=False)

    # Sanity check in onnxruntime: confirm the exported file loads and produces [1, num_classes].
    sess = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
    inp_name = sess.get_inputs()[0].name
    out_name = sess.get_outputs()[0].name
    logits = sess.run([out_name], {inp_name: np.zeros((1, 3, SIZE, SIZE), dtype=np.float32)})[0]
    expected_shape = (1, len(classes))
    assert tuple(logits.shape) == expected_shape, f"Expected {expected_shape}, got {logits.shape}"

    size_mb = os.path.getsize(onnx_path) / 1e6
    print(f"Exported {onnx_path} ({size_mb:.2f} MB) and {json_path} ({len(classes)} classes)")
    print(f"Sanity check passed: {inp_name} -> {out_name} shape {tuple(logits.shape)}")
    return onnx_path, json_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ckpt", default="ai/checkpoints/last.pt", help="path to trained .pt checkpoint")
    ap.add_argument("--out", default="app/web/models", help="output directory for leaf.onnx and leaf.json")
    ap.add_argument("--quantize", action="store_true", help="apply dynamic uint8 weight quantization")
    ap.add_argument("--model-id", default=None, help="override model identifier in leaf.json")
    ap.add_argument("--model-name", default=None, help="override display name in leaf.json")
    args = ap.parse_args()
    export_model(args.ckpt, args.out, quantize=args.quantize, model_id=args.model_id, model_name=args.model_name)


if __name__ == "__main__":
    main()
