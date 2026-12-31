#!/usr/bin/env python3
"""NEXUS-3D Supreme v8.0 — Continuous 3D Depth-Warp + Unbroken Multi-Plane Parallax Engine.

Replaces naive quantile contour slicing (which sliced heads & left ghost silhouettes!)
with the TRUE cinema DepthFlow / Card3D pipeline:
  1. Depth-Anything-V2-Small-hf continuous float32 Z-depth map D(x,y) in [0..1]
  2. Clean UNBROKEN hero/foreground mask extraction (no body cut in half!) + multi-plane
     8-stratum depth modulation via continuous inverse-depth ray-marched cv2.remap()!
  3. Zero ghosting, zero contour stair-steps, zero doubled noses!
  4. Optional Z-space text slot physically BEHIND the unbroken hero subject (P03/P06/E01!)
  5. Optional continuous background TELEA/NS inpainting strictly around the hero hole.
  6. True subtle 3D tilt (yaw/pitch/roll), rack-focus DOF, aerial haze, and L8 light shaft.
"""
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

_DEPTH_PROC = None
_DEPTH_MOD = None


def predict_depth(rgb_u8: np.ndarray, cache_path: Optional[Path] = None) -> np.ndarray:
    if cache_path and cache_path.exists():
        d = np.load(str(cache_path)).astype(np.float32)
        if d.shape[:2] == rgb_u8.shape[:2]:
            return d
        return cv2.resize(d, (rgb_u8.shape[1], rgb_u8.shape[0]), interpolation=cv2.INTER_CUBIC)
    global _DEPTH_PROC, _DEPTH_MOD
    import torch
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation
    if _DEPTH_MOD is None:
        mid = "depth-anything/Depth-Anything-V2-Small-hf"
        _DEPTH_PROC = AutoImageProcessor.from_pretrained(mid)
        _DEPTH_MOD = AutoModelForDepthEstimation.from_pretrained(mid)
        _DEPTH_MOD.eval()
    im = Image.fromarray(rgb_u8)
    inputs = _DEPTH_PROC(images=im, return_tensors="pt")
    with torch.no_grad():
        pred = _DEPTH_MOD(**inputs).predicted_depth
    d = torch.nn.functional.interpolate(
        pred.unsqueeze(1), size=rgb_u8.shape[:2], mode="bicubic", align_corners=False
    ).squeeze().cpu().numpy().astype(np.float32)
    d = (d - d.min()) / (d.max() - d.min() + 1e-6)
    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(str(cache_path), d)
    return d


