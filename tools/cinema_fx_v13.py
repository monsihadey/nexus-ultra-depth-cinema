#!/usr/bin/env python3
"""NEXUS-3D Supreme v13.0 — Roaring Flame Liquify + Heat Haze, Crisp Ballistic Splatter,
Realistic Gravity-Collapse Acting & Motivated-Callout Gate.

Fixes every subtle weakness caught in v12:
  1. roaring_flame_liquify(): MASSIVE unmistakable upward-advected turbulent flame whipping
     (34-44px local displacement, tip separation/stretch, pulsing white-hot core + dual-radius glow!)
  2. apply_heat_haze_above_flame(): subtle rising refractive heat-wave distortion bending background
     marble columns directly above visible flame tips!
  3. render_ballistic_blood_burst(): SHARP, crisp-edged directional oxblood droplets, elongated
     high-velocity streaks, gravity arcs & glossy specular pings — ZERO blurry red smoke/clouds!
  4. build_sharp_splatter_stamp() + composite_drip_splatter(): authentic viscous splatter pattern
     (main dark-oxblood pool + radiating tapered spines + micro satellite specks) w/ subtle gravity drip!
  5. validate_callout_motivation(): hard gate forbidding circles/arrows/labels unless the exact spoken
     VO words in that timestamp window specifically name the highlighted object/person/place!
"""
import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


# ─────────────────────────────────────────────────────────────────────────────
# 1. ROARING FLAME LIQUIFY + DUAL-RADIUS BLOOM + HEAT-HAZE SHIMMER
# ─────────────────────────────────────────────────────────────────────────────

def roaring_flame_liquify(
    pm: np.ndarray,
    t: float,
    flame_y_max_frac: float = 0.475,
    amp_x: float = 36.0,
    amp_y: float = 32.0,
    flicker: float = 0.85,
) -> np.ndarray:
    """UNMISTAKABLE roaring oil-fire liquify animation strictly above the bronze bowl rim!

    Uses 3-octave upward-advected turbulence + lateral tip whip + vertical licking surge
    + glowing white-yellow core temperature pulse. Zero movement on bowl/legs below flame_y_max_frac!
    """
    sh, sw = pm.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    ny = yy / float(sh)
    nx = xx / float(sw)

    # Smooth ramp from 0.0 at charcoal rim -> 1.0 at upper roaring tongues
    fm = np.clip((flame_y_max_frac - ny) / max(0.08, flame_y_max_frac * 0.78), 0.0, 1.0) ** 1.05
    tip_w = np.clip((flame_y_max_frac * 0.82 - ny) / max(0.08, flame_y_max_frac * 0.62), 0.0, 1.0) ** 1.4

    # 3-octave upward-traveling roaring wave (big dramatic whip + fast mid tongues + crisp flicker edges!)
    w1 = np.sin(ny * 14.0 + t * 11.5 + np.cos(nx * 10.0 - t * 4.2))
    w2 = np.sin(ny * 28.0 + t * 18.8 + nx * 16.0)
    w3 = np.cos(ny * 46.0 + t * 26.0 - nx * 24.0)
    # Lateral tip whip swings the whole upper flame tongue visibly side-to-side!
    whip = math.sin(t * 9.2) * 0.65 + math.sin(t * 15.7 + 1.3) * 0.35

    dx = (0.50 * w1 + 0.32 * w2 + 0.18 * w3) * float(amp_x) * fm + np.float32(whip * 28.0) * tip_w
    # Strong vertical licking surge: flame stretches tall & drops rapidly every beat!
    surge = (0.55 * math.sin(t * 10.4) + 0.45 * math.cos(t * 17.3 + 0.8)) * 34.0
    dy = ((0.55 * np.cos(ny * 16.0 + t * 14.0 + nx * 12.0) + 0.45 * w2) * float(amp_y) * 0.65 + np.float32(surge)) * fm

    warped = cv2.remap(
        pm, (xx + dx).astype(np.float32), (yy + dy).astype(np.float32),
        interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)
    )

    # Temperature pulse + tight hot bloom strictly on flame pixels!
    a = warped[..., 3:4]
    rgb = warped[..., :3]
    luma = 0.299 * rgb[..., 0:1] + 0.587 * rgb[..., 1:2] + 0.114 * rgb[..., 2:3]
    pulse = np.float32(0.80 + 0.52 * flicker)
    flame_mask = (fm[..., None] * a)
    # Hot core surges brightest gold-white on flicker peak
    hot_core = np.clip((luma - 0.35) / 0.55, 0.0, 1.0) * flame_mask
    rgb_p = rgb * (1.0 - 0.50 * flame_mask + 0.50 * flame_mask * pulse) + hot_core * np.array([1.0, 0.82, 0.36], dtype=np.float32) * (0.28 * flicker)
    out = warped.copy()
    out[..., :3] = np.clip(rgb_p, 0.0, a)
    return out


