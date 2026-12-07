"""
Step 2 for the leaf cut-out model: train a fast MobileNetV3-Small UNet/FPN segmenter.

    python ai/seg/train.py --cache /path/to/seg_cache --out ai/checkpoints --epochs 12

Reads pv.npz (leaf photos + binary masks) and tex.npz (soil/bark/stone/concrete textures)
from ai/seg/prepare.py. During training, each leaf is randomly scaled, flipped, rotated,
and pasted onto a random texture so the network learns to separate real leaves from dirt
and outdoor clutter.

Evaluates mean IoU on the held-out `test` split every epoch and saves <out>/leafseg.pt.
"""

import argparse
import os
import time

import numpy as np
from PIL import Image
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision
from torchvision.transforms import v2 as T
from torchvision.transforms.v2 import functional as TF

SIZE = 256
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


class DWSepConv(nn.Module):
    """Lightweight depthwise-separable 3x3 conv block for the decoder."""

    def __init__(self, channels):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(channels, channels, 3, padding=1, groups=channels, bias=False),
            nn.BatchNorm2d(channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels, channels, 1, bias=False),
            nn.BatchNorm2d(channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.block(x)


class LeafSegNet(nn.Module):
    """MobileNetV3-Small encoder + lightweight FPN/UNet decoder -> 1x1xHxW leaf logits."""

    def __init__(self, pretrained=True, decoder_ch=48):
        super().__init__()
        weights = torchvision.models.MobileNet_V3_Small_Weights.DEFAULT if pretrained else None
        feats = torchvision.models.mobilenet_v3_small(weights=weights).features

        # Group MobileNetV3-Small blocks at spatial strides 2, 4, 8, 16, 32.
        self.enc1 = feats[0:1]   # 1/2  -> 16 ch
        self.enc2 = feats[1:2]   # 1/4  -> 16 ch
        self.enc3 = feats[2:4]   # 1/8  -> 24 ch
        self.enc4 = feats[4:9]   # 1/16 -> 48 ch
        self.enc5 = feats[9:13]  # 1/32 -> 576 ch

        # Lateral 1x1 projections compress every encoder scale to a uniform width.
        self.lat5 = nn.Conv2d(576, decoder_ch, 1, bias=False)
        self.lat4 = nn.Conv2d(48, decoder_ch, 1, bias=False)
        self.lat3 = nn.Conv2d(24, decoder_ch, 1, bias=False)
        self.lat2 = nn.Conv2d(16, decoder_ch, 1, bias=False)
        self.lat1 = nn.Conv2d(16, decoder_ch, 1, bias=False)

        # Top-down refinement blocks (explicit scale_factor=2 exports cleanly to ONNX Resize).
        self.up4 = DWSepConv(decoder_ch)
        self.up3 = DWSepConv(decoder_ch)
        self.up2 = DWSepConv(decoder_ch)
        self.up1 = DWSepConv(decoder_ch)
        self.head = nn.Sequential(
            DWSepConv(decoder_ch),
            nn.Conv2d(decoder_ch, 1, 1),
        )

    def forward(self, x):
        c1 = self.enc1(x)
        c2 = self.enc2(c1)
        c3 = self.enc3(c2)
        c4 = self.enc4(c3)
        c5 = self.enc5(c4)

        p5 = self.lat5(c5)
        p4 = self.up4(F.interpolate(p5, scale_factor=2.0, mode="bilinear", align_corners=False) + self.lat4(c4))
        p3 = self.up3(F.interpolate(p4, scale_factor=2.0, mode="bilinear", align_corners=False) + self.lat3(c3))
        p2 = self.up2(F.interpolate(p3, scale_factor=2.0, mode="bilinear", align_corners=False) + self.lat2(c2))
        p1 = self.up1(F.interpolate(p2, scale_factor=2.0, mode="bilinear", align_corners=False) + self.lat1(c1))
        out = F.interpolate(p1, scale_factor=2.0, mode="bilinear", align_corners=False)
        return self.head(out)


class LeafCompositeDataset(torch.utils.data.Dataset):
    """Composites PlantVillage leaves + masks onto random background textures."""

    def __init__(self, x, m, tex, train=True):
        self.x = x
        self.m = m
        self.tex = tex
        self.train = train
        self.normalize = T.Normalize(MEAN, STD)
        self.jitter = T.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.25, hue=0.03)

    def __len__(self):
        return len(self.x)

    def _pick_background(self, idx, rng):
        if self.tex is not None and len(self.tex) > 0:
            ti = int(rng.integers(0, len(self.tex))) if self.train else (idx % len(self.tex))
            bg = self.tex[ti]
            th, tw = bg.shape[:2]
            if self.train and th > SIZE and tw > SIZE:
                y0 = int(rng.integers(0, th - SIZE + 1))
                x0 = int(rng.integers(0, tw - SIZE + 1))
                crop = bg[y0:y0 + SIZE, x0:x0 + SIZE]
                if rng.random() < 0.5:
                    crop = crop[:, ::-1]
                if rng.random() < 0.5:
                    crop = crop[::-1, :]
                return crop.copy()
            return np.asarray(Image.fromarray(bg).resize((SIZE, SIZE), Image.BILINEAR), dtype=np.uint8)
        # Fallback if no textures are provided: neutral dark-grey field tone
        tone = int(rng.integers(30, 140)) if self.train else 80
        return np.full((SIZE, SIZE, 3), tone, dtype=np.uint8)

    def __getitem__(self, idx):
        rng = np.random.default_rng() if self.train else np.random.default_rng(idx + 12345)
        leaf = torch.from_numpy(self.x[idx]).permute(2, 0, 1)                 # 3 x 256 x 256 uint8
        mask = torch.from_numpy(self.m[idx]).unsqueeze(0).float()             # 1 x 256 x 256 float 0/1

        if self.train:
            if rng.random() < 0.5:
                leaf = TF.horizontal_flip(leaf)
                mask = TF.horizontal_flip(mask)
            if rng.random() < 0.5:
                leaf = TF.vertical_flip(leaf)
                mask = TF.vertical_flip(mask)
            angle = float(rng.uniform(-180.0, 180.0))
            scale = float(rng.uniform(0.55, 1.12))
            tx = int(rng.uniform(-24, 24))
            ty = int(rng.uniform(-24, 24))
            leaf = TF.affine(leaf, angle=angle, translate=[tx, ty], scale=scale, shear=[0.0, 0.0],
                             interpolation=TF.InterpolationMode.BILINEAR, fill=0)
            mask = TF.affine(mask, angle=angle, translate=[tx, ty], scale=scale, shear=[0.0, 0.0],
                             interpolation=TF.InterpolationMode.BILINEAR, fill=0.0)

        # Keep 15% original PlantVillage backdrop during training so studio/paper backgrounds also work.
        use_tex = (not self.train) or (rng.random() < 0.85)
        if use_tex:
            bg_np = self._pick_background(idx, rng)
            bg = torch.from_numpy(bg_np).permute(2, 0, 1).float() / 255.0
            fg = leaf.float() / 255.0
            alpha = mask.clamp(0.0, 1.0)
            img = fg * alpha + bg * (1.0 - alpha)
        else:
            img = leaf.float() / 255.0

        if self.train:
            img = self.jitter(img)

        target = (mask > 0.5).float()
        return self.normalize(img), target


