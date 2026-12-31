#!/usr/bin/env python3
"""NEXUS-3D Supreme v11.0 — Unified 3D Pinhole Camera Rig, True Perspective Parallax & Nuke-Style Light-Wrap.

Replaces disconnected linear parallax multipliers with ONE physically coherent 3D virtual pinhole camera
(36mm full-frame sensor equivalent) projecting background depth maps, Z-space typography, monumental
hero cutouts, articulated props, and foreground framing columns from the exact same nodal point.

Features:
  - True focal-length lens optics (24mm wide / 35mm doc / 50mm eye / 85mm portrait)
  - Exact 1/Z EPI lateral parallax disparity: Δx = f_px * (X - cam_x) / (Z - cam_z)
  - Exact 3D rotation homography H = K * R(yaw, pitch, roll) * K^-1
  - True Arc/Orbit camera helper (keeps hero locked while temple swings in 3D!)
  - True Hitchcock Dolly-Zoom (Vertigo effect): focal_mm = focal_0 * (ΔZ_hero / Z_hero)
  - Depth-coupled rack-focus bokeh: CoC(Z) ∝ |1/Z_focus - 1/Z|
  - Foundry-Nuke-style real-time background light-wrap + black-point/tint color match
  - Automated 10-Round Pre-Action Critique Ledger validator
"""
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

SENSOR_W_MM = 36.0

LENS_PRESETS_MM = {
    "wide_24": 24.0,     # ~73.7 deg HFOV — monumental architecture & dramatic depth separation
    "doc_35": 35.0,      # ~54.4 deg HFOV — prestige documentary storytelling
    "eye_50": 50.0,      # ~39.6 deg HFOV — natural human perspective & intimacy
    "portrait_85": 85.0, # ~24.4 deg HFOV — heroic close-up, compressed background bokeh
}


@dataclass
class PinholeCamera3D:
    x: float = 0.0          # lateral world meters (+right)
    y: float = 0.0          # vertical world meters (+down in image-plane coords, negative=camera rises UP)
    z: float = 0.0          # forward dolly world meters (+into scene toward subject)
    yaw_deg: float = 0.0    # rotate view left/right around Y (+looks right)
    pitch_deg: float = 0.0  # tilt view up/down around X (+looks up slightly!)
    roll_deg: float = 0.0   # Dutch roll around Z (+CW)
    focal_mm: float = 35.0
    focal_ref_mm: float = 35.0
    focus_z: float = 2.6    # world meters locked in razor focus
    dof_max: float = 4.2    # max Gaussian bokeh sigma for far/near out-of-focus planes

    def f_px(self, out_w: int) -> float:
        return out_w * (self.focal_mm / SENSOR_W_MM)

    def K(self, out_w: int, out_h: int) -> np.ndarray:
        f = self.f_px(out_w)
        return np.array([[f, 0.0, out_w * 0.5], [0.0, f, out_h * 0.5], [0.0, 0.0, 1.0]], dtype=np.float32)

    def R(self) -> np.ndarray:
        """Camera rotation matrix (yaw -> pitch -> roll) in image-plane axes (+X right, +Y down, +Z forward)."""
        ya = math.radians(self.yaw_deg)
        pi = math.radians(self.pitch_deg)
        ro = math.radians(self.roll_deg)
        cy, sy = math.cos(ya), math.sin(ya)
        cp, sp = math.cos(pi), math.sin(pi)
        cr, sr = math.cos(ro), math.sin(ro)
        # Yaw around Y
        Ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float32)
        # Pitch around X (+pitch tilts gaze UP -> maps +Z toward -Y)
        Rx = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]], dtype=np.float32)
        # Roll around Z
        Rz = np.array([[cr, -sr, 0.0], [sr, cr, 0.0], [0.0, 0.0, 1.0]], dtype=np.float32)
        return (Rz @ Rx @ Ry).astype(np.float32)


def dolly_zoom_focal(base_focal_mm: float, z_hero_world: float, cam_z: float) -> float:
    """Exact Hitchcock Vertigo equation: keeps hero CONSTANT angular size while stretching/compressing BG."""
    dz = max(0.35, z_hero_world - cam_z)
    return float(base_focal_mm * (dz / z_hero_world))


