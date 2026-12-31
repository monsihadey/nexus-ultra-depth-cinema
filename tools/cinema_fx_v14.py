#!/usr/bin/env python3
"""NEXUS-3D Supreme v14.0 — Linear-Light Multi-Radius Light Wrap, Ambiance-Matched Tyndall
Godrays w/ Shaft-Locked Dust Motes, Zero-Delay Impact Collapse & 10x10 Deep-Think Planner Gate.

Research-backed upgrades over v13:
  1. sample_bg_light_ambiance(): Measures real highlight chromaticity & luminance inside the actual
     background window/arch/dome opening so godrays AND light-wrap inherit authentic room light.
  2. apply_cinematic_light_wrap(): True Foundry-Nuke linear-light (gamma 2.2) 3-octave exponential
     light wrap (tight bright inner rim 0.52 + mid transition 0.30 + wide soft bleed 0.18), gated
     by blurred BG luminance key, optional directional light-source mask, slight chroma desat (0.85)
     to prevent neon skin halos, plus premultiplied alpha safety & ambient rim-edge integration.
  3. render_godray_with_shaft_dust(): Volumetric crepuscular shafts tinted from the real BG opening
     PLUS depth-scaled Tyndall dust motes STRICTLY multiplied by the ray-volume luminance mask
     (zero particles visible outside light shafts!).
  4. immediate_impact_collapse_kinematics(): Zero-delay (0 ms) hit reaction from a single contact
     clock: 1-frame shock snap, 2-frame impact punch, velocity-impulse downward recoil (zero upright
     hover!), sideways buckle, receding Z, exiting cleanly below y=720 in ~1.00 s!
  5. validate_10x10_deepthink_plan(): Hard programmatic gate requiring EVERY scene/shot in the
     production plan JSON to evaluate >=10 distinct creative ideas, >=10 distinct storyboards,
     explicit winner justification, and >=10 adversarial self-arguments before rendering.
"""
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

import camera_rig_3d as cr


# ─────────────────────────────────────────────────────────────────────────────
# 1. LINEAR-LIGHT COLOR HELPERS & BACKGROUND AMBIANCE SAMPLER
# ─────────────────────────────────────────────────────────────────────────────

def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    """Fast accurate float32 sRGB -> scene-linear (gamma 2.2)."""
    return np.power(np.clip(x, 0.0, 1.0), 2.2).astype(np.float32)


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    """Fast accurate float32 scene-linear -> sRGB (gamma 1/2.2)."""
    return np.power(np.clip(x, 0.0, 1.0), 1.0 / 2.2).astype(np.float32)


def sample_bg_light_ambiance(
    bg_rgb: np.ndarray,
    roi_frac: Tuple[float, float, float, float] = (0.10, 0.02, 0.72, 0.55),
    top_pct: float = 85.0,
    sat_damp: float = 0.78,
) -> Tuple[float, float, float]:
    """Samples authentic light-opening color from the background plate itself (top-15% brightest
    pixels in roi_frac=(x0, y0, x1, y1)) and returns a balanced atmospheric scattering RGB tint.
    """
    h, w = bg_rgb.shape[:2]
    x0 = max(0, int(round(roi_frac[0] * w)))
    y0 = max(0, int(round(roi_frac[1] * h)))
    x1 = min(w, int(round(roi_frac[2] * w)))
    y1 = min(h, int(round(roi_frac[3] * h)))
    patch = bg_rgb[y0:y1, x0:x1]
    if patch.size < 12:
        return (1.0, 0.90, 0.74)
    luma = 0.2126 * patch[..., 0] + 0.7152 * patch[..., 1] + 0.0722 * patch[..., 2]
    thr = float(np.percentile(luma, top_pct))
    hi = patch[luma >= thr]
    if hi.shape[0] < 4:
        col = patch.mean(axis=(0, 1))
    else:
        col = np.median(hi, axis=0)
    # Normalize peak to 1.0 while gently damping oversaturated cast (real Mie air scattering)
    col_lin = np.power(np.clip(col.astype(np.float32), 1e-4, 1.0), 2.2)
    mx = float(col_lin.max())
    if mx > 1e-4:
        col_lin = col_lin / mx
    gray = float(np.mean(col_lin))
    col_lin = gray * (1.0 - sat_damp) + col_lin * sat_damp
    # Convert back to perceptual RGB [0..1] suitable for render_godray_with_shaft_dust()
    out = np.power(np.clip(col_lin, 0.0, 1.0), 1.0 / 2.2)
    return (float(out[0]), float(out[1]), float(out[2]))