def bce_dice_loss(logits, targets):
    bce = F.binary_cross_entropy_with_logits(logits, targets)
    probs = torch.sigmoid(logits)
    inter = (probs * targets).sum(dim=(1, 2, 3))
    union = probs.sum(dim=(1, 2, 3)) + targets.sum(dim=(1, 2, 3))
    dice = 1.0 - (2.0 * inter + 1e-6) / (union + 1e-6)
    return bce + dice.mean()


@torch.no_grad()
def evaluate_iou(model, loader, device):
    model.eval()
    inter_sum = 0.0
    union_sum = 0.0
    for xb, yb in loader:
        xb = xb.to(device)
        yb = yb.to(device)
        preds = (torch.sigmoid(model(xb)) >= 0.5).float()
        inter_sum += (preds * yb).sum().item()
        union_sum += ((preds + yb) > 0.5).float().sum().item()
    return inter_sum / max(union_sum, 1.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", required=True, help="folder with pv.npz and tex.npz from ai/seg/prepare.py")
    ap.add_argument("--out", default="ai/checkpoints", help="where to save leafseg.pt")
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    torch.manual_seed(0)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training LeafSegNet on {device}", flush=True)

    pv = np.load(os.path.join(args.cache, "pv.npz"))
    x, m, is_test = pv["x"], pv["m"], pv["test"].astype(bool)
    tex_path = os.path.join(args.cache, "tex.npz")
    tex = np.load(tex_path)["t"] if os.path.exists(tex_path) else None

    train_ds = LeafCompositeDataset(x[~is_test], m[~is_test], tex, train=True)
    test_ds = LeafCompositeDataset(x[is_test], m[is_test], tex, train=False)
    workers = min(4, os.cpu_count() or 2)
    train_loader = torch.utils.data.DataLoader(
        train_ds, batch_size=args.batch, shuffle=True, num_workers=workers, drop_last=True
    )
    test_loader = torch.utils.data.DataLoader(
        test_ds, batch_size=args.batch, shuffle=False, num_workers=workers
    )

    model = LeafSegNet(pretrained=True).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=args.lr, total_steps=args.epochs * max(1, len(train_loader)), pct_start=0.15
    )

    best_iou = -1.0
    ckpt_path = os.path.join(args.out, "leafseg.pt")

    for epoch in range(1, args.epochs + 1):
        model.train()
        t0, seen, loss_sum = time.time(), 0, 0.0
        for step, (xb, yb) in enumerate(train_loader):
            xb, yb = xb.to(device), yb.to(device)
            logits = model(xb)
            loss = bce_dice_loss(logits, yb)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            seen += len(xb)
            loss_sum += loss.item() * len(xb)
            if step % 50 == 0:
                print(f"  epoch {epoch} step {step}/{len(train_loader)} loss {loss_sum / seen:.4f}", flush=True)

        iou = evaluate_iou(model, test_loader, device)
        print(f"epoch {epoch}: loss {loss_sum / max(seen, 1):.4f} | test IoU {iou:.4f} | {time.time() - t0:.1f}s", flush=True)
        if iou >= best_iou:
            best_iou = iou
            torch.save(
                {"model": model.state_dict(), "epoch": epoch, "iou": iou, "size": SIZE, "mean": MEAN, "std": STD},
                ckpt_path,
            )


if __name__ == "__main__":
    main()