def arc_orbit_pose(
    angle_deg: float,
    z_pivot: float,
    radius_m: float = 1.6,
    base_focal_mm: float = 38.0,
    cam_y: float = 0.0,
    pitch_deg: float = 0.0,
    roll_deg: float = 0.0,
    focus_z: Optional[float] = None,
) -> PinholeCamera3D:
    """True 3D camera arc orbiting around (0, 0, z_pivot) while auto-yawing to keep hero dead-locked."""
    th = math.radians(angle_deg)
    cx = radius_m * math.sin(th)
    cz = z_pivot - radius_m * math.cos(th)
    # Shift origin so resting pose angle_deg=0 sits at z=0
    cz_rel = cz - (z_pivot - radius_m)
    yaw_lock = angle_deg  # exact target-lock: keeps hero centered while FG & BG swing oppositely in 3D!
    return PinholeCamera3D(
        x=cx, y=cam_y, z=cz_rel,
        yaw_deg=yaw_lock, pitch_deg=pitch_deg, roll_deg=roll_deg,
        focal_mm=base_focal_mm, focal_ref_mm=base_focal_mm,
        focus_z=z_pivot if focus_z is None else focus_z,
    )


def depth_norm_to_meters(d_norm: np.ndarray, z_near: float = 3.2, z_far: float = 16.0, gamma: float = 1.45) -> np.ndarray:
    """Convert Depth-Anything-V2 normalized depth [1=near..0=far] into physical meters."""
    d = np.clip(d_norm.astype(np.float32), 0.0, 1.0)
    return z_near + ((1.0 - d) ** gamma) * (z_far - z_near)


def coc_blur_factor(z_m: float, focus_z: float, aperture_k: float = 2.1) -> float:
    """Thin-lens Circle of Confusion factor in [0..1] proportional to |1/Z_focus - 1/Z|."""
    inv_diff = abs((1.0 / max(0.3, focus_z)) - (1.0 / max(0.3, z_m)))
    return float(np.clip(inv_diff * aperture_k, 0.0, 1.0))