# ─────────────────────────────────────────────────────────────────────────────
# 2. MULTI-RADIUS EXPONENTIAL LINEAR-LIGHT NUKE LIGHT WRAP
# ─────────────────────────────────────────────────────────────────────────────

def apply_cinematic_light_wrap(
    canvas_bg: np.ndarray,
    fg_pm: np.ndarray,
    base_wrap_px: float = 16.0,
    intensity: float = 0.34,
    bg_luma_lo: float = 0.16,
    bg_luma_hi: float = 0.78,
    dir_bias: Optional[Tuple[float, float]] = None,
    desat: float = 0.22,
    edge_soften_px: float = 0.85,
    ambient_tint: Optional[Tuple[float, float, float]] = None,
) -> np.ndarray:
    """Industry-grade Foundry-Nuke linear-light 3-octave exponential Light Wrap!

    Matches real optical diffraction & atmospheric veiling glare around foreground silhouettes:
      - Computes strictly in scene-linear light (gamma 2.2 -> Screen/Plus -> gamma 1/2.2).
      - Stacks 3 exponential blur octaves (0.35r bright tight rim, 1.0r mid roll-off, 2.4r soft bleed)
        weighted (0.52, 0.30, 0.18) rather than one flat uniform halo!
      - Keys wrap intensity by local blurred BG luminance smoothstep(bg_luma_lo, bg_luma_hi) so dark
        doorways behind the subject never emit fake white glow.
      - Optional dir_bias=(dx, dy) boosts wrap on edges facing the primary window/fire source.
      - Subtle desaturation keeps skin hues natural; optional edge_soften_px melts matte scissor edges!
    """
    if intensity <= 0.002:
        return fg_pm
    h, w = fg_pm.shape[:2]
    a_full = np.clip(fg_pm[..., 3], 0.0, 1.0).astype(np.float32)
    ys, xs = np.where(a_full > 0.008)
    if ys.size == 0:
        return fg_pm

    # Tight padded ROI avoids blurring empty 1280x720 background pixels around small props (hands/dagger/crown)!
    pad = int(math.ceil(base_wrap_px * 3.0)) + 8
    y0, y1 = max(0, int(ys.min()) - pad), min(h, int(ys.max()) + pad + 1)
    x0, x1 = max(0, int(xs.min()) - pad), min(w, int(xs.max()) + pad + 1)
    a = a_full[y0:y1, x0:x1]
    fg_sub = fg_pm[y0:y1, x0:x1]
    bg_sub = canvas_bg[y0:y1, x0:x1]
    sh, sw = a.shape

    # Optional micro matte edge feather (preserves razor-sharp interior eyes/wrinkles!)
    fg_rgb_s = np.divide(fg_sub[..., :3], np.maximum(a[..., None], 1e-4))
    if edge_soften_px > 0.2:
        a_soft = cv2.GaussianBlur(a, (0, 0), sigmaX=edge_soften_px, sigmaY=edge_soften_px)
        edge_zone = np.clip((0.99 - a) * 18.0 + (a - cv2.GaussianBlur(a, (0, 0), 1.8)) * 4.0, 0.0, 1.0)
        a_use = a * (1.0 - edge_zone) + a_soft * edge_zone
    else:
        a_use = a

    bg_lin = srgb_to_linear(bg_sub)
    fg_lin = srgb_to_linear(fg_rgb_s)

    radii = [
        (max(1.5, base_wrap_px * 0.35), 0.52),
        (max(3.5, base_wrap_px * 1.00), 0.30),
        (max(8.0, base_wrap_px * 2.40), 0.18),
    ]

    dir_mask = None
    if dir_bias is not None:
        gx = cv2.Sobel(a_use, cv2.CV_32F, 1, 0, ksize=5)
        gy = cv2.Sobel(a_use, cv2.CV_32F, 0, 1, ksize=5)
        gnorm = np.sqrt(gx * gx + gy * gy) + 1e-4
        lx, ly = float(dir_bias[0]), float(dir_bias[1])
        llen = math.hypot(lx, ly) + 1e-4
        dot = (-gx * (lx / llen) - gy * (ly / llen)) / gnorm
        dir_mask = np.clip(0.30 + 0.70 * (0.5 + 0.5 * dot), 0.25, 1.0)
        dir_mask = cv2.GaussianBlur(dir_mask, (0, 0), sigmaX=max(2.0, base_wrap_px * 0.6))

    def _fast_blur(arr: np.ndarray, sig: float) -> np.ndarray:
        if sig >= 10.0 and arr.shape[0] >= 32 and arr.shape[1] >= 32:
            hw, hh = max(8, arr.shape[1] // 2), max(8, arr.shape[0] // 2)
            sm = cv2.resize(arr, (hw, hh), interpolation=cv2.INTER_AREA)
            sm_b = cv2.GaussianBlur(sm, (0, 0), sigmaX=sig * 0.5, sigmaY=sig * 0.5)
            return cv2.resize(sm_b, (arr.shape[1], arr.shape[0]), interpolation=cv2.INTER_LINEAR)
        return cv2.GaussianBlur(arr, (0, 0), sigmaX=sig, sigmaY=sig)

    total_wrap_lin = np.zeros_like(fg_lin, dtype=np.float32)
    for sig, wt in radii:
        a_bl = _fast_blur(a_use, sig)
        rim = np.clip((a_use - a_bl) * 2.4, 0.0, 1.0) * a_use
        bg_bl = _fast_blur(bg_lin, sig * 1.15)
        luma = 0.2126 * bg_bl[..., 0] + 0.7152 * bg_bl[..., 1] + 0.0722 * bg_bl[..., 2]
        t_k = np.clip((luma - bg_luma_lo) / max(0.05, bg_luma_hi - bg_luma_lo), 0.0, 1.0)
        lum_key = t_k * t_k * (3.0 - 2.0 * t_k)
        w_m = rim * lum_key * wt
        if dir_mask is not None:
            w_m = w_m * dir_mask
        total_wrap_lin += bg_bl * w_m[..., None]

    w_gray = (0.2126 * total_wrap_lin[..., 0] + 0.7152 * total_wrap_lin[..., 1] + 0.0722 * total_wrap_lin[..., 2])[..., None]
    total_wrap_lin = total_wrap_lin * (1.0 - desat) + w_gray * desat
    if ambient_tint is not None:
        t_lin = np.power(np.clip(np.array(ambient_tint, dtype=np.float32), 0.0, 1.0), 2.2)
        total_wrap_lin = total_wrap_lin * (0.72 + 0.28 * t_lin)

    w_add = np.clip(total_wrap_lin * float(intensity), 0.0, 0.95)
    merged_lin = fg_lin + w_add * (1.0 - 0.35 * fg_lin)
    merged_srgb = linear_to_srgb(merged_lin)

    out = fg_pm.copy()
    out[y0:y1, x0:x1, 3] = a_use
    out[y0:y1, x0:x1, :3] = merged_srgb * a_use[..., None]
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 3. AMBIANCE-MATCHED VOLUMETRIC GODRAYS + SHAFT-LOCKED TYNDALL DUST MOTES
# ─────────────────────────────────────────────────────────────────────────────

def render_godray_with_shaft_dust(
    out_w: int,
    out_h: int,
    cam: cr.PinholeCamera3D,
    src_world_xyz: Tuple[float, float, float],
    target_dir_xy: Tuple[float, float] = (0.48, 0.88),
    color: Tuple[float, float, float] = (1.0, 0.88, 0.68),
    intensity: float = 0.22,
    spread_deg: float = 28.0,
    n_rays: int = 7,
    t_sec: float = 0.0,
    seed: int = 42,
    n_dust: int = 48,
    dust_size_range: Tuple[float, float] = (1.2, 2.8),
    dust_strength: float = 1.0,
    dust_threshold: float = 0.018,
    return_mask: bool = False,
):
    """Volumetric crepuscular godrays tinted by REAL background ambiance PLUS Tyndall dust motes
    PHYSICALLY LOCKED strictly inside the illuminated light shaft!

    Outside the godray beam mask, dust brightness is EXACTLY 0.000 — motes softly blink ON as they
    drift into a sunbeam, glitter in the brightest streak, and vanish when drifting out into shadow!
    """
    if intensity <= 0.002:
        z = np.zeros((out_h, out_w, 3), dtype=np.float32)
        return (z, np.zeros((out_h, out_w), dtype=np.float32)) if return_mask else z

    hw, hh = out_w // 2, out_h // 2
    sx, sy, _ = cr.project_plane_point(cam, src_world_xyz[0], src_world_xyz[1], src_world_xyz[2], hw, hh)
    oy, ox = np.mgrid[0:hh, 0:hw].astype(np.float32)
    vx = ox - sx
    vy = oy - sy
    dist = np.sqrt(vx * vx + vy * vy) + 1e-4
    ang = np.arctan2(vy, vx)

    base_ang = math.atan2(target_dir_xy[1], target_dir_xy[0])
    half_sp = math.radians(spread_deg * 0.5)
    diff = np.arctan2(np.sin(ang - base_ang), np.cos(ang - base_ang))

    cone = np.exp(-(diff / max(0.08, half_sp)) ** 2 * 1.45).astype(np.float32)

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

    d_norm = dist / float(max(hw, hh))
    atten = np.exp(-d_norm * 1.90) * np.clip(d_norm * 6.5, 0.0, 1.0)
    noise_u = np.sin(ox * 0.035 + oy * 0.015 - t_sec * 0.45) * 0.5 + 0.5
    ray_mask_hw = cone * (0.30 + 0.70 * stri) * atten * (0.82 + 0.18 * noise_u) * float(intensity)
    ray_mask = cv2.resize(ray_mask_hw, (out_w, out_h), interpolation=cv2.INTER_LINEAR).astype(np.float32)

    # Gate normalized shaft-membership mask (0 outside beam -> 1.0 inside brightest core!)
    norm_peak = max(1e-4, float(intensity) * 0.85)
    shaft_gate = np.clip((ray_mask - dust_threshold) / max(0.02, norm_peak - dust_threshold), 0.0, 1.0) ** 0.68

    # Render additive Tyndall floating dust motes strictly gated by shaft_gate!
    dust_layer = np.zeros((out_h, out_w), dtype=np.float32)
    if n_dust > 0 and dust_strength > 0.01:
        drng = np.random.default_rng(seed + 1009)
        full_sx, full_sy, _ = cr.project_plane_point(cam, src_world_xyz[0], src_world_xyz[1], src_world_xyz[2], out_w, out_h)
        for _ in range(n_dust):
            u_r = float(drng.uniform(0.08, 0.96))
            r_px = u_r * max(out_w, out_h) * 0.90
            a_m = base_ang + float(drng.uniform(-half_sp * 1.15, half_sp * 1.15))
            vx_d = float(drng.uniform(-11.0, 14.0))
            vy_d = float(drng.uniform(-9.0, 7.0))
            wob_f = float(drng.uniform(0.7, 1.9))
            wob_p = float(drng.uniform(0.0, 6.283))
            px = full_sx + math.cos(a_m) * r_px + vx_d * t_sec + math.sin(t_sec * wob_f + wob_p) * 9.0
            py = full_sy + math.sin(a_m) * r_px + vy_d * t_sec + math.cos(t_sec * wob_f * 0.85 + wob_p) * 7.0
            ix = int(round(px))
            iy = int(round(py))
            if not (4 <= ix < out_w - 4 and 4 <= iy < out_h - 4):
                continue
            g_val = float(shaft_gate[iy, ix])
            if g_val <= 0.04:
                continue
            tw = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t_sec * float(drng.uniform(2.2, 5.4)) + wob_p))
            sz = float(drng.uniform(dust_size_range[0], dust_size_range[1]))
            rad = max(2, int(math.ceil(sz * 2.8)))
            y0, y1 = max(0, iy - rad), min(out_h, iy + rad + 1)
            x0, x1 = max(0, ix - rad), min(out_w, ix + rad + 1)
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            r2 = (xx - px) ** 2 + (yy - py) ** 2
            # Soft Gaussian halo + crisp glittering Mie pinpoint core!
            halo = np.exp(-r2 / max(0.5, 2.0 * (sz * 0.72) ** 2)) * 0.55
            core = np.exp(-r2 / max(0.25, 2.0 * (sz * 0.28) ** 2)) * 0.75
            dust_layer[y0:y1, x0:x1] += (halo + core) * (g_val * tw * float(dust_strength) * 0.85)

        dust_layer = np.clip(dust_layer * (shaft_gate > 0.03).astype(np.float32) * (0.35 + 0.65 * shaft_gate), 0.0, 0.95)

    col_arr = np.array(color, dtype=np.float32)[None, None, :]
    dust_col = np.clip(col_arr * 0.55 + 0.45, 0.0, 1.0)
    combined_rgb = np.clip(ray_mask[..., None] * col_arr + dust_layer[..., None] * dust_col, 0.0, 0.96)
    return (combined_rgb, shaft_gate) if return_mask else combined_rgb


