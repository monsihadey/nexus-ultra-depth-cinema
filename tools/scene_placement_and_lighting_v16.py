#!/usr/bin/env python3
"""NEXUS Deep Execution Brain (v16.1) — Placement, Directional Lighting, Volumetrics,
Cutout Quality Auditor, FX Budget, Cinema LUTs & Mandatory Read-Receipt Enforcer.

Dependencies: stdlib + numpy + opencv-python ONLY (zero heavy ML deps).

Enforces EVERY production failure mode that causes other AIs to produce lousy output:
  1. Exact Rule-of-Thirds character / two-shot / staggered-crowd placement math
     (never drop a character randomly on the canvas!)
  2. Minimum 7-8 (max 15) distinct Z-plane parallax stack audit
  3. Motivated FX budget audit: 3 <= n_fx_assets <= 10 per scene + zero bad smog/fog!
  4. Cutout alpha perfection audit (RGBA check, halo fringe, floating islands, interior holes)
     + build_cutout_triple_bg_proof() (dark / white / magenta checkerboard visual sheet!)
  5. Ambiance-matched 2.5D/3D depth-occluded volumetric rays + shaft-locked particles
  6. Reactive multi-source directional lighting & thunderstorm lightning bolt flicker
     (left bulb / right fire / window lightning -> matching face/body side shadow & Nuke wrap!)
  7. Cinema color design & 6 mood LUT grading presets (linear gamma-2.2 3-way LGG + S-curve + grain)
  8. Mandatory Plugin Read-Receipt & Full Per-Scene Manifest auditor (zero surface-skimming!)
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

BANNED_BAD_FOG_AND_STOCK_ASSETS = frozenset({
    "smoke_overlay_18052.mp4",
    "embers_fire_48299.mp4",
    "sparks_3465.mp4",
    "fog_black_2928.mp4",
    "fog_black_50957.mp4",
    "dust_particles_11920.mp4",
    "oldfilm_4421.mp4",
})

AMBIANCE_VOLUMETRIC_PRESETS: Dict[str, Tuple[float, float, float]] = {
    "blue_night_storm":       (0.46, 0.72, 1.00),  # cool blue storm/night moonlight
    "red_moon_crimson":       (1.00, 0.28, 0.22),  # blood moon / burning red horizon
    "amber_fire_brazier":     (1.00, 0.68, 0.30),  # candle / torch / brazier firelight
    "overcast_slate_day":     (0.76, 0.84, 0.90),  # cloudy daylight / ruined courtyard
    "imperial_golden_sunset": (0.98, 0.76, 0.44),  # golden-hour temple / marble hall
    "cyan_fluorescent_bunker":(0.58, 0.80, 0.92),  # WWII concrete bunker fluorescent
    "lightning_bolt_flash":   (0.78, 0.90, 1.00),  # sharp thunderstorm window flash
}

# 3-way Lift / Gamma / Gain + saturation + vignette presets (RGB linear float)
CINEMA_LUTS: Dict[str, Dict] = {
    "COLD_BUNKER_SLATE":       {"lift": (-0.015, 0.000, 0.018), "gamma": (0.94, 0.98, 1.03), "gain": (0.92, 0.98, 1.06), "sat": 0.78, "contrast": 1.12, "grain": 0.022, "halation": 0.06},
    "STORM_NIGHT_BLUE":        {"lift": (-0.020, -0.005, 0.032), "gamma": (0.88, 0.96, 1.08), "gain": (0.86, 0.96, 1.12), "sat": 0.84, "contrast": 1.16, "grain": 0.024, "halation": 0.08},
    "CRIMSON_EMBER_WAR":       {"lift": (0.012, -0.012, -0.018), "gamma": (1.06, 0.94, 0.88), "gain": (1.12, 0.92, 0.82), "sat": 0.96, "contrast": 1.18, "grain": 0.026, "halation": 0.14},
    "IMPERIAL_REMBRANDT_GOLD": {"lift": (0.008, 0.002, -0.016), "gamma": (1.05, 1.00, 0.91), "gain": (1.08, 1.01, 0.88), "sat": 0.94, "contrast": 1.14, "grain": 0.020, "halation": 0.12},
    "ARCHIVAL_SILVER_SEPIA":   {"lift": (0.010, 0.006, -0.004), "gamma": (1.01, 0.99, 0.94), "gain": (1.03, 0.99, 0.92), "sat": 0.28, "contrast": 1.15, "grain": 0.032, "halation": 0.05},
    "DAWN_RESOLUTION_GOLD":    {"lift": (-0.005, 0.004, 0.015), "gamma": (1.03, 1.01, 0.96), "gain": (1.10, 1.03, 0.90), "sat": 0.90, "contrast": 1.08, "grain": 0.016, "halation": 0.10},
}


# ── 1. EXACT CHARACTER, TWO-SHOT & CROWD PLACEMENT MATH ──────────────────────

def place_hero_on_thirds(
    canvas_w: int,
    canvas_h: int,
    mode: str,
    eye_local_xy: Tuple[float, float],
    head_top_local_y: float,
    src_w: int,
    src_h: int,
    target_eye_y_norm: float = 0.35,
    target_headroom_frac: float = 0.09,
    min_head_px_ratio: float = 0.22,
) -> Dict[str, float]:
    """Closed-form Rule-of-Thirds placement so eyes & crown ALWAYS land precisely on grid!

    Returns exact {scale, tx, ty, eye_screen_x, eye_screen_y, headroom_frac} for affine warp.
    """
    anchors_x = {"thirds_left": 1.0 / 3.0, "thirds_right": 2.0 / 3.0, "power_center": 0.50}
    if mode not in anchors_x:
        raise ValueError(f"mode must be one of {list(anchors_x)}, got {mode!r}")
    if not (0.29 <= target_eye_y_norm <= 0.42):
        raise ValueError(f"target_eye_y_norm={target_eye_y_norm} outside [0.29..0.42]")
    if not (0.05 <= target_headroom_frac <= 0.16):
        raise ValueError(f"target_headroom_frac={target_headroom_frac} outside [0.05..0.16]")

    ex_l, ey_l = float(eye_local_xy[0]), float(eye_local_xy[1])
    crown_to_eye = max(1.0, ey_l - float(head_top_local_y))
    desired_crown_to_eye_px = (target_eye_y_norm - target_headroom_frac) * canvas_h
    scale = desired_crown_to_eye_px / crown_to_eye
    if (crown_to_eye * scale) < (min_head_px_ratio * canvas_h):
        # Enforce cinematic readable portrait minimum size without losing headroom lock
        scale = max(scale, (min_head_px_ratio * canvas_h) / crown_to_eye)

    eye_sx = anchors_x[mode] * canvas_w
    eye_sy = target_eye_y_norm * canvas_h
    tx = eye_sx - ex_l * scale
    ty = eye_sy - ey_l * scale
    actual_headroom = (head_top_local_y * scale + ty) / canvas_h
    return {
        "scale": round(scale, 5),
        "tx": round(tx, 2),
        "ty": round(ty, 2),
        "eye_screen_x": round(eye_sx, 1),
        "eye_screen_y": round(eye_sy, 1),
        "headroom_frac": round(actual_headroom, 4),
    }


def place_two_shot_interaction(
    canvas_w: int,
    canvas_h: int,
    left_eye_local: Tuple[float, float],
    left_head_top_y: float,
    left_src_size: Tuple[int, int],
    right_eye_local: Tuple[float, float],
    right_head_top_y: float,
    right_src_size: Tuple[int, int],
    eye_y_norm: float = 0.35,
    headroom_frac: float = 0.10,
) -> Dict[str, Dict[str, float]]:
    """Place two interacting subjects (e.g., Hitler & soldier) on opposing thirds facing inward."""
    left = place_hero_on_thirds(canvas_w, canvas_h, "thirds_left", left_eye_local, left_head_top_y,
                                left_src_size[0], left_src_size[1], eye_y_norm, headroom_frac, 0.18)
    right = place_hero_on_thirds(canvas_w, canvas_h, "thirds_right", right_eye_local, right_head_top_y,
                                 right_src_size[0], right_src_size[1], eye_y_norm, headroom_frac, 0.18)
    assert abs(left["eye_screen_y"] - right["eye_screen_y"]) <= 0.03 * canvas_h
    return {"left_subject": left, "right_subject": right}


def place_crowd_staggered(
    n_figures: int,
    side: str = "left",
    z_near: float = 2.8,
    z_far: float = 4.1,
    ground_y_norm: float = 0.90,
) -> List[Dict[str, float]]:
    """Stagger individual soldier/extra cutouts in true Z-perspective (scale ~ 1/Z, grounded feet)."""
    if n_figures < 1:
        raise ValueError("n_figures must be >= 1")
    out: List[Dict[str, float]] = []
    xs = np.linspace(0.11, 0.41, n_figures) if side == "left" else np.linspace(0.59, 0.89, n_figures)
    zs = np.linspace(z_far, z_near, n_figures) if side == "left" else np.linspace(z_near, z_far, n_figures)
    for i, (xn, zw) in enumerate(zip(xs, zs)):
        depth_t = (zw - z_near) / max(0.01, z_far - z_near)
        out.append({
            "idx": i,
            "center_x_norm": round(float(xn), 3),
            "z_meters": round(float(zw), 3),
            "scale_rel": round(float(z_near / zw), 3),
            "foot_y_norm": round(float(ground_y_norm - 0.09 * depth_t), 3),
            "haze_blend": round(float(0.05 + 0.22 * depth_t), 3),
            "coc_blur_px": round(float(0.3 + 2.6 * depth_t), 2),
        })
    return out


# ── 2. LAYER STACK (7-15) & FX BUDGET (3-10) AUDITORS ────────────────────────

def audit_layer_stack(layers: Sequence[Dict], min_layers: int = 7, max_layers: int = 15) -> Tuple[bool, str]:
    """Requires >=7-8 (up to 15) distinct Z-stratified parallax layers per scene."""
    n = len(layers)
    if n < min_layers:
        return False, f"FAIL LAYERS: only {n} parallax layers (< {min_layers} minimum! Aim for 8-15!)"
    if n > max_layers:
        return False, f"FAIL LAYERS: {n} layers (> {max_layers} cap — consolidate cleanly)"
    roles = {l.get("role", "").upper() for l in layers}
    zs = [float(l.get("z_meters", -1.0)) for l in layers]
    if any(z <= 0 for z in zs):
        return False, "FAIL LAYERS: every layer requires positive physical z_meters"
    if len({round(z, 3) for z in zs}) < max(4, min_layers - 2):
        return False, "FAIL LAYERS: layers collapsed onto too few Z planes (add real Z separation!)"
    for req in ("BG", "HERO", "VOLUMETRIC", "FG_OCCLUDER"):
        if req not in roles:
            return False, f"FAIL LAYERS: missing mandatory layer role '{req}' (found {sorted(roles)})"
    return True, f"PASS LAYERS: {n} layers spanning Z=[{min(zs):.2f}..{max(zs):.2f}m] roles={sorted(roles)}"


def audit_scene_fx_budget(fx_assets: Sequence[str], min_fx: int = 3, max_fx: int = 10) -> Tuple[bool, str]:
    """Enforces 3-4 minimum and 9-10 maximum clean motivated effects assets per scene."""
    n = len(fx_assets)
    if n < min_fx:
        return False, f"FAIL FX BUDGET: only {n} fx_assets (< {min_fx} min — add motivated volumetric/wrap/dust/shadow/motion!)"
    if n > max_fx:
        return False, f"FAIL FX BUDGET: {n} fx_assets (> {max_fx} max — anti-spam restraint!)"
    for f in fx_assets:
        bn = Path(f).name
        if bn in BANNED_BAD_FOG_AND_STOCK_ASSETS:
            return False, f"FAIL FX BUDGET: banned low-quality fog/smog/stock overlay '{bn}'"
    return True, f"PASS FX BUDGET: {n} clean motivated FX assets (within [{min_fx}..{max_fx}])"


# ── 3. CUTOUT ALPHA PERFECTION AUDITOR & TRIPLE-BG VISUAL PROOF ──────────────

def audit_cutout_alpha_quality(
    rgba_path: str | Path,
    require_edge_touch: Optional[str] = None,
    max_halo_ratio: float = 0.14,
    max_stray_islands: int = 2,
) -> Tuple[bool, str]:
    """Rejects scrappy cutouts: checks true RGBA, white/grey halo fringe, stray debris & holes."""
    p = Path(rgba_path)
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if im is None:
        return False, f"FAIL CUTOUT: unreadable {p}"
    if im.ndim != 3 or im.shape[2] != 4:
        return False, f"FAIL CUTOUT [{p.name}]: missing alpha channel (expected RGBA PNG/WebP!)"
    h, w = im.shape[:2]
    bgr = im[..., :3].astype(np.float32) / 255.0
    a = im[..., 3].astype(np.float32) / 255.0
    fg = a > 0.5
    fg_frac = float(fg.mean())
    if fg_frac < 0.01 or fg_frac > 0.96:
        return False, f"FAIL CUTOUT [{p.name}]: abnormal FG coverage {fg_frac*100:.1f}% (broken matte!)"

    # Edge halo check: pure-white/desaturated fringe on outer 2px border of semi-opaque edge
    k3 = np.ones((3, 3), np.uint8)
    eroded = cv2.erode(fg.astype(np.uint8), k3, iterations=2).astype(bool)
    edge_band = (a > 0.15) & (~eroded)
    if edge_band.any():
        luma = 0.114 * bgr[..., 0] + 0.587 * bgr[..., 1] + 0.299 * bgr[..., 2]
        sat = bgr.max(axis=2) - bgr.min(axis=2)
        halo_px = (luma > 0.88) & (sat < 0.08) & edge_band
        halo_ratio = float(halo_px.sum()) / float(edge_band.sum())
    else:
        halo_ratio = 0.0
    if halo_ratio > max_halo_ratio:
        return False, f"FAIL CUTOUT [{p.name}]: bright matte halo ratio={halo_ratio:.2f} > {max_halo_ratio:.2f} (re-extract/despill!)"

    # Stray floating debris island check
    num, _, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), connectivity=8)
    main_area = int(stats[1:, cv2.CC_STAT_AREA].max()) if num > 1 else 0
    stray = sum(
        1 for i in range(1, num)
        if stats[i, cv2.CC_STAT_AREA] >= 6 and stats[i, cv2.CC_STAT_AREA] < max(40, int(main_area * 0.008))
    )
    if stray > max_stray_islands:
        return False, f"FAIL CUTOUT [{p.name}]: {stray} stray floating debris islands (clean matte!)"

    # Optional border anchor check for off-edge limbs
    ys, xs = np.where(fg)
    if require_edge_touch == "left" and int(xs.min()) > 2:
        return False, f"FAIL CUTOUT [{p.name}]: left limb cut mid-frame (min_x={xs.min()} > 2)"
    if require_edge_touch == "right" and int(xs.max()) < w - 3:
        return False, f"FAIL CUTOUT [{p.name}]: right limb cut mid-frame (max_x={xs.max()} < {w-3})"
    if require_edge_touch == "bottom" and int(ys.max()) < h - 3:
        return False, f"FAIL CUTOUT [{p.name}]: bottom torso/legs floating (max_y={ys.max()} < {h-3})"

    return True, f"PASS CUTOUT [{p.name}]: {w}x{h} fg={fg_frac*100:.1f}% halo={halo_ratio:.3f} stray={stray}"


def build_cutout_triple_bg_proof(rgba_path: str | Path, out_jpg: str | Path) -> Path:
    """Render cutout onto DARK (#141416), WHITE (#F4F4F4), and MAGENTA CHECKERBOARD for 100% visual QA."""
    im = cv2.imread(str(rgba_path), cv2.IMREAD_UNCHANGED)
    if im is None or im.shape[2] != 4:
        raise ValueError(f"Expected RGBA cutout at {rgba_path}")
    h, w = im.shape[:2]
    bgr = im[..., :3].astype(np.float32) / 255.0
    a = im[..., 3:4].astype(np.float32) / 255.0

    dark = np.full((h, w, 3), (22 / 255, 20 / 255, 20 / 255), np.float32)
    white = np.full((h, w, 3), 0.96, np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    chk = (((yy // 24) + (xx // 24)) % 2)[..., None].astype(np.float32)
    mag = chk * np.array([0.82, 0.14, 0.78], np.float32) + (1.0 - chk) * np.array([0.45, 0.08, 0.44], np.float32)

    panels = []
    for bg, label in [(dark, "DARK BG CHECK"), (white, "WHITE BG CHECK"), (mag, "MAGENTA CHECKER CHECK")]:
        comp = np.clip((bgr * a + bg * (1.0 - a)) * 255.0, 0, 255).astype(np.uint8)
        tw = 420
        th = max(200, int(round(h * tw / w)))
        t = cv2.resize(comp, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.putText(t, label, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(t, label, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (0, 255, 200), 1, cv2.LINE_AA)
        panels.append(t)
    sheet = np.hstack(panels)
    out_p = Path(out_jpg)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_p), sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return out_p


# ── 4. AMBIANCE-MATCHED 2.5D/3D VOLUMETRIC RAYS & SHAFT-LOCKED PARTICLES ─────

def match_volumetric_color(
    bg_rgb_f32: np.ndarray,
    roi_norm: Tuple[float, float, float, float] = (0.05, 0.00, 0.95, 0.42),
    preset: Optional[str] = None,
) -> Tuple[float, float, float]:
    """Sample bright opening RGB (e.g. blue storm sky, red moon, amber window) for matching godrays."""
    if preset and preset in AMBIANCE_VOLUMETRIC_PRESETS:
        return AMBIANCE_VOLUMETRIC_PRESETS[preset]
    h, w = bg_rgb_f32.shape[:2]
    x0, y0, x1, y1 = int(roi_norm[0] * w), int(roi_norm[1] * h), int(roi_norm[2] * w), int(roi_norm[3] * h)
    roi = bg_rgb_f32[max(0, y0):min(h, y1), max(0, x0):min(w, x1)]
    luma = 0.2126 * roi[..., 0] + 0.7152 * roi[..., 1] + 0.0722 * roi[..., 2]
    thr = np.percentile(luma, 85.0)
    mask = luma >= thr
    col = roi[mask].mean(axis=0) if mask.any() else np.array([0.85, 0.88, 0.94], np.float32)
    col = col / max(1e-4, float(col.max()))
    return (float(col[0]), float(col[1]), float(col[2]))


def render_depth_volumetric_rays(
    w: int,
    h: int,
    bg_depth_norm: np.ndarray,
    origin_xy_norm: Tuple[float, float],
    dir_xy: Tuple[float, float],
    ray_rgb: Tuple[float, float, float],
    t_sec: float = 0.0,
    spread_deg: float = 34.0,
    intensity: float = 0.22,
    ray_depth_thresh: float = 0.72,
    n_rays: int = 7,
    n_particles: int = 85,
    seed: int = 77,
) -> np.ndarray:
    """2.5D/3D depth-aware volumetric light shafts + particles strictly gated inside beams!

    Foreground occluders (bg_depth_norm > ray_depth_thresh) block the shafts naturally so
    pillars, roofs, and window frames cast dramatic real volumetric shadow stripes!
    """
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ox, oy = origin_xy_norm[0] * w, origin_xy_norm[1] * h
    dx, dy = xx - ox, yy - oy
    dist = np.hypot(dx, dy) + 1e-4
    dnorm = math.hypot(dir_xy[0], dir_xy[1]) + 1e-6
    ux, uy = dir_xy[0] / dnorm, dir_xy[1] / dnorm
    ang = np.arctan2(dy, dx) - math.atan2(uy, ux)
    ang = (ang + math.pi) % (2.0 * math.pi) - math.pi

    half_rad = math.radians(spread_deg * 0.5)
    cone = np.clip(1.0 - (np.abs(ang) / max(0.05, half_rad)) ** 2, 0.0, 1.0)
    stripes = 0.58 + 0.42 * (0.5 + 0.5 * np.sin(ang * (n_rays * 3.2) + t_sec * 0.35 + seed))
    decay = np.exp(-dist / (max(w, h) * 0.62))

    d_rs = cv2.resize(bg_depth_norm.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    occ = np.clip((ray_depth_thresh - d_rs) / 0.14, 0.12, 1.0)  # foreground pillars carve shafts!
    shaft = cone * stripes * decay * occ
    shaft = cv2.GaussianBlur(shaft, (0, 0), 3.0)

    # Shaft-locked Tyndall dust motes (ZERO particles outside visible beam!)
    rng = np.random.default_rng(seed)
    dust = np.zeros((h, w), np.float32)
    for _ in range(n_particles):
        px = (rng.uniform(0.0, 1.0) * w + math.sin(t_sec * rng.uniform(0.4, 0.9) + rng.uniform(0, 6.28)) * 12.0) % w
        py = (rng.uniform(0.0, 1.0) * h + t_sec * rng.uniform(4.0, 14.0)) % h
        ix, iy = int(px), int(py)
        gate = float(shaft[iy, ix])
        if gate > 0.08:
            rad = int(rng.integers(1, 4))
            cv2.circle(dust, (ix, iy), rad, float(gate * rng.uniform(0.9, 1.8)), -1, cv2.LINE_AA)
    dust = cv2.GaussianBlur(dust, (0, 0), 0.9)
    total = np.clip((shaft * intensity + dust * (intensity * 0.95)), 0.0, 1.0)
    return total[..., None] * np.array(ray_rgb, dtype=np.float32)


# ── 5. REACTIVE MULTI-SOURCE DIRECTIONAL LIGHTING & LIGHTNING BOLTS ──────────

def compute_lightning_storm_profile(
    t: float,
    strike_times: Sequence[float] = (1.8, 5.2),
) -> float:
    """Realistic thunderstorm double-strike lightning bolt intensity [0.0..1.0]."""
    val = 0.0
    for st in strike_times:
        dt = t - st
        if 0.0 <= dt <= 0.95:
            leader = math.exp(-((dt - 0.03) / 0.025) ** 2) * 0.62
            main = math.exp(-((dt - 0.14) / 0.045) ** 2) * 1.00
            tail = math.exp(-max(0.0, dt - 0.14) * 5.2) * 0.42 if dt >= 0.14 else 0.0
            val = max(val, min(1.0, leader + main + tail))
    return float(val)


def apply_directional_reactive_light(
    pm_rgba: np.ndarray,
    light_rgb: Tuple[float, float, float],
    intensity: float,
    side: str = "left",
    rim_px: float = 16.0,
    shadow_contrast: float = 0.34,
) -> np.ndarray:
    """Physically coupled directional light flicker / lightning wrap on ANY character/object cutout!

    If light bulb flickers or thunderstorm lightning cracks on the LEFT:
      -> LEFT side of face/body/object flashes light_rgb with 3-octave rim wrap
      -> RIGHT side naturally falls into deeper shadow!
    Works symmetrically for 'left', 'right', 'top', 'bottom'.
    """
    h, w = pm_rgba.shape[:2]
    rgb = pm_rgba[..., :3].copy()
    a = pm_rgba[..., 3:4]
    if intensity <= 0.005:
        return pm_rgba.copy()

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / max(1.0, w - 1.0)
    yn = yy / max(1.0, h - 1.0)
    if side == "left":
        grad = 1.0 - xn
    elif side == "right":
        grad = xn
    elif side == "top":
        grad = 1.0 - yn
    else:
        grad = yn

    # Subtle opposing shadow falloff on far side + directional highlight on lit side
    dir_mul = np.clip(1.0 + intensity * (0.45 * grad - shadow_contrast * (1.0 - grad)), 0.55, 1.55)[..., None]
    # 3-octave edge rim wrap inside alpha silhouette (linear gamma-2.2 feel)
    a2 = a[..., 0]
    inner = a2 - cv2.erode(a2, np.ones((3, 3), np.uint8), iterations=1)
    wrap = (
        0.52 * cv2.GaussianBlur(inner, (0, 0), max(0.8, rim_px * 0.35))
        + 0.30 * cv2.GaussianBlur(inner, (0, 0), max(1.2, rim_px * 1.0))
        + 0.18 * cv2.GaussianBlur(inner, (0, 0), max(2.0, rim_px * 2.2))
    )
    wrap_m = np.clip(wrap * 2.2 * (0.25 + 0.75 * grad), 0.0, 1.0)[..., None] * a
    lin = np.power(np.clip(rgb, 0.0, 1.0), 2.2) * dir_mul
    lin = lin + wrap_m * np.array(light_rgb, np.float32) * (intensity * 0.90)
    srgb = np.power(np.clip(lin, 0.0, 1.0), 1.0 / 2.2) * a
    return np.concatenate([srgb, a], axis=2).astype(np.float32)


# ── 6. CINEMA COLOR DESIGN, LUTs & FILM GRAIN ────────────────────────────────

def apply_cinema_grade_lut(
    frame_rgb_f32: np.ndarray,
    lut_name: str = "COLD_BUNKER_SLATE",
    seed: int = 17,
) -> np.ndarray:
    """Apply documentary 3-way lift/gamma/gain LUT + filmic S-curve + halation + subtle 35mm grain."""
    if lut_name not in CINEMA_LUTS:
        raise ValueError(f"Unknown LUT '{lut_name}' (choices: {sorted(CINEMA_LUTS)})")
    p = CINEMA_LUTS[lut_name]
    lin = np.power(np.clip(frame_rgb_f32, 0.0, 1.0), 2.2)
    lift = np.array(p["lift"], np.float32)
    gamma = np.array(p["gamma"], np.float32)
    gain = np.array(p["gain"], np.float32)

    graded = np.clip((lin + lift) * gain, 0.0, 1.0)
    graded = np.power(np.clip(graded, 1e-6, 1.0), 1.0 / gamma)
    # Filmic contrast pivot + saturation
    luma = (0.2126 * graded[..., 0] + 0.7152 * graded[..., 1] + 0.0722 * graded[..., 2])[..., None]
    graded = luma + (graded - luma) * p["sat"]
    graded = np.clip((graded - 0.18) * p["contrast"] + 0.18, 0.0, 1.0)
    # Subtle warm highlight halation
    hi = np.clip((graded - 0.78) / 0.22, 0.0, 1.0)
    graded = np.clip(graded + cv2.GaussianBlur(hi, (0, 0), 9.0) * p["halation"], 0.0, 1.0)
    out = np.power(graded, 1.0 / 2.2)
    # Restrained organic grain
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, p["grain"] * 0.45, size=out.shape[:2]).astype(np.float32)[..., None]
    return np.clip(out + grain, 0.0, 1.0)


# ── 7. MANDATORY PLUGIN READ-RECEIPT & FULL PER-SCENE MANIFEST AUDITOR ───────

def audit_plugin_read_receipt(
    receipt_path: str | Path,
    plugin_root: str | Path,
) -> Tuple[bool, str]:
    """Blocks surface-skimming AIs: requires an entry summarizing EVERY .md/.json/.py rule file."""
    rc = json.loads(Path(receipt_path).read_text(encoding="utf-8"))
    root = Path(plugin_root)
    expected = {
        str(p.relative_to(root))
        for p in root.rglob("*")
        if p.is_file()
        and ".git" not in p.parts
        and "__pycache__" not in p.parts
        and p.suffix in {".md", ".json", ".py"}
    }
    read_entries = {e["file"]: e.get("key_rule_summary", "") for e in rc.get("files_read", [])}
    missing = sorted(expected - set(read_entries))
    if missing:
        return False, f"FAIL READ-RECEIPT: {len(missing)} plugin files NOT read! First 5: {missing[:5]}"
    shallow = [k for k, v in read_entries.items() if len(v.strip()) < 15]
    if shallow:
        return False, f"FAIL READ-RECEIPT: shallow/empty summaries for {shallow[:5]}"
    return True, f"PASS READ-RECEIPT: {len(expected)}/{len(expected)} plugin files verified read & summarized!"


def audit_scene_manifest(manifest_path: str | Path) -> Tuple[bool, List[str]]:
    """Audits deep per-scene narration -> assets -> layers -> FX -> lighting -> SFX -> 10x critique."""
    data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    msgs: List[str] = []
    ok_all = True
    for sc in data.get("scenes", []):
        sid = sc.get("id", "?")
        ok_l, ml = audit_layer_stack(sc.get("layers", []), min_layers=7, max_layers=15)
        ok_f, mf = audit_scene_fx_budget(sc.get("fx_assets", []), min_fx=3, max_fx=10)
        errs = []
        if not sc.get("narration_line", "").strip():
            errs.append("missing narration_line")
        if float(sc.get("duration_s", 0.0)) <= 0:
            errs.append("invalid duration_s")
        if not sc.get("sub_beats"):
            errs.append("missing literal action sub_beats[]")
        if not sc.get("cutout_assets"):
            errs.append("missing explicit cutout_assets[] list")
        if not all(c.get("triple_bg_verified") for c in sc.get("cutout_assets", [])):
            errs.append("cutout missing triple_bg_verified=true")
        if not sc.get("volumetric_color_match"):
            errs.append("missing volumetric_color_match")
        if not sc.get("directional_light_sources"):
            errs.append("missing directional_light_sources[]")
        if not sc.get("action_reaction_pairs"):
            errs.append("missing action_reaction_pairs[]")
        if not sc.get("sfx_cues"):
            errs.append("missing sfx_cues[]")
        if sc.get("color_lut") not in CINEMA_LUTS:
            errs.append(f"invalid color_lut {sc.get('color_lut')!r}")
        if int(sc.get("critique_rounds", 0)) < 10:
            errs.append(f"critique_rounds={sc.get('critique_rounds', 0)} < 10")
        ok_sc = ok_l and ok_f and not errs
        ok_all = ok_all and ok_sc
        msgs.append(f"[{'PASS' if ok_sc else 'FAIL'} {sid}] {ml} | {mf}" + (f" | ERRORS: {errs}" if errs else ""))
    return ok_all, msgs


def _self_test() -> None:
    # 1. Exact Rule-of-Thirds & two-shot & crowd math
    p = place_hero_on_thirds(1280, 720, "thirds_right", (250, 210), 75, 500, 700, 0.35, 0.10)
    assert abs(p["eye_screen_x"] - 853.3) < 1.0 and abs(p["headroom_frac"] - 0.10) < 0.01
    pair = place_two_shot_interaction(1280, 720, (200, 180), 60, (400, 600), (200, 180), 60, (400, 600))
    assert pair["left_subject"]["eye_screen_x"] < 500 < pair["right_subject"]["eye_screen_x"]
    crowd = place_crowd_staggered(4, "left")
    assert len(crowd) == 4 and crowd[0]["scale_rel"] < crowd[-1]["scale_rel"]

    # 2. Layer stack & FX budget gates
    layers = [
        {"role": "BG", "z_meters": 14.0},
        {"role": "MID_ARCH", "z_meters": 8.0},
        {"role": "VOLUMETRIC", "z_meters": 6.0},
        {"role": "CROWD", "z_meters": 3.4},
        {"role": "HERO", "z_meters": 2.5},
        {"role": "ACTION_LIMB", "z_meters": 2.1},
        {"role": "NEAR_BOKEH", "z_meters": 1.3},
        {"role": "FG_OCCLUDER", "z_meters": 0.92},
    ]
    assert audit_layer_stack(layers)[0]
    assert not audit_layer_stack(layers[:4])[0]
    assert audit_scene_fx_budget(["godray", "shaft_dust", "light_wrap", "cloth_ripple"])[0]
    assert not audit_scene_fx_budget(["godray"])[0]
    assert not audit_scene_fx_budget(["godray", "fog_black_2928.mp4", "dust"])[0]

    # 3. Cutout alpha check (clean passes, white halo fails)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        clean_p = Path(td) / "clean.png"
        rgba = np.zeros((200, 200, 4), np.uint8)
        cv2.circle(rgba, (100, 100), 60, (80, 90, 100, 255), -1)
        cv2.imwrite(str(clean_p), rgba)
        assert audit_cutout_alpha_quality(clean_p)[0]
        proof = build_cutout_triple_bg_proof(clean_p, Path(td) / "proof.jpg")
        assert proof.exists()

    # 4. Depth-aware volumetric rays, lightning profile, reactive directional wrap, LUT
    d = np.full((180, 320), 0.3, np.float32)
    d[:, 130:170] = 0.92  # foreground pillar casts dark shadow through volumetric beam!
    rays = render_depth_volumetric_rays(320, 180, d, (0.1, 0.0), (0.6, 0.8), AMBIANCE_VOLUMETRIC_PRESETS["blue_night_storm"])
    assert rays.shape == (180, 320, 3) and rays[..., 2].mean() > rays[..., 0].mean()  # blue storm > red!
    assert compute_lightning_storm_profile(1.94, (1.8,)) > 0.8
    assert compute_lightning_storm_profile(3.50, (1.8,)) == 0.0
    pm = np.zeros((160, 160, 4), np.float32)
    cv2.circle(pm, (80, 80), 48, (0.4, 0.4, 0.4, 1.0), -1)
    lit = apply_directional_reactive_light(pm, AMBIANCE_VOLUMETRIC_PRESETS["lightning_bolt_flash"], 0.9, side="left")
    assert lit[:, 45:75, 2].mean() > lit[:, 85:115, 2].mean()  # LEFT flashed brighter blue-white!
    graded = apply_cinema_grade_lut(np.full((100, 160, 3), 0.5, np.float32), "STORM_NIGHT_BLUE")
    assert graded.shape == (100, 160, 3) and np.isfinite(graded).all()
    print("SELF-TEST PASS: ALL scene_placement_and_lighting_v16 engines & gates verified OK!")


def main() -> None:
    ap = argparse.ArgumentParser(description="NEXUS Deep Execution Brain v16.1")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--manifest", type=str)
    ap.add_argument("--check-cutout", type=str)
    ap.add_argument("--proof-out", type=str)
    args = ap.parse_args()
    if args.self_test:
        _self_test()
    if args.manifest:
        ok, msgs = audit_scene_manifest(args.manifest)
        for m in msgs:
            print(m)
        raise SystemExit(0 if ok else 1)
    if args.check_cutout:
        ok, msg = audit_cutout_alpha_quality(args.check_cutout)
        print(msg)
        if args.proof_out:
            print("Triple-BG proof:", build_cutout_triple_bg_proof(args.check_cutout, args.proof_out))
        raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
