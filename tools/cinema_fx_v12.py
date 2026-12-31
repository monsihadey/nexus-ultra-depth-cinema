#!/usr/bin/env python3
"""NEXUS-3D Supreme v12.0 — Master Cinema VFX & Animation Engine.

Implements every high-craft VFX, lighting, composition, puppet-pin, and motion-graphic
primitive for feature-grade documentary editing:
  1. Multi-Pin Smooth RBF/IDW Puppet-Pin Solver (fingers, hands, brow/jaw, fall recoil, cloth!)
  2. Multi-Layer Z-Ordered Volumetric Crepuscular Godrays (1-4 parallax planes via PinholeCamera3D!)
  3. Turbulent Flame Liquify Animation + Coupled Live Flicker Face Lighting & Opposite Shadow
  4. Strict Fire-Scale-Gated Embers (none/candle -> 0 embers; brazier -> rare sparks; inferno -> rich embers!)
  5. Stateful Blade Crimson Stain (clean steel -> wet dark burgundy-crimson stain on withdrawal!)
  6. Organic Noise-Erosion Crimson Burn Transition (ink/film-burn style impact wash!)
  7. Smooth Tapered Ink-Brush Motion Graphics (arrows, highlight circles, architectural callouts!)
  8. Automated Rule-of-Thirds & Half-Cut-Shoulder Guard
"""
import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import camera_rig_3d as cr


# ─────────────────────────────────────────────────────────────────────────────
# 1. MULTI-PIN SMOOTH PUPPET-PIN SOLVER (FINGERS / HANDS / FACE / TORSO / CLOTH)
# ─────────────────────────────────────────────────────────────────────────────

