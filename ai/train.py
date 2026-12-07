"""
Step 2: teach a small neural network to recognise leaf diseases.

    python ai/train.py --cache /path/to/cache --out ai/checkpoints --epochs 8

Starts from MobileNetV3-Small trained on ImageNet (it already knows edges, colours and textures)
and only has to learn our 17 leaf classes. This is called fine-tuning, and it works on a normal
CPU: about 4 minutes per epoch on a 4-core machine.

Saves <out>/last.pt after every epoch, so you can stop it early and still export.
"""

import argparse
import os
import time

import numpy as np
import torch
import torch.nn as nn
import torchvision
from torchvision.transforms import v2 as T

from classes import CLASSES, MEAN, SIZE, STD

FIELD_WEIGHT = 3.0   # PlantDoc field photos are rare (about 1 in 10), so we show each one 3x as often


def build_model(pretrained=True):
    """MobileNetV3-Small with a new last layer that has one output per class."""
    weights = torchvision.models.MobileNet_V3_Small_Weights.DEFAULT if pretrained else None
    model = torchvision.models.mobilenet_v3_small(weights=weights)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(CLASSES))
    return model


# Random changes to every training picture, so the model learns "the disease" and not "this exact photo".
# Kept light: leaves can be any way round, light changes outdoors, cameras are a bit blurry.
AUGMENT = T.Compose([
    T.RandomResizedCrop(SIZE, scale=(0.45, 1.0), ratio=(0.8, 1.25), antialias=True),
    T.RandomHorizontalFlip(),
    T.RandomVerticalFlip(),
    T.RandomApply([T.RandomRotation(25)], p=0.3),
    T.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.25, hue=0.03),
    T.RandomApply([T.GaussianBlur(5, sigma=(0.1, 1.5))], p=0.2),
])
NORMALIZE = T.Normalize(MEAN, STD)


class Pictures(torch.utils.data.Dataset):
    def __init__(self, x, y, train):
        self.x, self.y, self.train = x, y, train

    def __len__(self):
        return len(self.y)

    def __getitem__(self, i):
        img = torch.from_numpy(self.x[i]).permute(2, 0, 1)          # HWC -> CHW, still 0..255
        img = AUGMENT(img) if self.train else T.functional.resize(img, [SIZE, SIZE], antialias=True)
        return NORMALIZE(img.float() / 255.0), int(self.y[i])


def load(cache, name):
    path = os.path.join(cache, name + ".npz")
    if not os.path.exists(path):
        return None
    d = np.load(path)
    return d["x"], d["y"]


@torch.no_grad()
def accuracy(model, data):
    model.eval()
    loader = torch.utils.data.DataLoader(Pictures(*data, train=False), batch_size=64)
    right = total = 0
    for xb, yb in loader:
        right += (model(xb).argmax(1) == yb).sum().item()
        total += len(yb)
    return right / max(total, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", default="ai/checkpoints")
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--batch", type=int, default=48)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    torch.manual_seed(0)
    torch.set_num_threads(os.cpu_count() or 4)

    x, y = load(args.cache, "train")
    test_pv, test_pd = load(args.cache, "test_pv"), load(args.cache, "test_pd")

    # Every class should be seen about equally often, even small ones (potato healthy has only 120 photos).
    counts = np.bincount(y, minlength=len(CLASSES)).astype(float)
    weights = 1.0 / counts[y]
    field = np.load(os.path.join(args.cache, "train.npz"))["field"]
    weights[field] *= FIELD_WEIGHT
    sampler = torch.utils.data.WeightedRandomSampler(torch.tensor(weights), num_samples=len(y), replacement=True)
    loader = torch.utils.data.DataLoader(Pictures(x, y, train=True), batch_size=args.batch, sampler=sampler,
                                         num_workers=2, persistent_workers=True, drop_last=True)

    model = build_model()
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=args.epochs * len(loader),
                                                pct_start=0.15)
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.1)   # a little humility: never 100 % sure

    for epoch in range(1, args.epochs + 1):
        model.train()
        start, seen, loss_sum, right = time.time(), 0, 0.0, 0
        for step, (xb, yb) in enumerate(loader):
            out = model(xb)
            loss = loss_fn(out, yb)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            seen += len(yb)
            loss_sum += loss.item() * len(yb)
            right += (out.argmax(1) == yb).sum().item()
            if step % 50 == 0:
                print(f"  epoch {epoch} step {step}/{len(loader)} loss {loss_sum / seen:.3f}", flush=True)
        torch.save({"model": model.state_dict(), "keys": [c["key"] for c in CLASSES], "epoch": epoch},
                   os.path.join(args.out, "last.pt"))
        msg = f"epoch {epoch}: train loss {loss_sum / seen:.3f} train acc {right / seen:.3f}"
        msg += f" | lab test {accuracy(model, test_pv):.3f}"
        if test_pd is not None:
            msg += f" | field test {accuracy(model, test_pd):.3f}"
        print(msg + f" | {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