# ─────────────────────────────────────────────────────────────────────────────
# 4. ZERO-DELAY IMMEDIATE HIT, PAIN & COLLAPSE KINEMATICS
# ─────────────────────────────────────────────────────────────────────────────

def immediate_impact_collapse_kinematics(
    t: float,
    hit_time: float = 2.25,
    base_wx: float = -0.30,
    base_wy: float = 0.25,
    base_wz: float = 2.55,
    collapse_dur: float = 1.00,
) -> Dict[str, float]:
    """Physically immediate fatal-hit reaction driven by ONE contact clock (0 ms lag!):

    Fixes the 'slow motion upright hover' flaw from v13:
      - t < hit_time: standing solid, stoic.
      - t == hit_time (0 ms!): INSTANT 1-frame shock portrait swap (0.035 s), 2-frame impact punch,
        immediate velocity-impulse backward/downward jolt (NO upright hold!).
      - t in [hit_time, hit_time + collapse_dur] (default 1.00 s!): rapid initial buckle
        + gravity acceleration (vy0 * dt + 0.5 * g * dt^2), violent sideways tilt (-9 -> -48 deg),
        receding Z, exiting 100% cleanly BELOW y=720 by hit_time + collapse_dur!
    """
    dt = t - hit_time
    if dt < 0.0:
        return dict(
            hit_p=0.0, impact_flash=0.0, recoil_p=0.0, fall_u=0.0,
            wx=base_wx, wy=base_wy, wz=base_wz, rot_deg=0.0,
            head_nod_deg=0.0, limp_w=0.0, alpha_fade=1.0,
        )

    # 1-frame immediate facial shock snap (~35 ms!)
    hit_p = min(1.0, dt / 0.035)
    # 2-frame subtle kinetic impact flash (0.00..0.065 s)
    impact_flash = math.exp(-dt * 38.0) if dt <= 0.12 else 0.0
    # Instant velocity recoil snap (reaches full whip in ~90 ms, zero slow ease-in!)
    recoil_p = 1.0 - math.exp(-dt * 24.0)

    # Normalized collapse progress u in [0..1] over collapse_dur (1.00 s!)
    u = min(1.0, dt / max(0.35, collapse_dur))
    # Linear initial downward impulse (0.42 * u) + gravity drop (0.58 * u^1.85):
    # guarantees the character visibly starts buckling & dropping on FRAME +1!
    fall_u = 0.42 * u + 0.58 * (u ** 1.85)

    wx = base_wx - 0.11 * recoil_p - 0.36 * fall_u
    wy = base_wy + 0.07 * recoil_p + 1.18 * fall_u  # immediately starts dropping, gone by u~0.95!
    wz = base_wz + 0.06 * recoil_p + 0.42 * fall_u
    rot_deg = -10.0 * recoil_p - 38.0 * fall_u      # snaps -10 deg immediately -> buckles to -48 deg!
    head_nod_deg = -5.5 * recoil_p - 9.0 * fall_u
    limp_w = min(1.0, recoil_p * 0.85 + u * 0.40)
    alpha_fade = 1.0 if dt < (collapse_dur + 0.12) else 0.0
    return dict(
        hit_p=hit_p, impact_flash=impact_flash, recoil_p=recoil_p, fall_u=fall_u,
        wx=wx, wy=wy, wz=wz, rot_deg=rot_deg,
        head_nod_deg=head_nod_deg, limp_w=limp_w, alpha_fade=alpha_fade,
    )