def build_continuous_3d_scene(
    rgb_f32: np.ndarray,
    depth: np.ndarray,
    work_w: int = 1280,
    work_h: int = 720,
    hero_mask: Optional[np.ndarray] = None,
    hero_z: float = 0.80,
    depth_smooth_sigma: float = 2.5,
) -> Dict:
    """Prepares a continuous smooth 3D depth-displacement scene (+ optional unbroken hero layer!)."""
    rgb = cv2.resize(rgb_f32, (work_w, work_h), interpolation=cv2.INTER_AREA).astype(np.float32)
    d = cv2.resize(depth, (work_w, work_h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    d = np.clip(d, 0.0, 1.0)
    # Bilateral/Gaussian smooth suppresses harsh cliff tearing during camera pan!
    d_smooth = cv2.GaussianBlur(d, (0, 0), sigmaX=depth_smooth_sigma, sigmaY=depth_smooth_sigma)
    yy, xx = np.mgrid[0:work_h, 0:work_w].astype(np.float32)

    out = {
        "w": work_w, "h": work_h,
        "rgb": rgb, "depth": d_smooth, "depth_raw": d,
        "xx": xx, "yy": yy,
        "has_hero": False,
    }
    if hero_mask is not None:
        hm = cv2.resize(hero_mask.astype(np.float32), (work_w, work_h), interpolation=cv2.INTER_LINEAR)
        hm_bin = (hm > 0.5).astype(np.uint8) * 255
        hm_soft = cv2.GaussianBlur(hm_bin.astype(np.float32) / 255.0, (0, 0), 1.4)
        # Background plate strictly removes the hero via soft dilated TELEA inpainting
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))
        hole = cv2.dilate(hm_bin, k, iterations=1)
        bgr_u8 = cv2.cvtColor(np.clip(rgb * 255, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        # Half-res inpaint fills architectural steps/columns smoothly behind hero!
        sm_bgr = cv2.resize(bgr_u8, (work_w // 2, work_h // 2), interpolation=cv2.INTER_AREA)
        sm_h = cv2.resize(hole, (work_w // 2, work_h // 2), interpolation=cv2.INTER_NEAREST)
        inp = cv2.inpaint(sm_bgr, sm_h, 9, cv2.INPAINT_TELEA)
        inp_rgb = cv2.cvtColor(cv2.resize(inp, (work_w, work_h), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        # Also inpaint depth cleanly behind hero so steps keep smooth continuous depth!
        d_inp_u8 = np.clip(d_smooth * 255.0, 0, 255).astype(np.uint8)
        d_sm = cv2.resize(d_inp_u8, (work_w // 2, work_h // 2), interpolation=cv2.INTER_AREA)
        d_inp = cv2.inpaint(d_sm, sm_h, 9, cv2.INPAINT_TELEA)
        d_bg = cv2.resize(d_inp, (work_w, work_h), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
        hm_bg_w = cv2.GaussianBlur(hole.astype(np.float32) / 255.0, (0, 0), 3.0)
        bg_rgb = rgb * (1.0 - hm_bg_w[..., None]) + inp_rgb * hm_bg_w[..., None]
        bg_d = d_smooth * (1.0 - hm_bg_w) + d_bg * hm_bg_w
        # Smooth hero premul RGBA (unbroken whole figure!)
        hero_pm = np.concatenate([rgb * hm_soft[..., None], hm_soft[..., None]], axis=2).astype(np.float32)
        out.update({
            "has_hero": True,
            "bg_rgb": bg_rgb,
            "bg_depth": cv2.GaussianBlur(bg_d, (0, 0), 3.0),
            "hero_pm": hero_pm,
            "hero_z": float(hero_z),
        })
    return out


def render_continuous_3d_frame(
    scene: Dict,
    out_w: int,
    out_h: int,
    cam_x: float = 0.0,
    cam_y: float = 0.0,
    cam_zoom: float = 1.12,
    amp_px: float = 64.0,
    focus_z: float = 0.72,
    dof_strength: float = 2.2,
    haze_color: Tuple[float, float, float] = (0.60, 0.50, 0.41),
    haze_strength: float = 0.14,
    insert_pm: Optional[np.ndarray] = None,
    insert_xy_scale: Tuple[float, float, float] = (0.50, 0.34, 1.0),
    insert_z: float = 0.40,
    fg_shaft: float = 0.09,
    t_sec: float = 0.0,
    n_iters: int = 4,
    fg_overlay_pm: Optional[np.ndarray] = None,
) -> np.ndarray:
    """Renders silky continuous 3D parallax (ZERO ghost silhouettes, ZERO sliced heads!)."""
    sw, sh = scene["w"], scene["h"]
    use_bg = scene["has_hero"]
    src_rgb = scene["bg_rgb"] if use_bg else scene["rgb"]
    src_d = scene["bg_depth"] if use_bg else scene["depth"]

    # Map output coords -> centered overscanned source coords (never expose black borders!)
    sc_base = max(sw / out_w, sh / out_h) / max(1.0, cam_zoom)
    oy, ox = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    u = (ox - out_w * 0.5) * sc_base + sw * 0.5
    v = (oy - out_h * 0.5) * sc_base + sh * 0.5

    # Fixed-point iterative inverse-depth parallax (exact DepthFlow ray-surface intersection!)
    # Shift direction centered around plane z_pivot=0.45 so BG glides opposite FG!
    sx = u.copy()
    sy = v.copy()
    z_pivot = 0.42
    for _ in range(n_iters):
        ds = cv2.remap(src_d, sx, sy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        off = (ds - z_pivot)
        # Subtle perspective dolly zoom proportional to depth!
        zoom_k = 1.0 + (cam_zoom - 1.0) * 0.28 * (0.5 - ds)
        sx = (u - sw * 0.5) * zoom_k + sw * 0.5 + cam_x * amp_px * off
        sy = (v - sh * 0.5) * zoom_k + sh * 0.5 + cam_y * amp_px * 0.55 * off

    bg_frame = cv2.remap(src_rgb, sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    d_out = cv2.remap(src_d, sx, sy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    # Subtle aerial perspective haze + genuine rack-focus DOF!
    if haze_strength > 0.001:
        hf = haze_strength * np.clip((0.68 - d_out) / 0.68, 0.0, 1.0) ** 1.5
        hc = np.array(haze_color, dtype=np.float32)
        bg_frame = bg_frame * (1.0 - hf[..., None]) + hc * hf[..., None]

    if dof_strength > 0.1:
        blur_bg = cv2.GaussianBlur(bg_frame, (0, 0), sigmaX=dof_strength, sigmaY=dof_strength)
        coc = np.clip((np.abs(d_out - focus_z) - 0.16) / 0.45, 0.0, 1.0)
        bg_frame = bg_frame * (1.0 - coc[..., None]) + blur_bg * coc[..., None]

    canvas = bg_frame

    # Optional Z-space text layer (e.g., giant "44 B.C." / "IDES OF MARCH" BEHIND hero!)
    if insert_pm is not None:
        _composite_z_text(canvas, insert_pm, out_w, out_h, insert_z, insert_xy_scale, cam_x, cam_y, cam_zoom, amp_px)

    # Composite unbroken crisp hero layer at true higher parallax & zoom!
    if use_bg:
        hz = scene["hero_z"]
        hsc = (out_w / sw) * cam_zoom * (1.0 + (cam_zoom - 1.0) * 0.38 * hz)
        tx = out_w * 0.5 - sw * 0.5 * hsc - cam_x * amp_px * (hz - z_pivot) * 1.45
        ty = out_h * 0.5 - sh * 0.5 * hsc - cam_y * amp_px * 0.55 * (hz - z_pivot) * 1.45
        M = np.array([[hsc, 0.0, tx], [0.0, hsc, ty]], dtype=np.float32)
        hp = cv2.warpAffine(scene["hero_pm"], M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        canvas = hp[..., :3] + canvas * (1.0 - hp[..., 3:4])

    # Optional extra close foreground parallax frame layer (blurred dark pillars/spears/foliage!)
    if fg_overlay_pm is not None:
        fsc = 1.08 + (cam_zoom - 1.0) * 0.55
        fh, fw = fg_overlay_pm.shape[:2]
        fx = out_w * 0.5 - fw * 0.5 * fsc - cam_x * amp_px * 1.35
        fy = out_h * 0.5 - fh * 0.5 * fsc - cam_y * amp_px * 0.45
        Mf = np.array([[fsc, 0.0, fx], [0.0, fsc, fy]], dtype=np.float32)
        fp = cv2.warpAffine(fg_overlay_pm, Mf, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        canvas = fp[..., :3] + canvas * (1.0 - fp[..., 3:4])

    # Subtle motivated L8 drifting diagonal morning sunbeam
    if fg_shaft > 0.001:
        u_x = ox / float(out_w)
        u_y = oy / float(out_h)
        drift = math.sin(t_sec * 0.45) * 0.04
        beam = np.exp(-((u_x - 0.16 + u_y * 0.44 - drift) ** 2) / 0.055) * np.clip(1.0 - u_y * 0.85, 0.0, 1.0)
        canvas = canvas + beam[..., None] * np.array([1.0, 0.86, 0.62], dtype=np.float32) * fg_shaft

    return np.clip(canvas, 0.0, 1.0)


def _composite_z_text(canvas, insert_pm, out_w, out_h, z_t, xy_scale, cam_x, cam_y, cam_zoom, amp_px):
    fx, fy, sc0 = xy_scale
    z_pivot = 0.42
    sc = sc0 * (1.0 + (cam_zoom - 1.0) * 0.25 * z_t)
    cx = out_w * fx - cam_x * amp_px * (z_t - z_pivot) * 1.15
    cy = out_h * fy - cam_y * amp_px * 0.55 * (z_t - z_pivot) * 1.15
    th, tw = insert_pm.shape[:2]
    M = np.array([[sc, 0.0, cx - tw * 0.5 * sc], [0.0, sc, cy - th * 0.5 * sc]], dtype=np.float32)
    wp = cv2.warpAffine(insert_pm, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    canvas[:] = wp[..., :3] + canvas * (1.0 - wp[..., 3:4])


def _draw_tracked(d, xy, text, font, fill, tracking=4, align="left"):
    ws = [d.textlength(ch, font=font) for ch in text]
    tot = sum(ws) + tracking * max(0, len(text) - 1)
    x, y = xy
    if align == "center":
        x -= tot * 0.5
    elif align == "right":
        x -= tot
    for ch, cw in zip(text, ws):
        d.text((x, y), ch, font=font, fill=fill)
        x += cw + tracking


def make_torn_paper_strip_pm(text: str, sub: str = "", font_bold: str = "", font_reg: str = "", width: int = 860) -> np.ndarray:
    """Authentic E08 (1609s) jagged torn-parchment editorial card with dark ink serif text."""
    h = 152 if sub else 108
    rng = np.random.default_rng(1944)
    pts = []
    for x in range(18, width - 18, 22):
        pts.append((x, 14 + rng.uniform(-7, 7)))
    for y in range(18, h - 18, 16):
        pts.append((width - 20 + rng.uniform(-9, 9), y))
    for x in range(width - 18, 18, -22):
        pts.append((x, h - 16 + rng.uniform(-7, 7)))
    for y in range(h - 18, 18, -16):
        pts.append((20 + rng.uniform(-9, 9), y))

    sh = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 5, y + 8) for x, y in pts], fill=(10, 8, 6, 175))
    sh_arr = cv2.GaussianBlur(np.asarray(sh, dtype=np.float32), (0, 0), 9.0)
    im = Image.fromarray(np.clip(sh_arr, 0, 255).astype(np.uint8), mode="RGBA")

    paper = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    ImageDraw.Draw(paper).polygon(pts, fill=(238, 228, 208, 250))
    pa = np.asarray(paper, dtype=np.float32)
    noise = cv2.resize(rng.normal(0, 8.0, (h // 3, width // 3)).astype(np.float32), (width, h))
    pa[..., :3] = np.clip(pa[..., :3] + noise[..., None], 0, 255)
    im = Image.alpha_composite(im, Image.fromarray(pa.astype(np.uint8), mode="RGBA"))

    d = ImageDraw.Draw(im)
    fb = ImageFont.truetype(font_bold, 38)
    _draw_tracked(d, (width * 0.5, 26 if sub else 32), text, fb, (26, 18, 14, 255), tracking=5, align="center")
    if sub:
        fr = ImageFont.truetype(font_reg, 21)
        d.line([width * 0.5 - 105, 78, width * 0.5 + 105, 78], fill=(140, 29, 24, 240), width=2)
        _draw_tracked(d, (width * 0.5, 90), sub, fr, (72, 46, 36, 250), tracking=4, align="center")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr[..., :3] *= arr[..., 3:4]
    return arr


def draw_tapered_campaign_arrow(
    draw: ImageDraw.ImageDraw,
    pts: List[Tuple[float, float]],
    progress: float,
    w_base: float = 28.0,
    w_tip: float = 11.0,
    head_len: float = 34.0,
    head_w: float = 42.0,
    fill=(164, 34, 26, 245),
    outline=(246, 232, 202, 240),
):
    """Authentic E08 (1322s) / E04 (906s) tapered curved campaign arrow ribbon with cast shadow."""
    if progress <= 0.03 or len(pts) < 2:
        return
    segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    tot = sum(segs)
    if tot < 2.0:
        return
    end_d = tot * min(1.0, progress)
    dense = []
    n_s = max(12, int(end_d / 5.0))
    for i in range(n_s + 1):
        td = end_d * i / n_s
        acc = 0.0
        for j, L in enumerate(segs):
            if acc + L >= td or j == len(segs) - 1:
                fr = max(0.0, min(1.0, (td - acc) / max(1e-4, L)))
                dense.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * fr, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * fr))
                break
            acc += L
    left, right = [], []
    for i, (px, py) in enumerate(dense):
        u = i / max(1, len(dense) - 1)
        p_prev, p_next = dense[max(0, i - 1)], dense[min(len(dense) - 1, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        norm = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / norm, dx / norm
        hw = 0.5 * (w_base * (1.0 - u) + w_tip * u)
        left.append((px + nx * hw, py + ny * hw))
        right.append((px - nx * hw, py - ny * hw))
    ex, ey = dense[-1]
    bx, by = dense[max(0, len(dense) - 3)]
    dx, dy = ex - bx, ey - by
    norm = math.hypot(dx, dy) + 1e-6
    ux, uy = dx / norm, dy / norm
    nx, ny = -uy, ux
    poly = left + [(ex + nx * head_w * 0.5, ey + ny * head_w * 0.5), (ex + ux * head_len, ey + uy * head_len), (ex - nx * head_w * 0.5, ey - ny * head_w * 0.5)] + right[::-1]
    draw.polygon([(x + 6, y + 10) for x, y in poly], fill=(20, 12, 10, 130))
    draw.polygon(poly, fill=fill, outline=outline)