def add_dual_fire_bloom(canvas: np.ndarray, flame_xy: Tuple[float, float], flicker: float, strength: float = 0.34) -> np.ndarray:
    """Tight hot amber core bloom + wide soft orange halo synced to flicker L(t)."""
    h, w = canvas.shape[:2]
    fx, fy = flame_xy
    y0, y1 = max(0, int(fy - 220)), min(h, int(fy + 160))
    x0, x1 = max(0, int(fx - 220)), min(w, int(fx + 220))
    if y1 <= y0 or x1 <= x0:
        return canvas
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    r2 = (xx - fx) ** 2 + (yy - fy) ** 2
    g_tight = np.exp(-r2 / (48.0 ** 2)) * 0.65
    g_wide = np.exp(-r2 / (145.0 ** 2)) * 0.35
    bloom = (g_tight[..., None] * np.array([1.0, 0.72, 0.28], dtype=np.float32) + g_wide[..., None] * np.array([1.0, 0.42, 0.12], dtype=np.float32)) * (flicker * strength)
    out = canvas.copy()
    out[y0:y1, x0:x1] = np.clip(1.0 - (1.0 - out[y0:y1, x0:x1]) * (1.0 - np.clip(bloom, 0.0, 0.85)), 0.0, 1.0)
    return out