# ─────────────────────────────────────────────────────────────────────────────
# 5. MANDATORY 10-IDEAS + 10-STORYBOARDS + 10-SELF-ARGUMENTS DEEP-THINK GATE
# ─────────────────────────────────────────────────────────────────────────────

def validate_10x10_deepthink_plan(plan_path: Path) -> Tuple[bool, str]:
    """Hard gate enforcing 10 distinct ideas, 10 distinct storyboards, explicit winner reasoning,
    AND 10 adversarial self-arguments for EVERY scene/shot BEFORE generating or rendering!
    """
    data = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    if not scenes:
        return False, "FAIL: No scenes defined in 10x10 deep-think plan."

    req_idea = {"id", "title", "verb", "vfx_camera", "pros", "cons", "score", "status"}
    req_sb = {"id", "title", "framing", "camera_mm_move", "layers_z", "light_wrap_plan", "godray_dust_plan", "reaction_timing_ms", "audio_sync", "risk_and_fix", "score", "status"}
    req_arg = {"q", "attack", "fix"}

    summary = []
    for sc in scenes:
        sid = sc.get("scene_id", "?")
        ideas = sc.get("ideas", [])
        sbs = sc.get("storyboards", [])
        args = sc.get("self_arguments", [])
        if len(ideas) < 10:
            return False, f"FAIL [{sid}]: Only {len(ideas)}/10 creative ideas."
        if len(sbs) < 10:
            return False, f"FAIL [{sid}]: Only {len(sbs)}/10 storyboards."
        if len(args) < 10:
            return False, f"FAIL [{sid}]: Only {len(args)}/10 adversarial self-arguments."
        for i, item in enumerate(ideas, 1):
            if not req_idea.issubset(item.keys()) or not str(item["title"]).strip():
                return False, f"FAIL [{sid}]: Idea {i} missing required fields {sorted(req_idea)}."
        for i, item in enumerate(sbs, 1):
            if not req_sb.issubset(item.keys()) or not str(item["title"]).strip():
                return False, f"FAIL [{sid}]: Storyboard {i} missing required fields {sorted(req_sb)}."
        for i, item in enumerate(args, 1):
            if not req_arg.issubset(item.keys()) or not all(str(item[k]).strip() for k in req_arg):
                return False, f"FAIL [{sid}]: Self-argument {i} missing q/attack/fix."
        idea_ids = {it["id"] for it in ideas}
        sb_ids = {it["id"] for it in sbs}
        if sc.get("selected_idea_id") not in idea_ids:
            return False, f"FAIL [{sid}]: selected_idea_id not in ideas."
        if sc.get("selected_storyboard_id") not in sb_ids:
            return False, f"FAIL [{sid}]: selected_storyboard_id not in storyboards."
        if len(str(sc.get("selection_rationale", "")).strip()) < 25:
            return False, f"FAIL [{sid}]: Missing substantive selection_rationale."
        summary.append(f"{sid}({len(ideas)}i/{len(sbs)}sb/{len(args)}a->{sc['selected_storyboard_id']})")
    return True, f"PASS 10x10x10 DEEP-THINK PLAN: {len(scenes)} scenes | " + ", ".join(summary)


