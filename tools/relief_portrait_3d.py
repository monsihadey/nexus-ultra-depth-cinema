#!/usr/bin/env python3
"""Reusable 3D Sculptural Facial Relief + Near-Camera Bokeh Motes module.

Combines Depth-Anything-V2 monocular depth maps with hole-free cv2.remap parallax
and Sobel micro-normal directional light modulation so RGBA hero portraits actually
turn in sculptural 3D during wide +/-11-14 deg camera orbits and Hitchcock Dolly-Zooms.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Optional, Sequence, Tuple

import cv2
import numpy as np

from camera_rig_3d import PinholeCamera3D, project_plane_point


def compute_portrait_depth_map(
    rgba_path: str | Path,
    model_id: str = "depth-anything/Depth-Anything-V2-Small-hf",
    local_files_only: bool = True,
    alpha_thresh: float = 0.25,
    dilate_sigma: float = 9.0,
) -> np.ndarray:
    """Compute a normalized [0..1] foreground-dilated depth map for an RGBA cutout."""
    import torch
    from PIL import Image
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation

    im_rgba = cv2.imread(str(rgba_path), cv2.IMREAD_UNCHANGED)
    if im_rgba is None or im_rgba.shape[2] < 4:
        raise ValueError(f"Expected readable RGBA image at {rgba_path}")
    h, w = im_rgba.shape[:2]
    a = im_rgba[..., 3:4].astype(np.float32) / 255.0
    rgb_bg = cv2.cvtColor(im_rgba[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32) * a + 35.0 * (1.0 - a)
    pil_im = Image.fromarray(np.clip(rgb_bg, 0, 255).astype(np.uint8))

    proc = AutoImageProcessor.from_pretrained(model_id, local_files_only=local_files_only)
    model = AutoModelForDepthEstimation.from_pretrained(model_id, local_files_only=local_files_only).eval()
    with torch.no_grad():
        pred = model(**proc(images=pil_im, return_tensors="pt")).predicted_depth
    d = torch.nn.functional.interpolate(
        pred.unsqueeze(1), size=(h, w), mode="bicubic", align_corners=False
    )[0, 0].numpy().astype(np.float32)

    fg = a[..., 0] > alpha_thresh
    p2, p98 = np.percentile(d[fg], [2, 98])
    d_norm = np.clip((d - p2) / max(1e-6, p98 - p2), 0.0, 1.0)
    # Dilate FG depth softly across alpha boundary so remapped edge pixels never tear to 0
    num = cv2.GaussianBlur(np.where(fg, d_norm, 0.0), (0, 0), dilate_sigma)
    den = np.maximum(1e-4, cv2.GaussianBlur(fg.astype(np.float32), (0, 0), dilate_sigma))
    return np.where(fg, d_norm, num / den).astype(np.float32)


def warp_relief_portrait_3d(
    pm_rgba: np.ndarray,
    depth_norm: np.ndarray,
    yaw_deg: float,
    pitch_deg: float,
    relief_px: float = 28.0,
    neutral_depth: float = 0.44,
    smooth_sigma: float = 3.6,
    light_dir_x: float = -0.65,
    shade_range: Tuple[float, float] = (0.90, 1.12),
) -> np.ndarray:
    """Apply hole-free 3D relief parallax & directional normal shade to a premultiplied RGBA portrait.

    Apply AFTER Rigid MLS puppet-pin acting (rig_hero_portrait_mls) and BEFORE
    projection through PinholeCamera3D (warp_card_3d).
    """
    h, w = pm_rgba.shape[:2]
    d_sm = cv2.GaussianBlur(depth_norm.astype(np.float32), (0, 0), smooth_sigma)
    rel = (d_sm - neutral_depth).astype(np.float32)
    dx = (-math.radians(yaw_deg) * (relief_px * 3.1)) * rel
    dy = (-math.radians(pitch_deg) * (relief_px * 1.9)) * rel

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    out = cv2.remap(
        pm_rgba,
        (xx - dx).astype(np.float32),
        (yy - dy).astype(np.float32),
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )
    gx = cv2.Sobel(d_sm, cv2.CV_32F, 1, 0, ksize=3)
    turn_bias = float(np.clip(yaw_deg / 14.0, -1.0, 1.0))
    shade = np.clip(1.0 + gx * (0.14 * light_dir_x - 0.16 * turn_bias), shade_range[0], shade_range[1])[..., None]
    out_rgb = np.clip(out[..., :3] * shade, 0.0, out[..., 3:4])
    return np.concatenate([out_rgb, out[..., 3:4]], axis=2).astype(np.float32)


def render_near_bokeh_motes(
    w: int,
    h: int,
    cam: PinholeCamera3D,
    t: float,
    seed: int = 901,
    tint: Sequence[float] = (0.98, 0.88, 0.72),
    count: int = 22,
    z_range: Tuple[float, float] = (1.05, 1.65),
    radius_range: Tuple[float, float] = (4.5, 9.5),
    strength: float = 0.24,
) -> np.ndarray:
    """Render large soft out-of-focus foreground dust motes sweeping rapidly past the lens."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    for _ in range(count):
        xw = float(rng.uniform(-1.3, 1.3)) + math.sin(
            t * float(rng.uniform(0.35, 0.70)) + float(rng.uniform(0.0, math.tau))
        ) * 0.08
        yw = float(rng.uniform(-0.7, 0.7)) - (t * float(rng.uniform(0.025, 0.065)) % 1.4) + 0.7
        if yw < -0.7:
            yw += 1.4
        zw = float(rng.uniform(z_range[0], z_range[1]))
        sx, sy, _ = project_plane_point(cam, xw, yw, zw, w, h)
        if -40 <= sx <= w + 40 and -40 <= sy <= h + 40:
            rad = int(np.clip(float(rng.uniform(radius_range[0], radius_range[1])) * (1.25 / zw), 4, 15))
            alpha = float(rng.uniform(0.28, 0.65)) * strength
            y0, y1 = max(0, int(sy) - rad * 2), min(h, int(sy) + rad * 2 + 1)
            x0, x1 = max(0, int(sx) - rad * 2), min(w, int(sx) + rad * 2 + 1)
            if y1 > y0 and x1 > x0:
                yy, xx = np.mgrid[y0:y1, x0:x1]
                r2 = ((xx - sx) ** 2 + (yy - sy) ** 2) / float(rad ** 2)
                out[y0:y1, x0:x1] = np.maximum(out[y0:y1, x0:x1], np.exp(-r2 * 1.4) * alpha)
    return out[..., None] * np.array(tint, dtype=np.float32)