def render_bg_3d_pinhole(
    rgb_f32: np.ndarray,
    depth_norm: np.ndarray,
    cam: PinholeCamera3D,
    out_w: int,
    out_h: int,
    z_near: float = 3.2,
    z_far: float = 16.0,
    z_gamma: float = 1.45,
    overscan: float = 1.18,
    n_iters: int = 4,
    depth_smooth_sigma: float = 2.6,
    aperture_k: float = 1.85,
    haze_color: Tuple[float, float, float] = (0.68, 0.56, 0.42),
    haze_strength: float = 0.04,
) -> Tuple[np.ndarray, np.ndarray]:
    """Ray-marched 3D pinhole projection of an RGB+Depth plate with true FOV, yaw/pitch/roll & CoC bokeh.

    Returns (frame_rgb_f32, z_meters_out) so foreground cutouts & light-wrap stay optically matched!
    """
    sh, sw = rgb_f32.shape[:2]
    d_sm = cv2.GaussianBlur(np.clip(depth_norm.astype(np.float32), 0.0, 1.0), (0, 0), depth_smooth_sigma)
    z_map = depth_norm_to_meters(d_sm, z_near=z_near, z_far=z_far, gamma=z_gamma)

    # Pixel coordinates in output frame
    oy, ox = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    f_cur = cam.f_px(out_w)
    f_ref = out_w * (cam.focal_ref_mm / SENSOR_W_MM)

    # Normalized ray direction in current camera frame
    dx_c = (ox - out_w * 0.5) / f_cur
    dy_c = (oy - out_h * 0.5) / f_cur
    rays_c = np.stack([dx_c, dy_c, np.ones_like(dx_c)], axis=-1)  # (H, W, 3)

    # Rotate rays from current camera back into world/reference camera orientation (R^T)
    R_inv = cam.R().T
    rays_w = rays_c @ R_inv.T  # (H, W, 3)
    rw_x, rw_y, rw_z = rays_w[..., 0], rays_w[..., 1], np.maximum(rays_w[..., 2], 0.15)

    # Base source overscan mapping (prevents border reveal during wide orbits/dolly-outs)
    sc_base = max(sw / out_w, sh / out_h) / max(1.0, overscan)

    # Fixed-point ray-surface intersection on metric depth map Z_map(sx, sy)
    z_est = np.full((out_h, out_w), 0.5 * (z_near + z_far), dtype=np.float32)
    sx = ox * sc_base + (sw - out_w * sc_base) * 0.5
    sy = oy * sc_base + (sh - out_h * sc_base) * 0.5

    for _ in range(n_iters):
        # Ray intersection: P_w = C + t * ray_w, with P_z ≈ z_est => t = (z_est - cam.z) / rw_z
        t_ray = np.maximum(0.4, (z_est - cam.z) / rw_z)
        px_w = cam.x + t_ray * rw_x
        py_w = cam.y + t_ray * rw_y
        pz_w = np.maximum(0.5, z_est)
        # Re-project world point into reference camera (0,0,0, focal_ref)
        u_out = out_w * 0.5 + f_ref * (px_w / pz_w)
        v_out = out_h * 0.5 + f_ref * (py_w / pz_w)
        sx = (u_out - out_w * 0.5) * sc_base + sw * 0.5
        sy = (v_out - out_h * 0.5) * sc_base + sh * 0.5
        z_est = cv2.remap(z_map, sx.astype(np.float32), sy.astype(np.float32),
                          interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    bg = cv2.remap(rgb_f32, sx.astype(np.float32), sy.astype(np.float32),
                   interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

    # Subtle aerial depth tone (strictly restrained, zero fog soup!)
    if haze_strength > 0.001:
        hf = haze_strength * np.clip((z_est - z_near) / max(1.0, z_far - z_near), 0.0, 1.0) ** 1.3
        hc = np.array(haze_color, dtype=np.float32)
        bg = bg * (1.0 - hf[..., None]) + hc * hf[..., None]

    # Physically accurate thin-lens Circle of Confusion bokeh!
    if cam.dof_max > 0.15:
        inv_diff = np.abs((1.0 / max(0.3, cam.focus_z)) - (1.0 / np.maximum(0.4, z_est)))
        coc = np.clip(inv_diff * aperture_k, 0.0, 1.0)
        b_mid = cv2.GaussianBlur(bg, (0, 0), sigmaX=cam.dof_max * 0.45, sigmaY=cam.dof_max * 0.45)
        b_far = cv2.GaussianBlur(bg, (0, 0), sigmaX=cam.dof_max, sigmaY=cam.dof_max)
        w1 = np.clip(coc * 2.0, 0.0, 1.0)[..., None]
        w2 = np.clip((coc - 0.5) * 2.0, 0.0, 1.0)[..., None]
        bg = bg * (1.0 - w1) + b_mid * w1
        bg = bg * (1.0 - w2) + b_far * w2

    return np.clip(bg, 0.0, 1.0), z_est


def project_plane_point(cam: PinholeCamera3D, x_w: float, y_w: float, z_w: float, out_w: int, out_h: int) -> Tuple[float, float, float]:
    """Project a 3D world point (X, Y, Z) through PinholeCamera3D -> (screen_x, screen_y, scale_factor)."""
    # Translate relative to camera nodal point
    p = np.array([x_w - cam.x, y_w - cam.y, z_w - cam.z], dtype=np.float32)
    # Rotate into current camera space
    pc = cam.R() @ p
    pz = max(0.25, float(pc[2]))
    f_cur = cam.f_px(out_w)
    sx = out_w * 0.5 + f_cur * (float(pc[0]) / pz)
    sy = out_h * 0.5 + f_cur * (float(pc[1]) / pz)
    # Scale multiplier relative to reference focal length & resting distance z_w
    scale_mult = (cam.focal_mm / cam.focal_ref_mm) * (z_w / pz)
    return sx, sy, scale_mult


def warp_card_3d(
    pm: np.ndarray,
    cam: PinholeCamera3D,
    world_x: float,
    world_y: float,
    world_z: float,
    base_scale_x: float,
    base_scale_y: float,
    out_w: int,
    out_h: int,
    anchor_x: Optional[float] = None,
    anchor_y: Optional[float] = None,
    rot_deg: float = 0.0,
    op: float = 1.0,
    enable_card_tilt: bool = True,
    apply_dof: bool = False,
) -> Tuple[np.ndarray, np.ndarray]:
    """Project any RGBA premultiplied cutout card through the EXACT SAME PinholeCamera3D as the background!

    Supports subtle 3D yaw/pitch perspective tilt (homography) so cards never slide flat against orbiting rooms.
    Returns (warped_pm_rgba, matrix_3x3_or_2x3).
    """
    if op <= 0.002:
        return np.zeros((out_h, out_w, 4), dtype=np.float32), np.eye(3, dtype=np.float32)
    sh, sw = pm.shape[:2]
    ax = sw * 0.5 if anchor_x is None else anchor_x
    ay = sh * 0.5 if anchor_y is None else anchor_y

    dst_x, dst_y, sc_m = project_plane_point(cam, world_x, world_y, world_z, out_w, out_h)
    sx = base_scale_x * sc_m
    sy = base_scale_y * sc_m
    # Slight roll coupling with camera roll
    tot_rot = rot_deg + cam.roll_deg
    ang = math.radians(tot_rot)
    ca, sa = math.cos(ang), math.sin(ang)

    M2 = np.array([
        [ca * sx, sa * sy, 0.0],
        [-sa * sx, ca * sy, 0.0],
    ], dtype=np.float32)
    M2[0, 2] = dst_x - (M2[0, 0] * ax + M2[0, 1] * ay)
    M2[1, 2] = dst_y - (M2[1, 0] * ax + M2[1, 1] * ay)

    if enable_card_tilt and (abs(cam.yaw_deg) > 0.08 or abs(cam.pitch_deg) > 0.08):
        # Perspective tilt centered at projected card anchor for subtle true 3D plane foreshortening!
        K = cam.K(out_w, out_h)
        H_shift = np.array([[1, 0, -dst_x], [0, 1, -dst_y], [0, 0, 1]], dtype=np.float32)
        H_un = np.array([[1, 0, dst_x], [0, 1, dst_y], [0, 0, 1]], dtype=np.float32)
        # Damped 0.42x card tilt avoids extreme paper-thin distortion on close-up human faces
        tilt_cam = PinholeCamera3D(yaw_deg=cam.yaw_deg * 0.42, pitch_deg=cam.pitch_deg * 0.42, focal_mm=cam.focal_mm)
        H_rot = K @ tilt_cam.R() @ np.linalg.inv(K)
        M3 = np.vstack([M2, np.array([[0.0, 0.0, 1.0]], dtype=np.float32)])
        H = H_un @ H_rot @ H_shift @ M3
        wp = cv2.warpPerspective(pm, H, (out_w, out_h), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        mat = H
    else:
        wp = cv2.warpAffine(pm, M2, (out_w, out_h), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        mat = np.vstack([M2, np.array([[0.0, 0.0, 1.0]], dtype=np.float32)])

    if apply_dof and cam.dof_max > 0.2:
        cf = coc_blur_factor(world_z, cam.focus_z, aperture_k=2.0)
        sig = cf * cam.dof_max * 1.15
        if sig > 0.65:
            wp = cv2.GaussianBlur(wp, (0, 0), sigmaX=sig, sigmaY=sig)

    return (wp * op if op < 0.998 else wp), mat


def apply_light_wrap(
    canvas_bg: np.ndarray,
    fg_pm: np.ndarray,
    wrap_px: float = 14.0,
    intensity: float = 0.26,
    bg_threshold: float = 0.30,
) -> np.ndarray:
    """Foundry-Nuke-style real background light-wrap! Bleeds actual sunlit arch/room pixels
    softly around the hero's silhouette edge so cutouts look photographed in the same space.
    """
    if intensity <= 0.002:
        return fg_pm
    a = fg_pm[..., 3]
    # Inner silhouette rim mask (inside hero edge, faded smoothly inward)
    a_blur = cv2.GaussianBlur(a, (0, 0), sigmaX=wrap_px * 0.55, sigmaY=wrap_px * 0.55)
    rim = np.clip((a - a_blur) * 3.0, 0.0, 1.0) * a
    # Real blurred bright background values
    bg_b = cv2.GaussianBlur(canvas_bg, (0, 0), sigmaX=wrap_px, sigmaY=wrap_px)
    bg_luma = 0.299 * bg_b[..., 0] + 0.587 * bg_b[..., 1] + 0.114 * bg_b[..., 2]
    lift = np.clip((bg_luma - bg_threshold) / max(0.05, 1.0 - bg_threshold), 0.0, 1.0)
    wrap_col = bg_b * (lift * rim * intensity)[..., None]
    out = fg_pm.copy()
    # Screen-like additive blend strictly on premultiplied RGB
    out[..., :3] = np.clip(fg_pm[..., :3] + wrap_col * fg_pm[..., 3:4], 0.0, 1.0)
    return out


def match_black_and_tint(pm: np.ndarray, bg_rgb: np.ndarray, black_blend: float = 0.42, warm_match: float = 0.14) -> np.ndarray:
    """Lifts FG cutout black-point slightly toward the room's real shadow floor (bg p05)
    and nudges highlights gently toward the room's ambient tint — eliminates 'pasted sticker' look.
    """
    a = pm[..., 3:4]
    valid = a[..., 0] > 0.25
    if not np.any(valid):
        return pm
    bg_p05 = np.percentile(bg_rgb.reshape(-1, 3), 5, axis=0).astype(np.float32)
    bg_med = np.median(bg_rgb.reshape(-1, 3), axis=0).astype(np.float32)
    bg_tint = bg_med / (np.mean(bg_med) + 1e-5)

    out = pm.copy()
    rgb = np.divide(pm[..., :3], np.maximum(a, 1e-4))
    # Gentle black-point lift toward real ambient room shadow
    rgb = bg_p05 * black_blend + rgb * (1.0 - black_blend * 0.65)
    # Soft ambient tint balance
    rgb = rgb * (1.0 - warm_match + warm_match * bg_tint)
    out[..., :3] = np.clip(rgb, 0.0, 1.0) * a
    return out


def cast_bg_drop_shadow(canvas_bg: np.ndarray, fg_pm: np.ndarray, dx: float = 28.0, dy: float = 18.0, sigma: float = 28.0, strength: float = 0.24) -> np.ndarray:
    """Subtle directional ambient shadow cast onto the room air/architecture behind the hero (upper-left key light)."""
    if strength <= 0.002:
        return canvas_bg
    sh_a = fg_pm[..., 3]
    M = np.array([[1.0, 0.0, dx], [0.0, 1.0, dy]], dtype=np.float32)
    sh = cv2.warpAffine(sh_a, M, (canvas_bg.shape[1], canvas_bg.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0.0)
    sh = cv2.GaussianBlur(sh, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return canvas_bg * (1.0 - sh[..., None] * strength)


def validate_10_round_critique(path: Path) -> Tuple[bool, str]:
    """Validate mandatory pre-action 10-round Devil's Advocate critique JSON before rendering any scene."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rounds = data.get("rounds", [])
    if len(rounds) < 10:
        return False, f"FAIL: Only {len(rounds)}/10 critique rounds completed."
    req = {"q", "attack", "fix"}
    for i, r in enumerate(rounds, 1):
        if not req.issubset(r.keys()) or not all(str(r[k]).strip() for k in req):
            return False, f"FAIL: Round {i} missing q/attack/fix."
    if not str(data.get("conclusion", "")).strip():
        return False, "FAIL: Missing final signed conclusion."
    return True, f"PASS: {len(rounds)}/10 adversarial critique rounds complete -> {data.get('conclusion', '')[:80]}"


if __name__ == "__main__":
    # Self-test exact pinhole invariants!
    cam0 = PinholeCamera3D(x=0.0, y=0.0, z=0.0, focal_mm=38.0, focal_ref_mm=38.0)
    cam_r = arc_orbit_pose(12.0, z_pivot=2.5, radius_m=2.5, base_focal_mm=38.0)
    p_fg = project_plane_point(cam_r, 0.0, 0.0, 1.1, 1280, 720)
    p_h = project_plane_point(cam_r, 0.0, 0.0, 2.5, 1280, 720)
    p_bg = project_plane_point(cam_r, 0.0, 0.0, 9.0, 1280, 720)
    assert abs(project_plane_point(cam0, 0.0, 0.0, 2.5, 1280, 720)[2] - 1.0) < 1e-4
    # Dolly-zoom invariance check: hero scale MUST stay 1.000!
    f_dz = dolly_zoom_focal(50.0, z_hero_world=2.5, cam_z=0.7)
    cam_dz = PinholeCamera3D(z=0.7, focal_mm=f_dz, focal_ref_mm=50.0)
    s_h = project_plane_point(cam_dz, 0.0, 0.0, 2.5, 1280, 720)[2]
    s_bg = project_plane_point(cam_dz, 0.0, 0.0, 10.0, 1280, 720)[2]
    assert abs(s_h - 1.0) < 1e-4, f"Dolly zoom failed! s_h={s_h}"
    assert s_bg < 0.80, f"BG should widen strongly! s_bg={s_bg}"
    print(f"camera_rig_3d self-test PASS | Orbit@12deg: FG_x={p_fg[0]:.1f} Hero_x={p_h[0]:.1f} BG_x={p_bg[0]:.1f} | DollyZoom: Hero_sc={s_h:.3f} BG_sc={s_bg:.3f} (f={f_dz:.1f}mm)")