def apply_multipin_puppet(
    pm: np.ndarray,
    pins: List[Tuple[float, float, float, float, float]],
    grid_step: int = 8,
) -> np.ndarray:
    """Smooth multi-joint Puppet-Pin mesh warp using normalized Gaussian-RBF weighting!

    Each pin tuple is: (anchor_x, anchor_y, disp_x, disp_y, radius_px) in local image pixels.
    Anchor HOLD pins use (ax, ay, 0.0, 0.0, radius_px) so fixed joints (knuckles, neck, shoulders)
    stay glued while free pins (fingertips, jaw, brow, cloak hem) articulate organically!
    Computed on a fast coarse grid (grid_step px) and upsampled bicubically for silky CV_32FC1 remap.
    """
    if not pins:
        return pm
    sh, sw = pm.shape[:2]
    gh = max(4, sh // grid_step + 2)
    gw = max(4, sw // grid_step + 2)
    gy = np.linspace(0, sh - 1, gh, dtype=np.float32)
    gx = np.linspace(0, sw - 1, gw, dtype=np.float32)
    xx, yy = np.meshgrid(gx, gy)

    num_dx = np.zeros_like(xx, dtype=np.float32)
    num_dy = np.zeros_like(yy, dtype=np.float32)
    den = np.full_like(xx, 1e-4, dtype=np.float32)
    max_env = np.zeros_like(xx, dtype=np.float32)

    for ax, ay, dx, dy, rad in pins:
        r2 = max(16.0, float(rad) ** 2)
        d2 = (xx - float(ax)) ** 2 + (yy - float(ay)) ** 2
        w = np.exp(-d2 / (2.0 * r2)).astype(np.float32)
        num_dx += w * float(dx)
        num_dy += w * float(dy)
        den += w
        # Smooth envelope fades deformation gently back to zero well away from all pins
        if abs(dx) > 1e-3 or abs(dy) > 1e-3:
            env = np.exp(-d2 / (6.0 * r2)).astype(np.float32)
            max_env = np.maximum(max_env, env)

    # Inverse-map: output pixel pulls source pixel from (x - disp_x, y - disp_y)
    # Wait: normalize across ALL pins (including zero-disp HOLD pins!) so hold pins genuinely pin!
    disp_x = (num_dx / den) * max_env
    disp_y = (num_dy / den) * max_env
    full_dx = cv2.resize(disp_x, (sw, sh), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    full_dy = cv2.resize(disp_y, (sw, sh), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    oy, ox = np.mgrid[0:sh, 0:sw].astype(np.float32)
    return cv2.remap(pm, (ox - full_dx).astype(np.float32), (oy - full_dy).astype(np.float32),
                     interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


# ─────────────────────────────────────────────────────────────────────────────
# 2. MULTI-LAYER Z-ORDERED VOLUMETRIC CREPUSCULAR GODRAYS (1–4 LAYERS!)
# ─────────────────────────────────────────────────────────────────────────────

def render_godray_layer(
    out_w: int,
    out_h: int,
    cam: cr.PinholeCamera3D,
    src_world_xyz: Tuple[float, float, float],
    target_dir_xy: Tuple[float, float] = (0.48, 0.88),
    color: Tuple[float, float, float] = (1.0, 0.84, 0.54),
    intensity: float = 0.22,
    spread_deg: float = 28.0,
    n_rays: int = 7,
    t_sec: float = 0.0,
    seed: int = 42,
) -> np.ndarray:
    """Renders ONE physically projected volumetric crepuscular ray plane at Z = src_world_xyz[2].

    Stack 1–4 of these at distinct Z planes (e.g., Z=6.2m behind colonnade, Z=3.1m behind hero,
    Z=1.5m softly grazing FG) so the rays shift with true 1/Z parallax during 3D orbits & dolly-zooms!
    """
    if intensity <= 0.002:
        return np.zeros((out_h, out_w, 3), dtype=np.float32)
    # Render at half-res then upsample smoothly -> 4x faster and optically silky soft!
    hw, hh = out_w // 2, out_h // 2
    sx, sy, sc_m = cr.project_plane_point(cam, src_world_xyz[0], src_world_xyz[1], src_world_xyz[2], hw, hh)
    oy, ox = np.mgrid[0:hh, 0:hw].astype(np.float32)
    vx = ox - sx
    vy = oy - sy
    dist = np.sqrt(vx * vx + vy * vy) + 1e-4
    ang = np.arctan2(vy, vx)

    # Central beam axis direction
    base_ang = math.atan2(target_dir_xy[1], target_dir_xy[0])
    half_sp = math.radians(spread_deg * 0.5)
    diff = np.arctan2(np.sin(ang - base_ang), np.cos(ang - base_ang))

    # Broad smooth cone envelope (never harsh hard laser edges!)
    cone = np.exp(-(diff / max(0.08, half_sp)) ** 2 * 1.45).astype(np.float32)

    # Multi-beam crepuscular angular striations softly breathing in time
    rng = np.random.default_rng(seed)
    stri = np.zeros_like(ang, dtype=np.float32)
    for i in range(n_rays):
        a_off = rng.uniform(-half_sp * 1.05, half_sp * 1.05)
        w_ang = rng.uniform(0.025, 0.068)
        amp = rng.uniform(0.45, 1.0)
        drift = math.sin(t_sec * rng.uniform(0.32, 0.65) + i * 1.7) * 0.022
        da = np.arctan2(np.sin(diff - (a_off + drift)), np.cos(diff - (a_off + drift)))
        stri += np.exp(-(da / w_ang) ** 2) * amp
    stri = stri / max(1.0, n_rays * 0.48)

    # Distance inverse-soft attenuation (brighter near window/source, melts into room air!)
    d_norm = dist / float(max(hw, hh))
    atten = np.exp(-d_norm * 1.95) * np.clip(d_norm * 6.5, 0.0, 1.0)

    # Subtle drifting atmospheric dust modulation along the shaft (NOT milky fog!)
    noise_u = np.sin(ox * 0.035 + oy * 0.015 - t_sec * 0.45) * 0.5 + 0.5
    ray_mask = cone * (0.35 + 0.65 * stri) * atten * (0.82 + 0.18 * noise_u) * float(intensity)
    ray_rgb = ray_mask[..., None] * np.array(color, dtype=np.float32)[None, None, :]
    return cv2.resize(ray_rgb, (out_w, out_h), interpolation=cv2.INTER_LINEAR).astype(np.float32)


def add_screen_light(canvas: np.ndarray, light_rgb: np.ndarray) -> np.ndarray:
    """Energy-conserving soft Screen blend (never clips bright marble highlights to ugly flat white!)."""
    return np.clip(1.0 - (1.0 - canvas) * (1.0 - np.clip(light_rgb, 0.0, 0.92)), 0.0, 1.0)


# ─────────────────────────────────────────────────────────────────────────────
# 3. FLAME LIQUIFY + LIVE FLICKER FACE LIGHTING + HUGE-FIRE-ONLY EMBERS
# ─────────────────────────────────────────────────────────────────────────────

def compute_fire_flicker(t: float, seed: float = 0.0, base: float = 0.72, amp: float = 0.28) -> float:
    """Organic multi-harmonic candle/brazier flicker signal L(t) in [~0.42..1.05]."""
    w = (0.48 * math.sin(t * 7.3 + seed)
         + 0.30 * math.sin(t * 13.7 + seed * 2.3)
         + 0.16 * math.sin(t * 23.1 + seed * 0.7)
         + 0.06 * math.cos(t * 37.9 + seed * 3.1))
    return float(np.clip(base + amp * w, 0.32, 1.15))


def liquify_flame_warp(
    pm: np.ndarray,
    t: float,
    flame_y_max_frac: float = 0.47,
    amp_x: float = 11.0,
    amp_y: float = 9.0,
    flicker: float = 0.85,
) -> np.ndarray:
    """Upward-advected turbulent liquify displacement strictly confined to the flame region!

    Keeps the bronze tripod bowl & legs rock-solid while the oil-painted fire licks, twists,
    stretches upward, and flickers organically like living flame!
    """
    sh, sw = pm.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    ny = yy / float(sh)
    nx = xx / float(sw)

    # Zero displacement at/below coals (flame_y_max_frac); ramps strongly up toward flame tips!
    fm = np.clip((flame_y_max_frac - ny) / max(0.08, flame_y_max_frac), 0.0, 1.0) ** 1.25
    # Multi-octave upward-traveling sine turbulence (zero frame-to-frame jump!)
    dx = (np.sin(ny * 22.0 + t * 9.5 + np.cos(nx * 14.0 - t * 3.1)) * 0.60
          + np.sin(ny * 39.0 + t * 14.2 + nx * 18.0) * 0.40) * float(amp_x) * fm
    # Slight upward dancing stretch tied to flicker brightness
    dy = (np.cos(ny * 19.0 + t * 11.0 + nx * 11.0) * float(amp_y) * 0.55
          + float(flicker - 0.72) * 18.0) * fm

    warped = cv2.remap(pm, (xx + dx).astype(np.float32), (yy + dy).astype(np.float32),
                       interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

    # Couple subtle warm flame luminance pulse STRICTLY on the glowing orange/yellow flame pixels!
    out = warped.copy()
    pulse = np.float32(0.84 + 0.34 * flicker)
    glow_w = (fm * warped[..., 3])[..., None]
    out[..., :3] = np.clip(warped[..., :3] * (1.0 - glow_w * 0.45 + glow_w * 0.45 * pulse), 0.0, warped[..., 3:4])
    return out


def apply_flicker_face_light(
    hero_pm: np.ndarray,
    light_side: str = "right",
    flicker: float = 0.85,
    strength: float = 0.38,
    color: Tuple[float, float, float] = (1.0, 0.58, 0.22),
) -> np.ndarray:
    """Applies physically coupled flickering firelight onto the flame-facing side of a hero
    AND deepens soft shifting shadow on the opposite cheek/shoulder!
    """
    if strength <= 0.002:
        return hero_pm
    sh, sw = hero_pm.shape[:2]
    xx = np.linspace(0.0, 1.0, sw, dtype=np.float32)[None, :]
    yy = np.linspace(0.0, 1.0, sh, dtype=np.float32)[:, None]

    # Horizontal facing gradient toward the flame
    if light_side == "right":
        face_g = np.clip((xx - 0.32) / 0.55, 0.0, 1.0) ** 1.4
        opp_g = np.clip((0.46 - xx) / 0.46, 0.0, 1.0) ** 1.4
    else:
        face_g = np.clip((0.68 - xx) / 0.55, 0.0, 1.0) ** 1.4
        opp_g = np.clip((xx - 0.54) / 0.46, 0.0, 1.0) ** 1.4

    # Stronger on face/neck/upper chest (y ~ 0.14..0.72)
    vert_g = np.exp(-((yy - 0.40) / 0.32) ** 2)
    a = hero_pm[..., 3:4]
    rgb = np.divide(hero_pm[..., :3], np.maximum(a, 1e-4))

    # Warm flickering key wash on flame-facing edge
    lit_w = (face_g * vert_g)[..., None] * float(flicker * strength)
    rgb = rgb + lit_w * np.array(color, dtype=np.float32) * (0.35 + 0.65 * rgb)

    # Opposite-side soft shifting shadow deepens when flame flares bright (high contrast drama!)
    sh_w = (opp_g * vert_g)[..., None] * float((0.55 + 0.45 * flicker) * strength * 0.42)
    rgb = rgb * (1.0 - sh_w)

    out = hero_pm.copy()
    out[..., :3] = np.clip(rgb, 0.0, 1.0) * a
    return out


def add_conditional_embers(
    canvas: np.ndarray,
    t: float,
    origin_xy: Tuple[float, float],
    fire_scale: str = "none",
    strength: float = 1.0,
) -> np.ndarray:
    """STRICT fire-scale gate! Emits:
      - 'none' or 'candle': 0 embers (hard-zeroed!)
      - 'brazier':          at most 7 tiny rising sparks strictly above the visible brazier dish
      - 'inferno':          up to 38 turbulent rising embers strictly when huge fire is in frame!
    """
    if fire_scale in ("none", "candle") or strength <= 0.01:
        return canvas
    count = 7 if fire_scale == "brazier" else (38 if fire_scale == "inferno" else 0)
    spread_x = 42.0 if fire_scale == "brazier" else 280.0
    rise_h = 260.0 if fire_scale == "brazier" else 560.0

    h, w = canvas.shape[:2]
    ox0, oy0 = origin_xy
    rng = np.random.default_rng(77 if fire_scale == "brazier" else 199)
    out = canvas.copy()
    for i in range(count):
        period = rng.uniform(2.2, 4.2)
        ph = ((t + rng.uniform(0, period)) % period) / period  # 0=bowl -> 1=dissipated above
        drift_x = rng.uniform(-spread_x, spread_x) * (0.25 + 0.75 * ph) + math.sin(t * 3.8 + i * 2.1) * (10.0 + 18.0 * ph)
        px = int(ox0 + drift_x)
        py = int(oy0 - rise_h * (ph ** 0.92))
        if not (4 <= px < w - 4 and 4 <= py < h - 4):
            continue
        fade = math.sin(ph * math.pi) * rng.uniform(0.55, 1.0) * strength
        rad = rng.uniform(1.0, 2.0 if fire_scale == "brazier" else 3.2)
        y0, y1 = max(0, py - 5), min(h, py + 6)
        x0, x1 = max(0, px - 5), min(w, px + 6)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        g = np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (rad * 1.4)) * fade * (0.72 if fire_scale == "brazier" else 0.92)
        out[y0:y1, x0:x1] = np.clip(out[y0:y1, x0:x1] + g[..., None] * np.array([1.0, 0.56, 0.16], dtype=np.float32), 0, 1)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 4. STATEFUL BLADE CRIMSON STAIN (CLEAN IN -> STAINED OUT!)
# ─────────────────────────────────────────────────────────────────────────────

def build_blade_steel_mask(dagger_bgra: np.ndarray) -> np.ndarray:
    """Extracts crisp normalized [0..1] mask strictly over the forged steel blade (left of crossguard)."""
    h, w = dagger_bgra.shape[:2]
    a = (dagger_bgra[..., 3].astype(np.float32) / 255.0)
    hsv = cv2.cvtColor(dagger_bgra[..., :3], cv2.COLOR_BGR2HSV).astype(np.float32)
    xx = np.arange(w, dtype=np.float32)[None, :]
    # Steel blade of dagger_arm.png lies strictly at x < 0.42 * w, low saturation!
    # Exclude hand skin (x > 0.42*w or high warm sat)
    raw = (a > 0.35) & (xx < 0.43 * w) & (hsv[..., 1] < 68.0)
    # Keep largest connected component = steel blade
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(raw.astype(np.uint8), connectivity=8)
    mask = np.zeros((h, w), dtype=np.float32)
    if n > 1:
        big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        mask[lbl == big] = 1.0
    return cv2.GaussianBlur(mask, (0, 0), 1.4) * a


def apply_blade_crimson_stain(
    dagger_pm: np.ndarray,
    blade_mask: np.ndarray,
    stain_progress: float,
) -> np.ndarray:
    """Transforms clean steel blade -> dark wet crimson-stained blade on withdrawal (tip -> mid-blade!).

    Preserves specular metallic brush ridges via Multiply+gloss tint (tactile, dramatic, prestige HBO look!).
    """
    p = float(np.clip(stain_progress, 0.0, 1.0))
    if p <= 0.01:
        return dagger_pm
    sh, sw = dagger_pm.shape[:2]
    xx = np.linspace(0.0, 1.0, sw, dtype=np.float32)[None, :]
    # Progress sweeps smoothly from dagger tip (~0.09) toward ~0.34 (70% up blade!)
    front = 0.08 + 0.27 * p
    # Subtle jagged wet drip edge along blade
    yy = np.linspace(0.0, 1.0, sh, dtype=np.float32)[:, None]
    wob = 0.018 * np.sin(yy * 42.0) + 0.010 * np.cos(yy * 78.0)
    wet = np.clip((front + wob - xx) / 0.055, 0.0, 1.0) * blade_mask

    a = dagger_pm[..., 3:4]
    rgb = np.divide(dagger_pm[..., :3], np.maximum(a, 1e-4))
    # Rich prestige dark oxblood/burgundy preserving steel specular ridges!
    crimson = rgb * np.array([0.92, 0.09, 0.08], dtype=np.float32) + np.array([0.08, 0.005, 0.005], dtype=np.float32)
    # Glossy wet rim shimmer right on leading stain band
    band = np.exp(-((xx - (front + wob)) / 0.018) ** 2) * blade_mask * 0.16
    out_rgb = rgb * (1.0 - wet[..., None] * 0.90) + np.clip(crimson, 0.0, 1.0) * (wet[..., None] * 0.90)
    out_rgb = np.clip(out_rgb + band[..., None] * np.array([0.78, 0.10, 0.08], dtype=np.float32), 0.0, 1.0)

    out = dagger_pm.copy()
    out[..., :3] = out_rgb * a
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 5. ORGANIC CRIMSON BURN TRANSITION (FILM-BURN / INK-BLEED IMPACT!)
# ─────────────────────────────────────────────────────────────────────────────

def make_burn_noise(h: int, w: int, seed: int = 44) -> np.ndarray:
    """Silky two-octave organic cloud noise field [0..1] for film-burn & ink-bleed edges (zero speckles!)."""
    rng = np.random.default_rng(seed)
    n1 = cv2.resize(rng.random((h // 22, w // 22)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    n2 = cv2.resize(rng.random((h // 10, w // 10)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    n = cv2.GaussianBlur(0.68 * n1 + 0.32 * n2, (0, 0), 5.0)
    return (n - n.min()) / (n.max() - n.min() + 1e-6)


def apply_crimson_burn_flash(
    canvas: np.ndarray,
    burn_noise: np.ndarray,
    intensity: float,
    origin_xy: Tuple[float, float] = (0.36, 0.52),
) -> np.ndarray:
    """Dramatic radial crimson ink-burn stain creeping inward from strike point & edges on impact!"""
    k = float(np.clip(intensity, 0.0, 1.0))
    if k <= 0.005:
        return canvas
    h, w = canvas.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ox, oy = origin_xy[0] * w, origin_xy[1] * h
    d_rad = np.sqrt(((xx - ox) / w) ** 2 + ((yy - oy) / h) ** 2)
    # Organic creeping stain front combining radial distance + burn noise
    field = 0.65 * (1.0 - np.clip(d_rad * 1.45, 0.0, 1.0)) + 0.35 * burn_noise
    edge_burn = np.clip((field - (0.98 - 0.85 * k)) / 0.24, 0.0, 1.0)
    # Glowing vermilion burn ridge + deep oxblood body stain
    ridge = np.exp(-((field - (0.94 - 0.72 * k)) / 0.09) ** 2) * k
    oxblood = np.array([0.48, 0.04, 0.03], dtype=np.float32)
    ember = np.array([0.92, 0.18, 0.08], dtype=np.float32)
    out = canvas * (1.0 - edge_burn[..., None] * 0.62 * k) + oxblood * (edge_burn[..., None] * 0.52 * k)
    out = out + ridge[..., None] * ember * 0.44
    return np.clip(out, 0.0, 1.0)


# ─────────────────────────────────────────────────────────────────────────────
# 6. SMOOTH TAPERED INK-BRUSH MOTION GRAPHICS (MAP-GRADE SILKY EASING!)
# ─────────────────────────────────────────────────────────────────────────────

def _bezier_pts(p0, p1, p2, n=90):
    t = np.linspace(0.0, 1.0, n)[:, None]
    pts = ((1 - t) ** 2) * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + (t ** 2) * np.array(p2)
    return pts


def draw_animated_ink_arrow(
    canvas: np.ndarray,
    p0: Tuple[float, float],
    p_ctrl: Tuple[float, float],
    p2: Tuple[float, float],
    progress: float,
    color_rgb: Tuple[int, int, int] = (232, 194, 122),
    width_px: float = 4.2,
) -> np.ndarray:
    """Smooth eased tapered Bezier ink-brush arrow with soft sepia drop shadow (zero crude sticks!)."""
    p = float(np.clip(progress, 0.0, 1.0))
    if p <= 0.01:
        return canvas
    e = 1.0 - (1.0 - p) ** 3  # silky ease-out cubic
    pts = _bezier_pts(p0, p_ctrl, p2, n=80)
    k = max(2, int(round(len(pts) * e)))
    sub = pts[:k]
    out = (np.clip(canvas, 0.0, 1.0) * 255.0).astype(np.uint8)
    ov = Image.fromarray(out).convert("RGBA")
    dr = ImageDraw.Draw(ov, "RGBA")
    # Tapered shadow + gold ink body
    for i in range(len(sub) - 1):
        u = i / max(1, len(sub) - 1)
        w = max(1, int(round(width_px * (0.45 + 0.65 * math.sin(u * math.pi * 0.85)))))
        x0, y0 = float(sub[i][0]), float(sub[i][1])
        x1, y1 = float(sub[i + 1][0]), float(sub[i + 1][1])
        dr.line([(x0 + 2, y0 + 3), (x1 + 2, y1 + 3)], fill=(12, 8, 5, 160), width=w + 2)
        dr.line([(x0, y0), (x1, y1)], fill=(*color_rgb, 240), width=w)
    # Crisp calligraphic arrowhead emerging near end
    if p > 0.25:
        tip = sub[-1]
        prev = sub[max(0, len(sub) - 4)]
        ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
        hs = 14.0 * min(1.0, (p - 0.25) / 0.35)
        l_pt = (tip[0] - hs * math.cos(ang - 0.46), tip[1] - hs * math.sin(ang - 0.46))
        r_pt = (tip[0] - hs * math.cos(ang + 0.46), tip[1] - hs * math.sin(ang + 0.46))
        mid = (tip[0] - hs * 0.62 * math.cos(ang), tip[1] - hs * 0.62 * math.sin(ang))
        dr.polygon([(tip[0] + 2, tip[1] + 3), (l_pt[0] + 2, l_pt[1] + 3), (mid[0] + 2, mid[1] + 3), (r_pt[0] + 2, r_pt[1] + 3)], fill=(12, 8, 5, 150))
        dr.polygon([tuple(tip), l_pt, mid, r_pt], fill=(*color_rgb, 250))
    return np.asarray(ov.convert("RGB"), dtype=np.float32) / 255.0


def draw_animated_ink_circle(
    canvas: np.ndarray,
    center_xy: Tuple[float, float],
    rx: float,
    ry: float,
    progress: float,
    color_rgb: Tuple[int, int, int] = (232, 194, 122),
    width_px: int = 3,
    label: str = "",
    font_path: str = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
) -> np.ndarray:
    """Organic hand-drawn double-loop brush ellipse highlight (never a rigid MS Paint circle!)."""
    p = float(np.clip(progress, 0.0, 1.0))
    if p <= 0.01:
        return canvas
    e = 1.0 - (1.0 - p) ** 3
    cx, cy = center_xy
    n = 72
    angs = np.linspace(-math.pi * 0.65, -math.pi * 0.65 + 2.12 * math.pi * e, max(3, int(n * e)))
    pts = [(cx + (rx + 2.5 * math.sin(a * 3.0)) * math.cos(a),
            cy + (ry + 2.0 * math.cos(a * 2.0)) * math.sin(a)) for a in angs]
    ov = Image.fromarray((np.clip(canvas, 0.0, 1.0) * 255.0).astype(np.uint8)).convert("RGBA")
    dr = ImageDraw.Draw(ov, "RGBA")
    for i in range(len(pts) - 1):
        dr.line([(pts[i][0] + 2, pts[i][1] + 2), (pts[i + 1][0] + 2, pts[i + 1][1] + 2)], fill=(12, 8, 5, 165), width=width_px + 2)
        dr.line([pts[i], pts[i + 1]], fill=(*color_rgb, 235), width=width_px)
    if label and p > 0.55:
        la = int(255 * min(1.0, (p - 0.55) / 0.40))
        f = ImageFont.truetype(font_path, 19)
        dr.text((cx - 46 + 2, cy - ry - 28 + 2), label, font=f, fill=(12, 8, 5, int(la * 0.85)))
        dr.text((cx - 46, cy - ry - 28), label, font=f, fill=(*color_rgb, la))
    return np.asarray(ov.convert("RGB"), dtype=np.float32) / 255.0


# ─────────────────────────────────────────────────────────────────────────────
# 7. RULE-OF-THIRDS & HALF-CUT SHOULDER GUARD
# ─────────────────────────────────────────────────────────────────────────────

def audit_hero_framing(eye_xy: Tuple[float, float], bbox_xyxy: Tuple[float, float, float, float], out_w: int, out_h: int) -> Dict:
    """Checks Rule-of-Thirds eye placement AND detects ugly mid-frame half-cut shoulder seams!"""
    ex, ey = eye_xy[0] / out_w, eye_xy[1] / out_h
    x0, y0, x1, y1 = bbox_xyxy
    # Distance to nearest vertical third (0.333 or 0.667) or power symmetry center (0.50)
    dx_3rd = min(abs(ex - 1/3), abs(ex - 2/3), abs(ex - 0.5))
    dy_3rd = abs(ey - 1/3)
    # Hard internal vertical cut check: if torso edge terminates INSIDE [0.06W..0.94W] abruptly before bottom
    cut_warn = []
    if 0.04 * out_w < x0 < 0.14 * out_w:
        cut_warn.append(f"Left edge x0={x0:.0f} sits awkwardly near border (risk of half-cut shoulder!)")
    if 0.86 * out_w < x1 < 0.96 * out_w:
        cut_warn.append(f"Right edge x1={x1:.0f} sits awkwardly near border (risk of half-cut shoulder!)")
    height_frac = (min(out_h, y1) - max(0, y0)) / out_h
    return {
        "eye_norm": (round(ex, 3), round(ey, 3)),
        "thirds_dx": round(dx_3rd, 3),
        "thirds_dy": round(dy_3rd, 3),
        "height_frac": round(height_frac, 3),
        "shoulder_warnings": cut_warn,
        "pass": (dx_3rd <= 0.09 and dy_3rd <= 0.11 and height_frac >= 0.72 and not cut_warn),
    }


if __name__ == "__main__":
    dummy = np.zeros((160, 160, 4), dtype=np.float32)
    dummy[40:120, 40:120] = [0.6, 0.5, 0.4, 1.0]
    w_p = apply_multipin_puppet(dummy, [(80, 100, 0, 0, 28), (80, 50, 12, -6, 22)])
    assert w_p.shape == dummy.shape
    c0 = np.full((180, 320, 3), 0.2, dtype=np.float32)
    cam = cr.PinholeCamera3D(focal_mm=46.0, focal_ref_mm=46.0)
    gr = render_godray_layer(320, 180, cam, (-0.8, -0.9, 4.0), intensity=0.35, t_sec=1.2)
    assert gr.max() > 0.05
    e0 = add_conditional_embers(c0, 1.5, (160, 120), fire_scale="none")
    e1 = add_conditional_embers(c0, 1.5, (160, 120), fire_scale="inferno")
    assert np.allclose(e0, c0) and (e1.max() > c0.max() + 0.05)
    print("cinema_fx_v12 self-test PASS | godray_peak=", round(float(gr.max()), 3), "| embers_inferno_peak=", round(float(e1.max()), 3))
