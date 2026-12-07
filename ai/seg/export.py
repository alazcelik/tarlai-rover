"""
Step 3 for the leaf cut-out model: export leafseg.pt to leafseg.onnx + leafseg.json.

    python ai/seg/export.py --ckpt ai/checkpoints/leafseg.pt --out app/web/models
    python ai/seg/export.py --ckpt ai/checkpoints/leafseg.pt --out app/web/models --quantize

Produces a single self-contained ONNX segmentation model (input 1x3x256x256 -> 1x1x256x256
logits) plus leafseg.json metadata, and checks the exported file in onnxruntime.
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

# Make sibling train.py importable regardless of current working directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from train import MEAN, SIZE, STD, LeafSegNet  # noqa: E402


def _load_checkpoint(ckpt_path):
    try:
        ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    except TypeError:
        ckpt = torch.load(ckpt_path, map_location="cpu")
    if isinstance(ckpt, dict) and "model" in ckpt:
        return ckpt["model"], ckpt
    return ckpt, {}


def export_segmenter(ckpt_path, out_dir, quantize=False):
    os.makedirs(out_dir, exist_ok=True)
    state_dict, meta = _load_checkpoint(ckpt_path)

    model = LeafSegNet(pretrained=False)
    model.load_state_dict(state_dict)
    model.eval()

    size = int(meta.get("size", SIZE))
    mean = list(meta.get("mean", MEAN))
    std = list(meta.get("std", STD))

    dummy = torch.randn(1, 3, size, size, dtype=torch.float32)
    onnx_path = os.path.join(out_dir, "leafseg.onnx")
    json_path = os.path.join(out_dir, "leafseg.json")

    with tempfile.TemporaryDirectory() as tmpdir:
        raw_onnx = os.path.join(tmpdir, "leafseg_fp32.onnx")
        export_kwargs = dict(
            opset_version=17,
            do_constant_folding=True,
            input_names=["input"],
            output_names=["mask"],
            dynamic_axes={"input": {0: "batch"}, "mask": {0: "batch"}},
        )
        if "dynamo" in inspect.signature(torch.onnx.export).parameters:
            export_kwargs["dynamo"] = False

        torch.onnx.export(model, dummy, raw_onnx, **export_kwargs)

        proto = onnx.load(raw_onnx, load_external_data=True)
        onnx.checker.check_model(proto)
        single_onnx = os.path.join(tmpdir, "leafseg_single.onnx")
        onnx.save_model(proto, single_onnx, save_as_external_data=False)

        if quantize:
            from onnxruntime.quantization import QuantType, quantize_dynamic

            quantize_dynamic(single_onnx, onnx_path, weight_type=QuantType.QUInt8)
        else:
            onnx.save_model(onnx.load(single_onnx), onnx_path, save_as_external_data=False)

    seg_meta = {
        "model": "tarlai-leafseg-v1",
        "name": "Leaf Cut-Out Model (MobileNetV3 UNet)",
        "version": "1.0",
        "task": "segmentation",
        "input": {
            "size": size,
            "mean": mean,
            "std": std,
            "layout": "NCHW",
            "resize": "stretch",
        },
        "output": {
            "type": "logits",
            "threshold": 0.5,
            "classes": ["background", "leaf"],
        },
    }
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(seg_meta, fh, indent=2, ensure_ascii=False)

    sess = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
    inp_name = sess.get_inputs()[0].name
    out_name = sess.get_outputs()[0].name
    mask_logits = sess.run([out_name], {inp_name: np.zeros((1, 3, size, size), dtype=np.float32)})[0]
    expected_shape = (1, 1, size, size)
    assert tuple(mask_logits.shape) == expected_shape, f"Expected {expected_shape}, got {mask_logits.shape}"

    size_mb = os.path.getsize(onnx_path) / 1e6
    print(f"Exported {onnx_path} ({size_mb:.2f} MB) and {json_path}")
    print(f"Sanity check passed: {inp_name} -> {out_name} shape {tuple(mask_logits.shape)}")
    return onnx_path, json_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ckpt", default="ai/checkpoints/leafseg.pt", help="path to trained leafseg.pt")
    ap.add_argument("--out", default="app/web/models", help="output directory for leafseg.onnx and leafseg.json")
    ap.add_argument("--quantize", action="store_true", help="apply dynamic uint8 weight quantization")
    args = ap.parse_args()
    export_segmenter(args.ckpt, args.out, quantize=args.quantize)


if __name__ == "__main__":
    main()