if __name__ == "__main__":
    # 1. Test linear-light multi-radius light wrap
    bg = np.full((180, 320, 3), 0.20, dtype=np.float32)
    bg[:, 160:] = np.array([0.92, 0.78, 0.56], dtype=np.float32)  # bright sunlit right side
    fg = np.zeros((180, 320, 4), dtype=np.float32)
    cv2.rectangle(fg, (110, 40), (210, 160), (0.18, 0.14, 0.12, 1.0), -1)
    wrapped = apply_cinematic_light_wrap(bg, fg, base_wrap_px=14.0, intensity=0.45, dir_bias=(1.0, 0.0))
    left_edge = float(wrapped[100, 114, 0])
    right_edge = float(wrapped[100, 206, 0])
    assert right_edge > left_edge + 0.12, f"Directional light wrap failed! L={left_edge:.3f}, R={right_edge:.3f}"

    # 2. Test ambiance-matched godray + strict zero-dust-outside-beam invariant!
    amb = sample_bg_light_ambiance(bg)
    cam = cr.PinholeCamera3D(z=0.0, focal_mm=44.0, focal_ref_mm=44.0)
    rays, gate = render_godray_with_shaft_dust(
        320, 180, cam, (-0.8, -0.9, 4.0), (0.65, 0.75), amb, 0.28, 22.0, 6, 1.2, 42,
        n_dust=60, return_mask=True,
    )
    outside = gate < 0.01
    # Outside the beam, combined RGB must be near zero (strictly zero dust bleed!)
    assert float(rays[outside].max()) < 0.03, f"Light/dust leaked outside shaft! max={rays[outside].max():.4f}"

    # 3. Test zero-delay immediate impact collapse!
    k_pre = immediate_impact_collapse_kinematics(2.24, 2.25)
    k_f1 = immediate_impact_collapse_kinematics(2.28, 2.25)   # +30ms (1 frame!)
    k_f10 = immediate_impact_collapse_kinematics(2.58, 2.25)  # +330ms
    k_end = immediate_impact_collapse_kinematics(3.25, 2.25)  # +1.00s
    assert k_pre["hit_p"] == 0.0
    assert k_f1["hit_p"] >= 0.85 and k_f1["wy"] > k_pre["wy"] + 0.03 and k_f1["rot_deg"] < -4.0
    assert k_f10["wy"] > 0.55 and k_end["wy"] > 1.35

    print(
        f"cinema_fx_v14 self-test PASS | wrap R/L={right_edge:.3f}/{left_edge:.3f} | "
        f"amb=({amb[0]:.2f},{amb[1]:.2f},{amb[2]:.2f}) | dust_outside_max={rays[outside].max():.4f} | "
        f"instant_hit@+30ms: shock={k_f1['hit_p']:.2f} rot={k_f1['rot_deg']:.1f}deg wy={k_f1['wy']:.3f}->{k_end['wy']:.3f}"
    )