def _self_test() -> None:
    pm = np.zeros((160, 120, 4), dtype=np.float32)
    cv2.circle(pm, (60, 75), 38, (0.8, 0.65, 0.5, 1.0), -1)
    yy, xx = np.mgrid[0:160, 0:120].astype(np.float32)
    d = np.clip(1.0 - np.hypot(xx - 60.0, yy - 75.0) / 42.0, 0.0, 1.0)
    w_pos = warp_relief_portrait_3d(pm, d, yaw_deg=12.0, pitch_deg=-3.0, relief_px=18.0)
    w_neg = warp_relief_portrait_3d(pm, d, yaw_deg=-12.0, pitch_deg=3.0, relief_px=18.0)
    assert w_pos.shape == pm.shape and np.isfinite(w_pos).all()
    assert float(np.abs(w_pos - w_neg).mean()) > 0.01
    cam = PinholeCamera3D(x=0.0, y=0.0, z=0.0, yaw_deg=0.0, pitch_deg=0.0, focal_mm=36.0, focal_ref_mm=36.0)
    motes = render_near_bokeh_motes(320, 180, cam, t=1.2, count=12)
    assert motes.shape == (180, 320, 3) and np.isfinite(motes).all() and motes.max() > 0.0
    print("SELF-TEST PASS: relief_portrait_3d verified OK!")


if __name__ == "__main__":
    _self_test()