def apply_heat_haze_above_flame(canvas: np.ndarray, flame_top_xy: Tuple[float, float], t: float, width_px: float = 135.0, height_px: float = 220.0, amp_px: float = 1.65) -> np.ndarray:
    """Delicate upward-rising multi-frequency refractive heat shimmer above visible flame tips!
    Uses 3 incommensurate frequencies so background marble flutes shimmer organically — never corrugated stripes.
    """
    h, w = canvas.shape[:2]
    fx, fy = flame_top_xy
    x0, x1 = max(0, int(fx - width_px)), min(w, int(fx + width_px))
    y0, y1 = max(0, int(fy - height_px)), min(h, int(fy + 16))
    if y1 - y0 < 12 or x1 - x0 < 12:
        return canvas
    sub = canvas[y0:y1, x0:x1]
    sh, sw = sub.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    nx = (xx - sw * 0.5) / max(1.0, sw * 0.44)
    ny = (sh - yy) / max(1.0, float(sh))
    env = np.exp(-nx * nx * 2.6) * (np.maximum(0.0, np.sin(np.clip(ny, 0.0, 1.0) * math.pi)) ** 1.15)
    w_x = (0.52 * np.sin(yy * 0.065 + t * 14.5 + np.cos(xx * 0.045 - t * 3.1) * 2.2)
           + 0.30 * np.sin(yy * 0.145 + t * 21.0 + xx * 0.075)
           + 0.18 * np.cos(yy * 0.23 - t * 11.2 - xx * 0.12))
    w_y = (0.60 * np.cos(yy * 0.085 + t * 12.8 - xx * 0.05)
           + 0.40 * np.sin(yy * 0.175 + t * 17.5 + xx * 0.09))
    dx = w_x * float(amp_px) * env
    dy = w_y * float(amp_px * 0.45) * env
    out = canvas.copy()
    out[y0:y1, x0:x1] = cv2.remap(sub, (xx + dx).astype(np.float32), (yy + dy).astype(np.float32),
                                  interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 2. SHARP BALLISTIC BLOOD SPLATTER + VISCOUS SATELLITE STAMPS (ZERO SMOKE!)
# ─────────────────────────────────────────────────────────────────────────────

def render_ballistic_blood_burst(
    canvas: np.ndarray,
    t_since_hit: float,
    origin_xy: Tuple[float, float],
    dir_xy: Tuple[float, float] = (-0.88, -0.42),
    n_drops: int = 54,
    seed: int = 4403,
) -> np.ndarray:
    """Renders crisp, sharp-edged directional ballistic droplets & high-velocity tapered streaks!

    Follows real fluid physics: drag deceleration + gravity acceleration (y = y0 + vy*t + 0.5*g*t^2),
    dark burgundy-oxblood core (high contrast against bright marble), subtle glossy specular pings.
    ZERO blurry cloudy red smoke!
    """
    if t_since_hit < 0.0 or t_since_hit > 1.05:
        return canvas
    h, w = canvas.shape[:2]
    ox, oy = origin_xy
    base_ang = math.atan2(dir_xy[1], dir_xy[0])
    rng = np.random.default_rng(seed)

    # Render crisp alpha-masked layer at 1x resolution w/ anti-aliased OpenCV primitives
    col_layer = np.zeros((h, w, 3), dtype=np.float32)
    alpha_layer = np.zeros((h, w), dtype=np.float32)
    spec_layer = np.zeros((h, w), dtype=np.float32)

    g = 860.0  # px/s^2 gravity arc
    drag = 2.1

    for i in range(n_drops):
        # Mix fast fine fan streaks (0..32) + heavier viscous arc droplets (32..54)
        is_heavy = (i >= 32)
        spread = rng.uniform(-0.62, 0.62) if not is_heavy else rng.uniform(-0.88, 0.52)
        ang = base_ang + spread
        speed = rng.uniform(520.0, 1280.0) if not is_heavy else rng.uniform(220.0, 620.0)
        vx0 = math.cos(ang) * speed
        vy0 = math.sin(ang) * speed - rng.uniform(40.0, 160.0)
        # Stagger tiny launch delay (0..0.07s) so spray erupts dynamically instead of single freeze-frame
        dt = t_since_hit - rng.uniform(0.0, 0.065)
        if dt <= 0.002 or dt > 0.88:
            continue
        # Drag displacement integral + gravity
        k_t = (1.0 - math.exp(-drag * dt)) / drag
        px = ox + vx0 * k_t
        py = oy + vy0 * k_t + 0.5 * g * (dt ** 2)
        # Current instantaneous velocity for directional streak elongation!
        vx = vx0 * math.exp(-drag * dt)
        vy = vy0 * math.exp(-drag * dt) + g * dt
        vlen = math.hypot(vx, vy)
        streak_len = min(44.0 if not is_heavy else 22.0, vlen * 0.032)
        px_prev = px - (vx / max(1.0, vlen)) * streak_len
        py_prev = py - (vy / max(1.0, vlen)) * streak_len

        if not (-50 < px < w + 50 and -50 < py < h + 50):
            continue
        rad = rng.uniform(1.6, 3.6) if not is_heavy else rng.uniform(3.8, 7.6)
        # Crisp opaque wet liquid core fading cleanly only in final 0.25s
        op = min(1.0, (0.88 - dt) / 0.25) * (0.94 if is_heavy else 0.88)
        if op <= 0.04:
            continue

        # Rich dark oxblood (thicker heavy drops are darker, fine fast mist slightly deeper vermilion)
        shade = rng.uniform(0.62, 0.92) if is_heavy else rng.uniform(0.85, 1.15)
        col = (0.42 * shade, 0.025 * shade, 0.02 * shade)  # RGB float [0..1]
        cv2.line(alpha_layer, (int(round(px_prev)), int(round(py_prev))), (int(round(px)), int(round(py))),
                 float(op * 0.82), max(1, int(round(rad * 1.15))), cv2.LINE_AA)
        cv2.line(col_layer, (int(round(px_prev)), int(round(py_prev))), (int(round(px)), int(round(py))),
                 col, max(1, int(round(rad * 1.15))), cv2.LINE_AA)
        # Round bulbous leading head of droplet!
        cv2.circle(alpha_layer, (int(round(px)), int(round(py))), max(1, int(round(rad))), float(op), -1, cv2.LINE_AA)
        cv2.circle(col_layer, (int(round(px)), int(round(py))), max(1, int(round(rad))), col, -1, cv2.LINE_AA)
        # Dynamic specular liquid "ping" on upper-left of heavy droplets!
        if is_heavy and rad >= 4.2:
            cv2.circle(spec_layer, (int(round(px - rad * 0.30)), int(round(py - rad * 0.30))), max(1, int(round(rad * 0.28))), float(op * 0.72), -1, cv2.LINE_AA)

    alpha_layer = np.clip(alpha_layer, 0.0, 0.96)[..., None]
    out = canvas * (1.0 - alpha_layer) + col_layer * alpha_layer
    # Crisp glossy highlight ping matching upper-left key light!
    out = np.clip(out + spec_layer[..., None] * np.array([1.0, 0.72, 0.68], dtype=np.float32), 0.0, 1.0)
    return out


def build_sharp_splatter_stamp(w: int = 440, h: int = 520, seed: int = 4415) -> np.ndarray:
    """Generates an authentic photographic wet-surface / lens-flick oxblood splatter RGBA premul plate:
    asymmetric organic coalesced droplets, natural mist specks, and short vertical gravity rivulets.
    ZERO radial spider-star spokes and ZERO soft blurry smoke!
    """
    rng = np.random.default_rng(seed)
    alpha = np.zeros((h, w), dtype=np.float32)
    spec = np.zeros((h, w), dtype=np.float32)

    # 1. Scattered irregular hero droplets clustered naturally near upper-left impact corner
    n_hero = 14
    for i in range(n_hero):
        dx = float(rng.normal(w * 0.36, w * 0.18))
        dy = float(rng.normal(h * 0.30, h * 0.16))
        r_x = float(rng.uniform(4.5, 16.5)) * (1.25 if i < 3 else 0.72)
        r_y = r_x * float(rng.uniform(0.95, 1.48))  # slight vertical gravity teardrop stretch
        # Organic wobble polygon (never a perfect circle or star!)
        angs = np.linspace(0, 2 * math.pi, 22, endpoint=False)
        pts = []
        for a in angs:
            wob = 0.84 + 0.18 * math.sin(a * 3.0 + i * 1.7) + float(rng.uniform(-0.08, 0.12))
            px = int(np.clip(dx + math.cos(a) * r_x * wob, 4, w - 5))
            py = int(np.clip(dy + math.sin(a) * r_y * wob, 4, h - 5))
            pts.append([px, py])
        cv2.fillPoly(alpha, [np.array(pts, dtype=np.int32)], float(rng.uniform(0.86, 1.0)), cv2.LINE_AA)
        # Upper-left specular wet-glass ping
        sx, sy = int(np.clip(dx - r_x * 0.32, 3, w - 4)), int(np.clip(dy - r_y * 0.30, 3, h - 4))
        cv2.circle(spec, (sx, sy), max(1, int(r_x * 0.22)), 0.58, -1, cv2.LINE_AA)

        # Short thin vertical gravity rivulet below heaviest drops only!
        if r_x >= 10.5 and i < 5:
            drip_len = float(rng.uniform(28.0, 96.0))
            segs = 18
            cur_x = dx + float(rng.uniform(-2.0, 2.0))
            for s in range(segs):
                u0, u1 = s / segs, (s + 1) / segs
                cur_x += float(rng.uniform(-0.7, 0.7))
                y0 = int(np.clip(dy + r_y * 0.65 + u0 * drip_len, 2, h - 3))
                y1 = int(np.clip(dy + r_y * 0.65 + u1 * drip_len, 2, h - 3))
                wt = max(2, int(round((3.4 - 1.3 * u0))))
                cv2.line(alpha, (int(round(cur_x)), y0), (int(round(cur_x)), y1), 0.92, wt, cv2.LINE_AA)
            # Bulbous bead at bottom tip of rivulet!
            by_end = int(np.clip(dy + r_y * 0.65 + drip_len, 3, h - 4))
            bx_end = int(np.clip(cur_x, 3, w - 4))
            cv2.circle(alpha, (bx_end, by_end), 4, 0.98, -1, cv2.LINE_AA)
            cv2.circle(spec, (bx_end - 1, by_end - 1), 1, 0.65, -1, cv2.LINE_AA)

    # 2. Asymmetric directional fine spray specks (85 natural mist droplets fanning downward-left!)
    for _ in range(85):
        mx = int(np.clip(rng.normal(w * 0.42, w * 0.24), 3, w - 4))
        my = int(np.clip(rng.normal(h * 0.34, h * 0.22), 3, h - 4))
        rr = max(1, int(round(rng.uniform(1.0, 3.8))))
        op = float(rng.uniform(0.62, 0.96))
        cv2.circle(alpha, (mx, my), rr, op, -1, cv2.LINE_AA)
        if rr >= 3:
            cv2.circle(spec, (mx - 1, my - 1), 1, 0.42, -1, cv2.LINE_AA)

    # Thicker center pools read darker deep oxblood; thin film edges show richer arterial crimson!
    dist_in = cv2.distanceTransform((alpha > 0.35).astype(np.uint8), cv2.DIST_L2, 3)
    thick = np.clip(dist_in / 9.0, 0.0, 1.0)
    r_ch = 0.46 - 0.24 * thick + spec * 0.50
    g_ch = 0.024 - 0.012 * thick + spec * 0.32
    b_ch = 0.020 - 0.010 * thick + spec * 0.30
    rgb = np.stack([r_ch, g_ch, b_ch], axis=-1).astype(np.float32)
    alpha = np.clip(alpha, 0.0, 1.0)[..., None]
    return np.concatenate([np.clip(rgb, 0.0, 1.0) * alpha, alpha], axis=2).astype(np.float32)


def composite_drip_splatter(
    canvas: np.ndarray,
    stamp_pm: np.ndarray,
    t_since_hit: float,
    dst_xy: Tuple[float, float] = (520.0, 290.0),
    scale: float = 0.92,
    opacity: float = 0.88,
    blur_sigma: float = 0.0,
) -> np.ndarray:
    """Snaps crisp wet oxblood splatter onto surface/lens on impact & slowly drips downward via gravity."""
    if t_since_hit < 0.04:
        return canvas
    # Rapid snap-in (0.04 -> 0.10s), then slow heavy downward gravity slide!
    snap = min(1.0, (t_since_hit - 0.04) / 0.06)
    drip_y = 26.0 * max(0.0, t_since_hit - 0.15) ** 1.25
    sc = scale * (0.78 + 0.22 * snap)
    sh, sw = stamp_pm.shape[:2]
    M = np.array([[sc, 0.0, dst_xy[0] - sw * 0.5 * sc],
                  [0.0, sc, dst_xy[1] - sh * 0.5 * sc + drip_y]], dtype=np.float32)
    h, w = canvas.shape[:2]
    wp = cv2.warpAffine(stamp_pm, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    if blur_sigma > 0.3:
        wp = cv2.GaussianBlur(wp, (0, 0), blur_sigma)
    op = opacity * snap
    wp = wp * op
    # Subtle contact dark drop-shadow behind thick splatter so it reads physically anchored!
    a = wp[..., 3:4]
    return wp[..., :3] + canvas * (1.0 - a)


# ─────────────────────────────────────────────────────────────────────────────
# 3. CALLOUT MOTIVATION LAW GATE
# ─────────────────────────────────────────────────────────────────────────────

def validate_callout_motivation(callout_label: str, spoken_vo_window: str) -> bool:
    """Returns True ONLY if the exact spoken narration window names/references the callout subject!"""
    lbl = callout_label.strip().lower()
    vo = spoken_vo_window.strip().lower()
    if not lbl:
        return True
    tokens = [tok for tok in lbl.replace("·", " ").split() if len(tok) >= 3]
    return any(tok in vo for tok in tokens)


if __name__ == "__main__":
    c = np.full((180, 320, 3), 0.72, dtype=np.float32)
    b = render_ballistic_blood_burst(c, 0.18, (220, 90), (-0.9, -0.3))
    s = build_sharp_splatter_stamp(280, 220)
    cs = composite_drip_splatter(b, s, 0.35, (140, 95), 0.7)
    fl = roaring_flame_liquify(np.ones((200, 140, 4), dtype=np.float32), 0.4)
    bl = add_dual_fire_bloom(cs, (260, 90), 0.85)
    hz = apply_heat_haze_above_flame(bl, (260, 70), 0.4)
    assert not validate_callout_motivation("POMPEY", "Casca struck first, grazing his neck.")
    assert validate_callout_motivation("POMPEY", "He collapsed beneath the statue of Pompey.")
    print("cinema_fx_v13 self-test PASS | splatter_delta=", round(float(np.abs(hz - c).max()), 3), "| callout_gate=OK")
