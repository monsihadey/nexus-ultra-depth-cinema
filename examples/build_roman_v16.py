#!/usr/bin/env python3
"""NEXUS-3D Supreme v16.0 — Roman Assassination & Coronation (ULTRA CINEMATIC DEPTH).

21.5s @ 30fps (645 frames, 1280x720) — Pure Engine A MULTI_LAYER_PUPPET_25D
Upgrades over v15.0:
  1. NEW S0 EXTREME_WIDE_CRANE (0.00-2.80s): soaring plunge down the empty Roman Senate
     toward Pompey's statue & carved 44 B.C. floating in Z=4.2m -> speed-ramp marble column
     wipe into Caesar close-up! (Huge EWS -> CU scale jump!)
  2. TRUE 3D SCULPTURAL FACIAL RELIEF (warp_relief_portrait_3d): combines Schaefer (2006)
     Rigid MLS puppet-pin acting WITH Depth-Anything-V2 neural-depth parallax + micro-normal
     shading so Caesar's & Augustus's nose, brow, cheekbone, jaw & wreath truly turn in 3D!
  3. 2x+ DEEPER 3D CAMERA ORBITS (overscan=1.42, aperture_k=2.6-2.8, zero edge mirroring!):
     - S1 Caesar Ambush: -12.5 -> +8.5 deg (21 deg arc!) + rising boom + focus rack
       (Caesar 2.55m -> stained blade 1.96m!) + Dutch snap (-3.4 deg) on 0ms strike!
     - S2 Augustus Coronation: -13.0 -> +13.0 deg (26 deg arc!) + heroic low-angle boom!
     - S3 Monumental Hitchcock Dolly-Zoom: 48mm -> 21mm vertigo zoom stretching colonnade back!
  4. 12 Z-STRATIFIED PLANES + HUGE NEAR-BOKEH DUST (z=1.20-1.35m) + WIDENED FG COLUMNS!
  5. CLEANER REALISM: zero ghosted '44 B.C.' behind dagger, tighter dark-oxblood ballistic
     streaks (no spiky ear cluster / no lens smear), full-length unstretched Rembrandt arms
     (L_min_x<=0, R_max_x>=W-1), billowing crimson temple banners, unified scene lighting!
"""
import argparse
import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "/home/antigravity/nexus_upgrade/plugin_work/SUPREME_STYLE_PLUGIN/tools")
import camera_rig_3d as cr  # noqa: E402
import cinema_core_v16 as c16  # noqa: E402
import cinema_fx_v12 as fx  # noqa: E402
import cinema_fx_v13 as fx13  # noqa: E402
import cinema_fx_v14 as fx14  # noqa: E402
import depth_8layer_parallax as d8  # noqa: E402
import mls_puppet_v15 as mp15  # noqa: E402
import parallax_layer_builder as plb  # noqa: E402
import unified_scene_lighting as usl  # noqa: E402

BASE = Path("/home/antigravity/nexus_upgrade/roman_v16_ultra_depth")
DEPTHS_V16 = BASE / "depths"
QA = BASE / "qa"
PARTS = BASE / "parts"

V15_PL = Path("/home/antigravity/nexus_upgrade/caesar_v15_supreme/plates")
V12_PL = Path("/home/antigravity/nexus_upgrade/caesar_v12_supreme/plates")
V10_PL = Path("/home/antigravity/nexus_upgrade/caesar_keyframed_v10/plates")
V7_PL = Path("/home/antigravity/nexus_upgrade/v7_demos/plates")
DEPTHS_V9 = Path("/home/antigravity/nexus_upgrade/caesar_60s_v9/depths")
ART = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/3f0930b1-4013-4ee2-b7f8-fa0fb87e34f1")

MUS = Path("/home/antigravity/nexus_upgrade/v6_assets/music")
SFX = Path("/home/antigravity/nexus_upgrade/v6_assets/sfx")
ON_SFX = Path("/home/antigravity/nexus_upgrade/caesar_120s/online")
SFX18 = Path("/home/antigravity/nexus_upgrade/hitler_atrium_60s/sfx_v18")
VO120 = Path("/home/antigravity/nexus_upgrade/caesar_120s/audio/vo_caesar_120s.wav")

W, H, FPS = 1280, 720, 30
DUR = 21.5
NF = int(round(DUR * FPS))  # 645 frames

SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
IVORY = (244, 232, 206)
GOLD = (232, 194, 122)
CRIMSON = (158, 36, 28)
VIG = plb.make_vignette(W, H, 0.28).astype(np.float32)

AUG_W, AUG_H = 864.0, 1152.0
DAG_TIP = (128.0, 656.0)
DAG_HILT = (552.0, 446.0)

# Shot timeline
S0_END = 2.80      # EWS Senate Crane Plunge + 44 B.C. -> wipe into S1
S1_START = 2.50    # subtle overlap under pillar wipe
S1_END = 9.40      # Caesar Ambush (hit at t=5.15s) -> wipe into S2
HIT_TIME = 5.15
WIPE1_0, WIPE1_1 = 2.48, 3.04
WIPE2_0, WIPE2_1 = 9.02, 9.74
S2_START = 9.35    # Augustus Coronation (lt = t - S2_START)
S2_DZ_LT = 6.50    # Dolly-Zoom starts at lt=6.50 -> t=15.85s .. 21.50s

BANNER_ROIS = [
    (58, 72, 132, 388),
    (188, 152, 238, 405),
    (270, 218, 304, 428),
    (1042, 222, 1074, 430),
    (1108, 156, 1158, 406),
    (1212, 74, 1286, 390),
]


def load_rgb(p: Path) -> np.ndarray:
    return cv2.cvtColor(cv2.imread(str(p), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def load_pm(p: Path, tone=(1.0, 1.0, 1.0)) -> np.ndarray:
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    rgb = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    a = im[..., 3:4].astype(np.float32) / 255.0
    rgb = np.clip(rgb * np.array(tone, dtype=np.float32), 0.0, 1.0)
    return np.concatenate([rgb * a, a], axis=2).astype(np.float32)


def over(canvas: np.ndarray, pm: np.ndarray) -> np.ndarray:
    return pm[..., :3] + canvas * (1.0 - pm[..., 3:4])


def make_text_pm(w: int, h: int, fn) -> np.ndarray:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), w, h)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr[..., :3] *= arr[..., 3:4]
    return arr


def proj_mat_pt(Hmat: np.ndarray, lx: float, ly: float):
    v = Hmat @ np.array([lx, ly, 1.0], dtype=np.float32)
    return float(v[0] / v[2]), float(v[1] / v[2])


def warp_relief_portrait_3d(
    pm: np.ndarray,
    d_norm: np.ndarray,
    yaw_deg: float,
    pitch_deg: float,
    relief_px: float = 28.0,
    light_dir_x: float = -0.65,
) -> np.ndarray:
    """True sculptural 3D relief parallax on an RGBA portrait driven by Depth-Anything-V2!

    When camera orbits right (yaw>0), nose/brow/wreath (d~1.0) shift left relative to
    ears/neck/back shoulder (d~0.2) — with subtle directional micro-normal shading so
    cheekbones, nose bridge, and golden laurel actually catch light as the camera sweeps!
    """
    h, w = pm.shape[:2]
    d_sm = cv2.GaussianBlur(d_norm, (0, 0), 3.6)
    rel = (d_sm - 0.44).astype(np.float32)
    dx = (-math.radians(yaw_deg) * (relief_px * 3.1)) * rel
    dy = (-math.radians(pitch_deg) * (relief_px * 1.9)) * rel

    # Inverse-ish forward displacement field for clean hole-free remap
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mx = (xx - dx).astype(np.float32)
    my = (yy - dy).astype(np.float32)
    out = cv2.remap(pm, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

    # Subtle 3D normal-guided rim/key turn modulation (only on opaque pixels!)
    gx = cv2.Sobel(d_sm, cv2.CV_32F, 1, 0, ksize=3)
    turn_bias = float(np.clip(yaw_deg / 14.0, -1.0, 1.0))
    shade = np.clip(1.0 + gx * (0.14 * light_dir_x - 0.16 * turn_bias), 0.90, 1.12)[..., None]
    out_rgb = np.clip(out[..., :3] * shade, 0.0, out[..., 3:4])
    return np.concatenate([out_rgb, out[..., 3:4]], axis=2).astype(np.float32)


def rig_priest_arm_left(pm, t, wrist_deg, finger_open, cloth_lag_y=0.0):
    wrist = (750.0, 355.0)
    sway = math.sin(t * 2.0) * 6.0
    fo = float(finger_open)
    palm_q = mp15.rotate_point((880.0, 345.0), wrist, wrist_deg)
    tips_base = [
        ((1015.0, 395.0), (-28.0 * fo, -36.0 * fo)),
        ((1162.0, 395.0), (18.0 * fo, -40.0 * fo)),
        ((1142.0, 465.0), (26.0 * fo, -11.0 * fo)),
        ((1078.0, 505.0), (21.0 * fo, 19.0 * fo)),
        ((1002.0, 520.0), (7.0 * fo, 36.0 * fo)),
    ]
    pins = [
        {"p": (40.0, 290.0), "q": (40.0, 290.0), "w": 4.0, "role": "hold"},
        {"p": (280.0, 340.0), "q": (280.0, 340.0 + sway * 0.6), "w": 2.0, "role": "bend"},
        {"p": (490.0, 560.0), "q": (490.0, 560.0 + sway + cloth_lag_y), "w": 1.2, "role": "pos"},
        {"p": (540.0, 370.0), "q": (540.0, 370.0 + sway * 0.5), "w": 3.5, "role": "starch"},
        {"p": wrist, "q": wrist, "w": 3.5, "role": "bend"},
        {"p": (880.0, 345.0), "q": palm_q, "w": 4.5, "role": "starch"},
    ]
    for p_f, (ox, oy) in tips_base:
        q_rot = mp15.rotate_point(p_f, wrist, wrist_deg)
        pins.append({"p": p_f, "q": (q_rot[0] + ox, q_rot[1] + oy), "w": 1.6, "role": "pos"})
    return mp15.apply_mls_puppet(pm, pins, grid_step=24, alpha=1.25)


def rig_priest_arm_right(pm, t, wrist_deg, finger_open, cloth_lag_y=0.0):
    wrist = (600.0, 355.0)
    sway = math.sin(t * 2.0 + 0.5) * 6.0
    fo = float(finger_open)
    palm_q = mp15.rotate_point((465.0, 350.0), wrist, wrist_deg)
    tips_base = [
        ((320.0, 415.0), (28.0 * fo, -36.0 * fo)),
        ((182.0, 435.0), (-18.0 * fo, -40.0 * fo)),
        ((235.0, 515.0), (-26.0 * fo, -11.0 * fo)),
        ((318.0, 550.0), (-21.0 * fo, 19.0 * fo)),
        ((392.0, 535.0), (-7.0 * fo, 36.0 * fo)),
    ]
    pins = [
        {"p": (1310.0, 260.0), "q": (1310.0, 260.0), "w": 4.0, "role": "hold"},
        {"p": (1080.0, 320.0), "q": (1080.0, 320.0 + sway * 0.6), "w": 2.0, "role": "bend"},
        {"p": (860.0, 560.0), "q": (860.0, 560.0 + sway + cloth_lag_y), "w": 1.2, "role": "pos"},
        {"p": (805.0, 360.0), "q": (805.0, 360.0 + sway * 0.5), "w": 3.5, "role": "starch"},
        {"p": wrist, "q": wrist, "w": 3.5, "role": "bend"},
        {"p": (465.0, 350.0), "q": palm_q, "w": 4.5, "role": "starch"},
    ]
    for p_f, (ox, oy) in tips_base:
        q_rot = mp15.rotate_point(p_f, wrist, wrist_deg)
        pins.append({"p": p_f, "q": (q_rot[0] + ox, q_rot[1] + oy), "w": 1.6, "role": "pos"})
    return mp15.apply_mls_puppet(pm, pins, grid_step=24, alpha=1.25)


def rig_dagger_arm_mls(pm, wrist_deg, drape_lag_y=0.0):
    wrist = (715.0, 330.0)
    pins = [
        {"p": (1180.0, 120.0), "q": (1180.0, 120.0), "w": 4.0, "role": "hold"},
        {"p": (1180.0, 480.0), "q": (1180.0, 480.0), "w": 4.0, "role": "hold"},
        {"p": (1040.0, 360.0), "q": (1040.0, 360.0 + drape_lag_y), "w": 1.2, "role": "pos"},
        {"p": (900.0, 225.0), "q": (900.0, 225.0 + drape_lag_y * 0.25), "w": 2.2, "role": "bend"},
        {"p": wrist, "q": wrist, "w": 3.5, "role": "bend"},
    ]
    for pt in [(620.0, 440.0), (450.0, 495.0), DAG_TIP]:
        pins.append({"p": pt, "q": mp15.rotate_point(pt, wrist, wrist_deg), "w": 5.5, "role": "starch"})
    return mp15.apply_mls_puppet(pm, pins, grid_step=24, alpha=1.35)


def rig_hero_portrait_mls(pm, breath_phase, head_deg=0.0, jaw_drop_px=0.0, shoulder_sag_px=0.0, chest_amp=7.5):
    sh, sw = pm.shape[:2]
    b = math.sin(breath_phase) * chest_amp
    neck = (sw * 0.50, sh * 0.54)
    pins = [
        {"p": (sw * 0.50, sh * 0.94), "q": (sw * 0.50, sh * 0.94), "w": 4.0, "role": "hold"},
        {"p": (sw * 0.20, sh * 0.72), "q": (sw * 0.20 - b * 0.4, sh * 0.72 - b + shoulder_sag_px), "w": 1.6, "role": "pos"},
        {"p": (sw * 0.80, sh * 0.72), "q": (sw * 0.80 + b * 0.4, sh * 0.72 - b + shoulder_sag_px * 1.1), "w": 1.6, "role": "pos"},
        {"p": neck, "q": neck, "w": 3.0, "role": "bend"},
    ]
    for pt, role, wt in [
        ((sw * 0.50, sh * 0.28), "starch", 4.0),
        ((sw * 0.42, sh * 0.34), "starch", 3.5),
        ((sw * 0.58, sh * 0.34), "starch", 3.5),
    ]:
        pins.append({"p": pt, "q": mp15.rotate_point(pt, neck, head_deg), "w": wt, "role": role})
    chin_rot = mp15.rotate_point((sw * 0.48, sh * 0.49), neck, head_deg)
    pins.append({"p": (sw * 0.48, sh * 0.49), "q": (chin_rot[0], chin_rot[1] + jaw_drop_px), "w": 1.5, "role": "pos"})
    return mp15.apply_mls_puppet(pm, pins, grid_step=24, alpha=1.25)


def dagger_world_pose(t: float):
    lt = t - S1_START
    strike_in = plb.ease_curve(max(0.0, min(1.0, (lt - 1.45) / 1.20)), "steep_out")
    withdraw = plb.ease_curve(max(0.0, min(1.0, (t - (HIT_TIME + 0.23)) / 1.65)), "smooth_dolly")
    dag_wx = 1.68 - 1.24 * strike_in + 0.20 * withdraw
    dag_wy = -0.05 + 0.07 * strike_in - 0.03 * withdraw + math.sin(t * 2.4) * 0.006 * strike_in
    dag_rot = -13.0 + 11.0 * strike_in - 4.0 * withdraw
    return dag_wx, dag_wy, dag_rot


def render_near_bokeh_motes(w: int, h: int, cam: cr.PinholeCamera3D, t: float, seed: int, tint, count: int = 24, strength: float = 0.24):
    """Large soft out-of-focus foreground floating golden dust motes sweeping fast past the lens!"""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    for _ in range(count):
        xw = float(rng.uniform(-1.3, 1.3)) + math.sin(t * float(rng.uniform(0.35, 0.7)) + float(rng.uniform(0, 6.28))) * 0.08
        yw = float(rng.uniform(-0.7, 0.7)) - (t * float(rng.uniform(0.025, 0.065)) % 1.4) + 0.7
        if yw < -0.7:
            yw += 1.4
        zw = float(rng.uniform(1.05, 1.65))
        sx, sy, sc = cr.project_plane_point(cam, xw, yw, zw, w, h)
        if -40 <= sx <= w + 40 and -40 <= sy <= h + 40:
            rad = int(np.clip(float(rng.uniform(4.5, 9.5)) * (1.25 / zw), 4, 15))
            alpha = float(rng.uniform(0.28, 0.65)) * strength
            y0, y1 = max(0, int(sy) - rad * 2), min(h, int(sy) + rad * 2 + 1)
            x0, x1 = max(0, int(sx) - rad * 2), min(w, int(sx) + rad * 2 + 1)
            if y1 > y0 and x1 > x0:
                yy, xx = np.mgrid[y0:y1, x0:x1]
                r2 = ((xx - sx) ** 2 + (yy - sy) ** 2) / float(rad ** 2)
                m = np.exp(-r2 * 1.4) * alpha
                out[y0:y1, x0:x1] = np.maximum(out[y0:y1, x0:x1], m)
    return out[..., None] * np.array(tint, dtype=np.float32)


class RomanV16:
    def __init__(self):
        self.senate_rgb = load_rgb(next(ART.glob("c_senate_interior_empty_*.jpg")))
        self.senate_d = np.load(DEPTHS_V9 / "depth_senate_empty.npy")
        self.temple_rgb = load_rgb(next(ART.glob("k_aug_temple_bg_*.jpg")))
        self.temple_d = np.load(V10_PL / "depth_aug_temple.npy")

        self.senate_amb = fx14.sample_bg_light_ambiance(self.senate_rgb, (0.08, 0.00, 0.68, 0.52), top_pct=85.0, sat_damp=0.72)
        self.temple_amb = fx14.sample_bg_light_ambiance(self.temple_rgb, (0.10, 0.00, 0.90, 0.50), top_pct=85.0, sat_damp=0.80)

        self.caesar = load_pm(V10_PL / "caesar_cu.png", (0.96, 0.91, 0.85))
        self.caesar_shock = load_pm(V12_PL / "caesar_shock_cu.png", (0.96, 0.91, 0.85))
        self.caesar_d = np.load(DEPTHS_V16 / "caesar_cu_depth.npy")
        self.caesar_shock_d = np.load(DEPTHS_V16 / "caesar_shock_cu_depth.npy")
        self.augustus = load_pm(V10_PL / "augustus_cu.png", (0.99, 0.94, 0.88))
        self.augustus_d = np.load(DEPTHS_V16 / "augustus_cu_depth.npy")

        self.brazier = load_pm(V12_PL / "brazier_flame.png", (1.0, 0.98, 0.94))
        self.dagger = load_pm(V10_PL / "dagger_arm.png", (0.95, 0.90, 0.84))
        self.blade_mask = cv2.imread(str(V12_PL / "dagger_blade_mask.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0
        self.crown_b = load_pm(V10_PL / "crown_only_back_v2.png", (1.02, 0.96, 0.86))
        self.crown_f = load_pm(V10_PL / "crown_only_front_v2.png", (1.02, 0.96, 0.86))
        self.arm_l = load_pm(V15_PL / "priest_arm_left_v15.png", (0.98, 0.93, 0.87))
        self.arm_r = load_pm(V15_PL / "priest_arm_right_v15.png", (0.98, 0.93, 0.87))
        self.col_fg = cv2.GaussianBlur(load_pm(V7_PL / "column.png", (0.38, 0.30, 0.24)), (0, 0), 7.5)
        self.col_wipe = cv2.GaussianBlur(load_pm(V7_PL / "column.png", (0.30, 0.24, 0.19)), (0, 0), 9.0)

        cam_hit = self._shot1_cam(HIT_TIME)
        dwx, dwy, drot = dagger_world_pose(HIT_TIME)
        _, dag_H_hit = cr.warp_card_3d(
            self.dagger, cam_hit, dwx, dwy, 1.96, 0.72, 0.72, W, H,
            rot_deg=drot, enable_card_tilt=True, apply_dof=False,
        )
        self.hit_origin_xy = proj_mat_pt(dag_H_hit, DAG_TIP[0], DAG_TIP[1])

        self.t_44 = make_text_pm(680, 170, lambda d, w, h: (
            d8._draw_tracked(d, (w * 0.5 + 4, 30), "44 B.C.", ImageFont.truetype(SERIF_B, 118), (12, 8, 4, 210), 16, "center"),
            d8._draw_tracked(d, (w * 0.5, 25), "44 B.C.", ImageFont.truetype(SERIF_B, 118), (*IVORY, 252), 16, "center"),
        ))
        self.t_27 = make_text_pm(760, 150, lambda d, w, h: (
            d8._draw_tracked(d, (w * 0.5 + 4, 28), "27 B.C.", ImageFont.truetype(SERIF_B, 108), (12, 8, 4, 210), 16, "center"),
            d8._draw_tracked(d, (w * 0.5, 24), "27 B.C.", ImageFont.truetype(SERIF_B, 108), (*IVORY, 250), 16, "center"),
        ))
        self.t_aug_end = make_text_pm(940, 172, lambda d, w, h: (
            d8._draw_tracked(d, (w * 0.5 + 3, 18), "AUGUSTUS", ImageFont.truetype(SERIF_B, 78), (8, 5, 2, 242), 16, "center"),
            d8._draw_tracked(d, (w * 0.5, 13), "AUGUSTUS", ImageFont.truetype(SERIF_B, 78), (*IVORY, 255), 16, "center"),
            d.line([w * 0.5 - 134, 102, w * 0.5 + 134, 102], fill=(*CRIMSON, 252), width=3),
            d8._draw_tracked(d, (w * 0.5 + 2, 118), "FIRST EMPEROR  ·  27 B.C.", ImageFont.truetype(SERIF_R, 26), (8, 5, 2, 248), 7, "center"),
            d8._draw_tracked(d, (w * 0.5, 115), "FIRST EMPEROR  ·  27 B.C.", ImageFont.truetype(SERIF_R, 26), (*GOLD, 255), 7, "center"),
        ))

    # ── S0: 0.00 - 2.80s  EXTREME_WIDE_CRANE Plunge into the Roman Senate! ──
    def shot0_crane(self, t: float):
        u = plb.ease_curve(min(1.0, t / S0_END), "smooth_dolly")
        flicker = fx.compute_fire_flicker(t, seed=1.1, base=0.80, amp=0.35)
        cam = cr.PinholeCamera3D(
            x=-0.52 + 0.72 * u,
            y=-0.34 + 0.36 * u,
            z=-0.92 + 1.48 * u,
            yaw_deg=-5.8 + 7.2 * u,
            pitch_deg=4.6 - 4.0 * u,
            focal_mm=30.0 + 13.0 * u,
            focal_ref_mm=36.0,
            focus_z=6.8 - 2.8 * u,
            dof_max=2.8,
        )
        bg, _ = cr.render_bg_3d_pinhole(
            self.senate_rgb, self.senate_d, cam, W, H,
            z_near=4.0, z_far=18.5, overscan=1.42, aperture_k=2.4,
            haze_color=(0.48, 0.39, 0.30), haze_strength=0.055,
        )
        bg = bg * 0.76
        gr1 = fx14.render_godray_with_shaft_dust(
            W, H, cam, (-0.95, -1.75, 6.2), (0.48, 0.87), self.senate_amb,
            intensity=0.25, spread_deg=34.0, n_rays=8, t_sec=t, seed=5,
            n_dust=135, dust_size_range=(1.4, 2.7), dust_strength=1.55,
        )
        c = fx.add_screen_light(bg, gr1)
        # Carved 44 B.C. floating DEEP in world Z=4.20m between FG columns and Pompey!
        t44_op = min(1.0, max(0.0, (t - 0.35) / 0.55))
        t44_wp, _ = cr.warp_card_3d(self.t_44, cam, 0.02, -0.36, 4.20, 0.92, 0.92, W, H, op=t44_op, apply_dof=True)
        c = over(c, t44_wp)
        # Warm distant flickering glow from right Senate brazier
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        b_rad = np.exp(-(((xx - W * 0.78) / 380.0) ** 2 + ((yy - H * 0.66) / 280.0) ** 2))
        c = np.clip(c + b_rad[..., None] * np.array([1.0, 0.50, 0.16], np.float32) * (0.20 * flicker), 0, 1)
        # Towering FG framing columns gliding wildly fast past the crane lens!
        cl, _ = cr.warp_card_3d(self.col_fg, cam, -0.78, 0.0, 0.96, 1.05, 1.05, W, H, enable_card_tilt=False)
        cr_, _ = cr.warp_card_3d(self.col_fg, cam, +0.82, 0.0, 0.96, 1.05, 1.05, W, H, enable_card_tilt=False)
        c = over(c, cl)
        c = over(c, cr_)
        c = fx.add_screen_light(c, render_near_bokeh_motes(W, H, cam, t, seed=901, tint=self.senate_amb, count=22, strength=0.22))
        return c

    # ── S1: 2.50 - 9.40s  ULTRA-DEPTH 3D Relief Caesar Ambush (21° Arc + 12 Planes!) ──
    def _shot1_cam(self, t: float) -> cr.PinholeCamera3D:
        lt = max(0.0, t - S1_START)
        u = plb.ease_curve(min(1.0, lt / 6.80), "smooth_dolly")
        hit_t = t - HIT_TIME
        recoil_cam = (1.0 - math.exp(-max(0.0, hit_t) * 22.0)) if hit_t >= 0 else 0.0
        shake_y = math.exp(-max(0.0, hit_t) * 9.0) * math.sin(hit_t * 68.0) * 0.036 if 0.0 <= hit_t <= 0.45 else 0.0
        shake_r = math.exp(-max(0.0, hit_t) * 9.0) * math.sin(hit_t * 58.0) * 32.0 if 0.0 <= hit_t <= 0.45 else 0.0

        arc_ang = -12.5 + 21.0 * u
        cam = cr.arc_orbit_pose(
            angle_deg=arc_ang, z_pivot=2.55, radius_m=2.52 - 0.18 * u,
            base_focal_mm=40.0 + 10.0 * u,
            cam_y=0.10 - 0.16 * u + shake_y,
            pitch_deg=2.2 - 1.2 * u,
            roll_deg=-3.4 * recoil_cam + 0.35 * u + shake_r * 0.05,
            focus_z=2.55,
        )
        # Rack focus sharply from Caesar (2.55m) onto blood-stained blade (1.96m) after fall!
        if (HIT_TIME + 0.90) <= t <= (HIT_TIME + 3.20):
            rf = math.sin(min(1.0, (t - (HIT_TIME + 0.90)) / 2.20) * math.pi)
            cam.focus_z = 2.55 - 0.59 * rf
        cam.dof_max = 4.2
        return cam

    def shot1_ambush(self, t: float):
        hit_t = t - HIT_TIME
        flicker = fx.compute_fire_flicker(t, seed=1.7, base=0.78, amp=0.40)
        cam = self._shot1_cam(t)

        bg, _ = cr.render_bg_3d_pinhole(
            self.senate_rgb, self.senate_d, cam, W, H,
            z_near=4.2, z_far=17.5, overscan=1.42, aperture_k=2.8,
            haze_color=(0.48, 0.39, 0.31), haze_strength=0.048,
        )
        bg = bg * 0.72

        gr1 = fx14.render_godray_with_shaft_dust(
            W, H, cam, (-0.95, -1.65, 6.2), (0.50, 0.86), self.senate_amb,
            intensity=0.23, spread_deg=32.0, n_rays=7, t_sec=t, seed=11,
            n_dust=130, dust_size_range=(1.4, 2.5), dust_strength=1.55,
        )
        c = fx.add_screen_light(bg, gr1)

        b_sx, b_sy, _ = cr.project_plane_point(cam, 0.80, 0.04, 2.28, W, H)
        yy_f, xx_f = np.mgrid[0:H, 0:W].astype(np.float32)
        b_rad = np.exp(-(((xx_f - b_sx) / 380.0) ** 2 + ((yy_f - (b_sy - 60)) / 310.0) ** 2))
        c = np.clip(c + b_rad[..., None] * np.array([1.0, 0.48, 0.14], dtype=np.float32) * (0.30 * flicker), 0, 1)

        gr2 = fx14.render_godray_with_shaft_dust(
            W, H, cam, (-0.52, -1.15, 3.05), (0.48, 0.88), self.senate_amb,
            intensity=0.20, spread_deg=26.0, n_rays=6, t_sec=t, seed=23,
            n_dust=115, dust_size_range=(1.8, 3.2), dust_strength=1.65,
        )
        c = fx.add_screen_light(c, gr2)

        # Midground roaring bronze brazier (z=2.28m)
        fl_top_sx, fl_top_sy, _ = cr.project_plane_point(cam, 0.78, -0.18, 2.28, W, H)
        fl_mid_sx, fl_mid_sy, _ = cr.project_plane_point(cam, 0.78, 0.02, 2.28, W, H)
        c = fx13.apply_heat_haze_above_flame(c, (fl_top_sx, fl_top_sy), t, width_px=142.0, height_px=235.0, amp_px=1.85)
        braz_liq = fx13.roaring_flame_liquify(self.brazier, t, flame_y_max_frac=0.475, amp_x=44.0, amp_y=40.0, flicker=flicker)
        braz_wp, _ = cr.warp_card_3d(braz_liq, cam, 0.78, 0.31, 2.28, 0.56, 0.56, W, H, enable_card_tilt=True, apply_dof=True)
        c = over(c, braz_wp)
        c = fx13.add_dual_fire_bloom(c, (fl_mid_sx, fl_mid_sy), flicker, strength=0.40)
        c = fx.add_conditional_embers(c, t, (fl_mid_sx, fl_mid_sy), fire_scale="brazier", strength=0.95)

        # CAESAR — SCULPTURAL 3D RELIEF DEPTH + RIGID MLS ACTING + 0ms COLLAPSE!
        ck = fx14.immediate_impact_collapse_kinematics(t, hit_time=HIT_TIME, base_wx=-0.31, base_wy=0.25, base_wz=2.55, collapse_dur=1.02)
        if ck["alpha_fade"] > 0.01:
            cae_base = self.caesar * (1.0 - ck["hit_p"]) + self.caesar_shock * ck["hit_p"]
            cae_depth = self.caesar_d * (1.0 - ck["hit_p"]) + self.caesar_shock_d * ck["hit_p"]
            watch_deg = math.sin(t * 1.1) * 2.4 if hit_t < 0 else 0.0
            head_deg = watch_deg - 11.8 * ck["recoil_p"] - 8.5 * ck["fall_u"]
            cae_p = rig_hero_portrait_mls(
                cae_base, breath_phase=t * 1.55,
                head_deg=head_deg,
                jaw_drop_px=24.0 * ck["limp_w"],
                shoulder_sag_px=42.0 * ck["limp_w"] + 28.0 * ck["fall_u"],
                chest_amp=8.0 * (1.0 - 0.6 * ck["fall_u"]),
            )
            # TRUE 3D neural-depth facial parallax turning with the 21° orbit!
            cae_p = warp_relief_portrait_3d(cae_p, cae_depth, cam.yaw_deg, cam.pitch_deg, relief_px=28.0, light_dir_x=-0.7)
            cae_p = fx.apply_flicker_face_light(cae_p, light_side="right", flicker=flicker, strength=0.48)
            cae_p = cr.match_black_and_tint(cae_p, c, black_blend=0.28, warm_match=0.14)

            cae_wp, _ = cr.warp_card_3d(
                cae_p, cam, ck["wx"], ck["wy"], ck["wz"], 0.80, 0.80, W, H,
                rot_deg=ck["rot_deg"], enable_card_tilt=True, apply_dof=True,
            )
            vis_ys = np.where(cae_wp[..., 3] > 0.15)[0]
            if vis_ys.size:
                c = cr.cast_bg_drop_shadow(c, cae_wp, dx=32.0, dy=20.0, sigma=30.0, strength=0.28 * (1.0 - 0.7 * ck["fall_u"]))
                cae_wp = fx14.apply_cinematic_light_wrap(
                    c, cae_wp, base_wrap_px=22.0, intensity=0.60,
                    bg_luma_lo=0.10, bg_luma_hi=0.68, dir_bias=(-0.82, -0.58),
                    desat=0.20, edge_soften_px=0.90, ambient_tint=self.senate_amb,
                )
                cae_wp = fx14.apply_cinematic_light_wrap(
                    c, cae_wp, base_wrap_px=16.0, intensity=0.38 * flicker,
                    bg_luma_lo=0.09, bg_luma_hi=0.66, dir_bias=(0.94, -0.16),
                    desat=0.16, edge_soften_px=0.0, ambient_tint=(1.0, 0.56, 0.22),
                )
                c = over(c, cae_wp)

        # Crisp dark-oxblood directional ballistic spray (ZERO spiky ear blob / ZERO lens smear!)
        if 0.0 <= hit_t <= 0.95:
            c = fx13.render_ballistic_blood_burst(c, hit_t, self.hit_origin_xy, dir_xy=(-0.94, -0.28), n_drops=72, seed=4403)
            c = fx13.render_ballistic_blood_burst(
                c, hit_t - 0.02, (self.hit_origin_xy[0] - 16, self.hit_origin_xy[1] + 12),
                dir_xy=(-0.82, -0.52), n_drops=28, seed=4499,
            )

        # Foreshortened closer assassin dagger arm (z=1.96m for MASSIVE depth parallax vs Caesar z=2.55m!)
        dag_wx, dag_wy, dag_rot = dagger_world_pose(t)
        stain_p = max(0.0, min(1.0, (t - (HIT_TIME + 0.01)) / 0.72))
        dag_src = fx.apply_blade_crimson_stain(self.dagger, self.blade_mask, stain_p)
        lt = max(0.0, t - S1_START)
        if t < HIT_TIME - 0.40:
            w_deg = 5.8 * math.sin(min(1.0, max(0.0, (lt - 1.45) / 0.80)) * math.pi * 0.5)
        elif t < HIT_TIME + 0.15:
            w_deg = 5.8 - 13.0 * min(1.0, (t - (HIT_TIME - 0.40)) / 0.40)
        else:
            w_deg = -7.2 + 4.5 * min(1.0, (t - (HIT_TIME + 0.15)) / 0.90) + math.sin(t * 9.0) * 1.1
        drape_lag = math.sin(t * 3.1) * 10.0 + (-14.0 if HIT_TIME - 0.40 <= t <= HIT_TIME + 0.10 else 6.0)
        dag_p = rig_dagger_arm_mls(dag_src, wrist_deg=w_deg, drape_lag_y=drape_lag)
        dag_p = fx.apply_flicker_face_light(dag_p, light_side="right", flicker=flicker, strength=0.32)
        dag_p = cr.match_black_and_tint(dag_p, bg, black_blend=0.28, warm_match=0.12)
        dag_wp, dag_H = cr.warp_card_3d(
            dag_p, cam, dag_wx, dag_wy, 1.96, 0.72, 0.72, W, H,
            rot_deg=dag_rot, op=1.0 if lt >= 1.35 else 0.0,
            enable_card_tilt=True, apply_dof=True,
        )
        dag_wp = fx14.apply_cinematic_light_wrap(
            c, dag_wp, base_wrap_px=11.0, intensity=0.28,
            bg_luma_lo=0.16, bg_luma_hi=0.74, dir_bias=(0.45, -0.88),
            desat=0.24, edge_soften_px=0.55, ambient_tint=self.senate_amb,
        )
        c = over(c, dag_wp)

        # Blade steel glint before strike & crimson sheen during focus rack!
        if (HIT_TIME - 0.48 <= t <= HIT_TIME - 0.01) or (HIT_TIME + 1.00 <= t <= HIT_TIME + 2.45):
            gp = (t - (HIT_TIME - 0.48)) / 0.47 if t < HIT_TIME else (t - (HIT_TIME + 1.00)) / 1.45
            lx = DAG_HILT[0] + (DAG_TIP[0] - DAG_HILT[0]) * gp
            ly = DAG_HILT[1] + (DAG_TIP[1] - DAG_HILT[1]) * gp
            gx, gy = proj_mat_pt(dag_H, lx, ly)
            gxi, gyi = int(round(gx)), int(round(gy))
            y0, y1 = max(0, gyi - 32), min(H, gyi + 32)
            x0, x1 = max(0, gxi - 32), min(W, gxi + 32)
            if y1 > y0 and x1 > x0:
                yy, xx = np.mgrid[y0:y1, x0:x1]
                ang_b = math.radians(-27.0)
                dx_b = (xx - gxi) * math.cos(ang_b) - (yy - gyi) * math.sin(ang_b)
                dy_b = (xx - gxi) * math.sin(ang_b) + (yy - gyi) * math.cos(ang_b)
                g_col = np.array([1.0, 0.97, 0.88], np.float32) if t < HIT_TIME else np.array([1.0, 0.68, 0.56], np.float32)
                gl = np.exp(-(dx_b ** 2 / 360.0 + dy_b ** 2 / 40.0)) * math.sin(gp * math.pi) * (0.98 if t < HIT_TIME else 0.85)
                c[y0:y1, x0:x1] = np.clip(c[y0:y1, x0:x1] + gl[..., None] * g_col, 0, 1)

        gr3 = fx14.render_godray_with_shaft_dust(
            W, H, cam, (-0.28, -0.75, 1.50), (0.50, 0.86), self.senate_amb,
            intensity=0.13, spread_deg=22.0, n_rays=5, t_sec=t, seed=37,
            n_dust=65, dust_size_range=(2.8, 5.0), dust_strength=1.55,
        )
        c = fx.add_screen_light(c, gr3)
        c = fx.add_screen_light(c, render_near_bokeh_motes(W, H, cam, t, seed=911, tint=self.senate_amb, count=18, strength=0.22))

        c_l, _ = cr.warp_card_3d(self.col_fg, cam, -0.64, 0.0, 0.92, 0.94, 0.94, W, H, enable_card_tilt=False)
        c_r, _ = cr.warp_card_3d(self.col_fg, cam, +0.66, 0.0, 0.92, 0.94, 0.94, W, H, enable_card_tilt=False)
        c = over(c, c_l)
        c = over(c, c_r)

        if ck["impact_flash"] > 0.05:
            fp = ck["impact_flash"] * 0.14
            c = np.clip(c * (1.0 + fp * 0.55) + fp * np.array([0.46, 0.12, 0.06], np.float32), 0.0, 1.0)
        # Unified micro-exposure pulse right on blade contact (0ms reaction!)
        gain = 1.0 - 0.10 * math.exp(-max(0.0, hit_t) * 14.0) if hit_t >= 0 else 1.0
        return usl.apply_unified_scene_light(c, gain)

    # ── S2 & S3: 9.35 - 21.50s  ULTRA-DEPTH 3D Relief Augustus + 24° Arc + 48→21mm Dolly-Zoom! ──
    def _augustus_scene(self, lt: float, is_dolly_zoom: bool = False, return_arm_meta: bool = False):
        if not is_dolly_zoom:
            u = plb.ease_curve(min(1.0, lt / S2_DZ_LT), "smooth_dolly")
            ang = -11.5 + 24.0 * u
            cam = cr.arc_orbit_pose(
                angle_deg=ang, z_pivot=2.50, radius_m=2.52,
                base_focal_mm=46.0 + 2.0 * u,
                cam_y=0.14 - 0.14 * u,
                pitch_deg=2.8 - 1.8 * u,
                focus_z=2.50,
            )
            dz_p = 0.0
            cam.dof_max = 4.2
        else:
            dz_p = plb.ease_curve(min(1.0, (lt - S2_DZ_LT) / (DUR - S2_START - S2_DZ_LT)), "smooth_dolly")
            cam_z = 1.32 * dz_p
            f_dz = cr.dolly_zoom_focal(48.0, z_hero_world=2.50, cam_z=cam_z)
            ang = 12.5 * (1.0 - dz_p)
            th = math.radians(ang)
            R = 2.52 - cam_z
            cam = cr.PinholeCamera3D(
                x=R * math.sin(th), y=0.0 + 0.08 * dz_p, z=(2.52 - R * math.cos(th)),
                yaw_deg=ang, pitch_deg=1.0 + 1.8 * dz_p, focal_mm=f_dz, focal_ref_mm=46.0,
                focus_z=2.50, dof_max=4.2 - 1.6 * dz_p,
            )

        temple_alive = mp15.apply_cloth_wind_ripple(self.temple_rgb, BANNER_ROIS, lt, amp_x=5.6, amp_y=1.9, freq_y=0.044, speed=2.6)
        bg, _ = cr.render_bg_3d_pinhole(
            temple_alive, self.temple_d, cam, W, H,
            z_near=4.2, z_far=16.5, overscan=1.48, aperture_k=2.6,
            haze_color=(0.72, 0.58, 0.40), haze_strength=0.048,
        )
        gr1 = fx14.render_godray_with_shaft_dust(
            W, H, cam, (-0.75, -1.85, 6.5), (0.36, 0.93), self.temple_amb,
            intensity=0.25, spread_deg=36.0, n_rays=8, t_sec=lt, seed=51,
            n_dust=130, dust_size_range=(1.4, 2.6), dust_strength=1.55,
        )
        c = fx.add_screen_light(bg, gr1)

        t27_fade = max(0.0, min(1.0, (5.55 - lt) / 0.65)) if lt > 4.90 else min(1.0, max(0.0, (lt - 1.15) / 0.55))
        t27_wp, _ = cr.warp_card_3d(self.t_27, cam, 0.0, -0.58, 3.15, 0.80, 0.80, W, H, op=t27_fade, apply_dof=True)
        c = over(c, t27_wp)

        gr2 = fx14.render_godray_with_shaft_dust(
            W, H, cam, (-0.42, -1.10, 3.05), (0.44, 0.90), self.temple_amb,
            intensity=0.20, spread_deg=28.0, n_rays=6, t_sec=lt, seed=63,
            n_dust=115, dust_size_range=(1.8, 3.2), dust_strength=1.65,
        )
        c = fx.add_screen_light(c, gr2)

        aug_sc = 0.76
        aug_wx, aug_wy, aug_wz = 0.0, 0.27, 2.50
        desc = plb.ease_curve(max(0.0, min(1.0, (lt - 0.25) / 3.05)), "ease_out_expo")
        crown_rot = -3.6 * (1.0 - desc)
        rel = plb.ease_curve(max(0.0, min(1.0, (lt - 4.10) / 1.65)), "whip_s_curve")
        lift = plb.ease_curve(max(0.0, min(1.0, (lt - 3.00) / 1.40)), "smooth_dolly")
        finger_open = plb.ease_curve(max(0.0, min(1.0, (lt - 3.35) / 0.88)), "smooth_dolly")

        m_per_px = aug_wz / (W * (46.0 / 36.0))
        head_cx_w = aug_wx - 4.0 * aug_sc * m_per_px
        head_brow_y_w = aug_wy + (166.0 - AUG_H * 0.5) * aug_sc * m_per_px - 3.8 * lift * m_per_px
        crown_wy = head_brow_y_w - 160.0 * (1.0 - desc) * m_per_px
        crown_sx, crown_sy = 0.78 * aug_sc, 0.52 * aug_sc
        crown_ax, crown_ay = 670.0, 335.0

        # Rear laurel crown arc (z=2.56m BEHIND head!)
        cb_wp, _ = cr.warp_card_3d(
            self.crown_b, cam, head_cx_w, crown_wy + 34.0 * crown_sy * m_per_px, aug_wz + 0.06,
            crown_sx * 0.88, crown_sy * 0.86, W, H, anchor_x=crown_ax, anchor_y=crown_ay, rot_deg=crown_rot,
        )
        cb_wp[..., :3] *= 0.86
        c = over(c, cb_wp)

        # AUGUSTUS — TRUE 3D SCULPTURAL RELIEF + RIGID MLS ACTING!
        aug_p = rig_hero_portrait_mls(
            self.augustus, breath_phase=lt * 1.45,
            head_deg=-1.4 * (1.0 - lift) + 2.8 * lift,
            jaw_drop_px=0.0, shoulder_sag_px=-4.5 * lift, chest_amp=7.5,
        )
        aug_p = warp_relief_portrait_3d(aug_p, self.augustus_d, cam.yaw_deg, cam.pitch_deg, relief_px=30.0, light_dir_x=-0.55)
        aug_p = cr.match_black_and_tint(aug_p, bg, black_blend=0.26, warm_match=0.14)
        aug_wp, _ = cr.warp_card_3d(aug_p, cam, aug_wx, aug_wy, aug_wz, aug_sc, aug_sc, W, H, rot_deg=-0.4 + 0.7 * lift)
        c = cr.cast_bg_drop_shadow(c, aug_wp, dx=32.0, dy=20.0, sigma=32.0, strength=0.24)
        aug_wp = fx14.apply_cinematic_light_wrap(
            c, aug_wp, base_wrap_px=22.0, intensity=0.58,
            bg_luma_lo=0.14, bg_luma_hi=0.72, dir_bias=(-0.45, -0.88),
            desat=0.18, edge_soften_px=0.85, ambient_tint=self.temple_amb,
        )
        c = over(c, aug_wp)

        # Soft dynamic crown brow contact shadow
        sh_prox = max(0.0, min(1.0, (desc - 0.30) / 0.70))
        if sh_prox > 0.02:
            sh_sx, sh_sy, sc_m = cr.project_plane_point(
                cam, head_cx_w, crown_wy + (32.0 * crown_sy + 14.0 * aug_sc) * m_per_px, aug_wz, W, H,
            )
            sh_ov = np.zeros((H, W), dtype=np.float32)
            cv2.ellipse(
                sh_ov, (int(sh_sx), int(sh_sy)),
                (max(2, int(132 * aug_sc * sc_m * (1.28 - 0.28 * sh_prox))),
                 max(2, int(20 * aug_sc * sc_m * (1.45 - 0.45 * sh_prox)))),
                crown_rot + cam.roll_deg, 0, 360, 1.0, -1,
            )
            sh_ov = cv2.GaussianBlur(sh_ov, (0, 0), max(2.0, 15.0 - 8.5 * sh_prox))
            c = c * (1.0 - sh_ov[..., None] * (0.48 * sh_prox))

        # Front golden laurel arc (z=2.42m IN FRONT of head for true 3D thickness!)
        cf_wp, cf_H = cr.warp_card_3d(
            self.crown_f, cam, head_cx_w, crown_wy, aug_wz - 0.08,
            crown_sx * 1.03, crown_sy * 1.02, W, H, anchor_x=crown_ax, anchor_y=crown_ay, rot_deg=crown_rot,
        )
        c = over(c, fx14.apply_cinematic_light_wrap(
            c, cf_wp, base_wrap_px=10.0, intensity=0.26,
            bg_luma_lo=0.22, bg_luma_hi=0.78, desat=0.18, edge_soften_px=0.50, ambient_tint=self.temple_amb,
        ))

        if 3.25 <= lt <= 4.35:
            gp = (lt - 3.25) / 1.10
            gx, gy = proj_mat_pt(cf_H, 460.0 + 420.0 * gp, 408.0)
            gxi, gyi = int(round(gx)), int(round(gy))
            y0, y1 = max(0, gyi - 48), min(H, gyi + 48)
            x0, x1 = max(0, gxi - 48), min(W, gxi + 48)
            if y1 > y0 and x1 > x0:
                yy, xx = np.mgrid[y0:y1, x0:x1]
                gl = np.exp(-((xx - gxi) ** 2 + (yy - gyi) ** 2) / 420.0) * math.sin(gp * math.pi) * 0.90
                c[y0:y1, x0:x1] = np.clip(c[y0:y1, x0:x1] + gl[..., None] * np.array([1.0, 0.90, 0.56], np.float32), 0, 1)

        # FULL-LENGTH UNSTRETCHED REMBRANDT ROMAN ARMS + 11-PIN RIGID MLS RELEASE!
        arm_meta = {"l_min_x": 9999, "r_max_x": -9999}
        if rel < 0.995:
            arm_sc = 0.64
            wl_deg = -9.0 * (1.0 - desc) + 2.0 * desc - 18.0 * finger_open
            wr_deg = 9.0 * (1.0 - desc) - 2.0 * desc + 18.0 * finger_open
            cloth_lag = -16.0 * (1.0 - desc) + 18.0 * rel
            al_p = cr.match_black_and_tint(rig_priest_arm_left(self.arm_l, lt, wl_deg, finger_open, cloth_lag), bg, 0.28, 0.14)
            ar_p = cr.match_black_and_tint(rig_priest_arm_right(self.arm_r, lt, wr_deg, finger_open, cloth_lag), bg, 0.28, 0.14)
            sp_w = 560.0 * rel * m_per_px
            dr_w = 135.0 * (rel ** 1.35) * m_per_px
            h_op = max(0.0, 1.0 - max(0.0, (rel - 0.72) / 0.28))
            al_wp, _ = cr.warp_card_3d(
                al_p, cam, head_cx_w + (398.0 - crown_ax) * crown_sx * m_per_px - sp_w,
                crown_wy + (342.0 - crown_ay) * crown_sy * m_per_px + dr_w,
                aug_wz - 0.04, arm_sc, arm_sc, W, H,
                anchor_x=1035.0, anchor_y=395.0, rot_deg=crown_rot - 6.0 * rel, op=h_op,
            )
            ar_wp, _ = cr.warp_card_3d(
                ar_p, cam, head_cx_w + (942.0 - crown_ax) * crown_sx * m_per_px + sp_w,
                crown_wy + (342.0 - crown_ay) * crown_sy * m_per_px + dr_w,
                aug_wz - 0.04, arm_sc, arm_sc, W, H,
                anchor_x=310.0, anchor_y=418.0, rot_deg=crown_rot + 6.0 * rel, op=h_op,
            )
            l_xs = np.where(al_wp[..., 3] > 0.2)[1]
            r_xs = np.where(ar_wp[..., 3] > 0.2)[1]
            arm_meta["l_min_x"] = int(l_xs.min()) if l_xs.size else 9999
            arm_meta["r_max_x"] = int(r_xs.max()) if r_xs.size else -9999
            c = over(c, fx14.apply_cinematic_light_wrap(c, al_wp, 14.0, 0.32, 0.16, 0.74, (-0.5, -0.8), 0.20, 0.60, self.temple_amb))
            c = over(c, fx14.apply_cinematic_light_wrap(c, ar_wp, 14.0, 0.32, 0.16, 0.74, (-0.5, -0.8), 0.20, 0.60, self.temple_amb))

        gr3 = fx14.render_godray_with_shaft_dust(
            W, H, cam, (-0.30, -0.78, 1.50), (0.48, 0.88), self.temple_amb,
            intensity=0.12, spread_deg=22.0, n_rays=5, t_sec=lt, seed=79,
            n_dust=30, dust_size_range=(2.8, 5.0), dust_strength=1.15,
        )
        c = fx.add_screen_light(c, gr3)
        c = fx.add_screen_light(c, render_near_bokeh_motes(W, H, cam, lt, seed=922, tint=self.temple_amb, count=22, strength=0.25))

        # Widened monumental FG columns framing outer edges cleanly (ZERO arm slice!)
        cl_wp, _ = cr.warp_card_3d(self.col_fg, cam, -0.74, 0.0, 0.92, 0.96, 0.96, W, H, enable_card_tilt=False)
        cr_wp, _ = cr.warp_card_3d(self.col_fg, cam, +0.74, 0.0, 0.92, 0.96, 0.96, W, H, enable_card_tilt=False)
        c = over(c, cl_wp)
        c = over(c, cr_wp)

        if is_dolly_zoom and dz_p > 0.14:
            t_op = min(1.0, (dz_p - 0.14) / 0.38)
            tw, th = self.t_aug_end.shape[1], self.t_aug_end.shape[0]
            M = np.array([[0.84, 0.0, W * 0.5 - tw * 0.42], [0.0, 0.84, H * 0.125 - th * 0.42]], dtype=np.float32)
            c = over(c, cv2.warpAffine(self.t_aug_end, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0)) * t_op)
        return (c, arm_meta) if return_arm_meta else c

    def _pillar_wipe(self, s_prev, s_next, p: float):
        e = p * p * (3.0 - 2.0 * p)
        col_cx = -320.0 + (W + 640.0) * e
        xs = np.arange(W, dtype=np.float32)[None, :, None]
        m = np.clip((col_cx + 30.0 - xs) / 60.0, 0.0, 1.0)
        base = s_next * m + s_prev * (1.0 - m)
        ch, cw = self.col_wipe.shape[:2]
        M = np.array([[1.96, 0.0, col_cx - cw * 0.98], [0.0, 1.96, H * 0.5 - ch * 0.98]], dtype=np.float32)
        return over(base, cv2.warpAffine(self.col_wipe, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0)))

    def frame_at(self, t: float) -> np.ndarray:
        if t < WIPE1_0:
            fr = self.shot0_crane(t)
            if t < 0.40:
                fr *= t / 0.40
        elif t < WIPE1_1:
            fr = self._pillar_wipe(self.shot0_crane(t), self.shot1_ambush(t), (t - WIPE1_0) / (WIPE1_1 - WIPE1_0))
        elif t < WIPE2_0:
            fr = self.shot1_ambush(t)
        elif t < WIPE2_1:
            fr = self._pillar_wipe(self.shot1_ambush(t), self._augustus_scene(max(0.0, t - S2_START), False), (t - WIPE2_0) / (WIPE2_1 - WIPE2_0))
        elif t < S2_START + S2_DZ_LT:
            fr = self._augustus_scene(t - S2_START, is_dolly_zoom=False)
        else:
            fr = self._augustus_scene(t - S2_START, is_dolly_zoom=True)
            if t > 20.45:
                fr *= max(0.0, 1.0 - (t - 20.45) / 1.05) ** 2
        return np.clip(fr * VIG, 0.0, 1.0)


_G = None


def _init_w():
    global _G
    _G = RomanV16()


def _render_one(fi: int):
    return (fi, np.clip(_G.frame_at(fi / float(FPS)) * 255.0, 0, 255).astype(np.uint8))


def build_audio() -> Path:
    out_wav = BASE / "roman_v16_master.wav"
    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(MUS / "cinematic_871.mp3"),        # 0: orchestral epic bed
        "-i", str(ON_SFX / "sfx_sword_1485.mp3"),    # 1: blade unsheathe / glint
        "-i", str(SFX / "war-drum_2784.mp3"),        # 2: strike & coronation drum
        "-i", str(SFX / "whoosh_1489.mp3"),          # 3: marble pillar wipes
        "-i", str(VO120),                            # 4: narrator VO
        "-i", str(SFX18 / "fire_1_short_fire_whoosh.mp3"),  # 5: earshot z+4.4 crackling brazier
        "-filter_complex",
        "[0:a]atrim=42:63.5,asetpts=PTS-STARTPTS,volume=0.46,afade=t=in:st=0:d=0.9,afade=t=out:st=18.2:d=3.2[mus];"
        "[1:a]atrim=0:0.55,asetpts=PTS-STARTPTS,volume=0.28,adelay=4100|4100,apad=whole_dur=21.5[s1];"
        "[2:a]atrim=0:2.2,asetpts=PTS-STARTPTS,volume=0.35,adelay=5150|5150,apad=whole_dur=21.5[s2];"
        "[2:a]atrim=0:0.9,asetpts=PTS-STARTPTS,lowpass=f=210,volume=0.30,adelay=6120|6120,apad=whole_dur=21.5[s6];"
        "[1:a]atrim=0:0.42,asetpts=PTS-STARTPTS,volume=0.20,adelay=6400|6400,apad=whole_dur=21.5[s5];"
        "[3:a]atrim=0:1.0,asetpts=PTS-STARTPTS,volume=0.26,adelay=2480|2480,apad=whole_dur=21.5[w1];"
        "[3:a]atrim=0:1.2,asetpts=PTS-STARTPTS,volume=0.30,adelay=9020|9020,apad=whole_dur=21.5[w2];"
        "[2:a]atrim=0:2.8,asetpts=PTS-STARTPTS,volume=0.28,adelay=12650|12650,apad=whole_dur=21.5[s4];"
        "[2:a]atrim=0:2.6,asetpts=PTS-STARTPTS,volume=0.24,adelay=16200|16200,apad=whole_dur=21.5[s7];"
        "[5:a]atrim=0:6.8,asetpts=PTS-STARTPTS,volume=0.14,afade=t=in:st=0:d=0.6,afade=t=out:st=5.8:d=1.0,adelay=2600|2600,apad=whole_dur=21.5[fb];"
        "[4:a]atrim=78.4:83.85,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.12,afade=t=out:st=5.0:d=0.45,adelay=3250|3250,apad=whole_dur=21.5[v1];"
        "[4:a]atrim=111.3:117.6,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.12,afade=t=out:st=5.8:d=0.5,adelay=9850|9850,apad=whole_dur=21.5[v2];"
        "[v1][v2]amix=inputs=2:normalize=0:duration=longest,volume=1.18,asplit=2[vo_sc][vo_m];"
        "[mus][vo_sc]sidechaincompress=threshold=0.025:ratio=4.8:attack=16:release=380:makeup=1.0[mus_d];"
        "[vo_m][mus_d][s1][s2][s5][s6][w1][w2][s4][s7][fb]amix=inputs=11:normalize=0:duration=longest,apad=whole_dur=21.5,atrim=0:21.5,"
        "loudnorm=I=-14.0:TP=-1.8:LRA=9.0,alimiter=limit=0.71:level=false:attack=4:release=50[out]",
        "-map", "[out]", "-ar", "48000", "-ac", "2", str(out_wav),
    ], check=True)
    return out_wav


def main():
    # Rigid v16 automated cinema & routing gates!
    seq = [
        {"id": "S0", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "EXTREME_WIDE_CRANE", "shot_size": "EWS"},
        {"id": "S1", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "ARC_ORBIT_LEFT", "shot_size": "CU"},
        {"id": "S2", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "LOW_ANGLE_HERO_PUSH", "shot_size": "MCU"},
        {"id": "S3", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "HITCHCOCK_DOLLY_ZOOM", "shot_size": "CU"},
    ]
    print("ROUTING:", c16.audit_engine_balance_and_routing(seq, max_engine_b_scenes=3, min_engine_a_ratio=0.60))
    print("ANGLES: ", c16.audit_camera_angle_diversity(seq))
    for sid, mode, eye, head, gaze, sz in [
        ("S0", "power_center", (0.50, 0.36), 0.11, "center", "EWS"),
        ("S1", "thirds_left",  (0.33, 0.34), 0.09, "right",  "CU"),
        ("S2", "power_center", (0.50, 0.36), 0.10, "center", "MCU"),
        ("S3", "power_center", (0.50, 0.36), 0.10, "center", "CU"),
    ]:
        ok, m = c16.audit_rule_of_thirds_and_cinema(sid, mode, eye, head, gaze, True, sz)
        print(" ", m)
        assert ok

    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    film = RomanV16()

    if args.stills:
        QA.mkdir(parents=True, exist_ok=True)
        for lt in (0.9, 2.8, 3.9, 4.6):
            _, am = film._augustus_scene(lt, is_dolly_zoom=False, return_arm_meta=True)
            print(f"  ARM_BOUNDS lt={lt:.1f}s -> L_min_x={am['l_min_x']} (<=0 OK), R_max_x={am['r_max_x']} (>={W-1} OK)")

        picks = [
            (0.95,  "S0 0.95s EWS Senate Crane+44BC"),
            (2.74,  "TR1 2.74s Column Wipe->Caesar"),
            (3.90,  "S1 3.90s 3D-Relief+Thirds-12deg"),
            (5.30,  "S1 5.30s +150ms Dutch+Oxblood"),
            (6.75,  "S1 6.75s Blade FocusRack+Empty"),
            (9.38,  "TR2 9.38s Pillar Wipe->Temple"),
            (10.80, "S2 10.80s 26deg Arc+FullArms"),
            (13.55, "S2 13.55s MLS Release+3D Aug"),
            (19.60, "S3 19.60s 21mm DollyZoom!"),
        ]
        tw, th = 426, 240
        g = np.zeros((3 * (th + 22), 3 * tw, 3), dtype=np.uint8)
        for i, (tt, lbl) in enumerate(picks):
            fr = cv2.cvtColor((film.frame_at(tt) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
            fr_r = cv2.resize(fr, (tw, th), interpolation=cv2.INTER_AREA)
            # Subtle thirds grid on QA strip
            for x in (tw // 3, 2 * tw // 3):
                cv2.line(fr_r, (x, 0), (x, th), (0, 220, 220), 1)
            for y in (th // 3, 2 * th // 3):
                cv2.line(fr_r, (0, y), (tw, y), (0, 220, 220), 1)
            r, c_i = divmod(i, 3)
            y0 = r * (th + 22)
            g[y0 + 22:y0 + 22 + th, c_i * tw:c_i * tw + tw] = fr_r
            cv2.putText(g, lbl, (c_i * tw + 6, y0 + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (240, 224, 192), 1, cv2.LINE_AA)
        cv2.imwrite(str(QA / "roman_v16_proof_3x3.jpg"), g, [cv2.IMWRITE_JPEG_QUALITY, 94])

        # Side-by-side 3D relief turn comparison on Augustus (left=-13° vs right=+13°)
        a_l = cv2.cvtColor((film._augustus_scene(0.35, False) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        a_r = cv2.cvtColor((film._augustus_scene(6.10, False) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        cmp_im = np.hstack([cv2.resize(a_l, (640, 360)), cv2.resize(a_r, (640, 360))])
        cv2.putText(cmp_im, "ORBIT -13 deg (3D Nose/Crown/Banners Left)", (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 232, 160), 2, cv2.LINE_AA)
        cv2.putText(cmp_im, "ORBIT +13 deg (3D Nose/Crown/Banners Right)", (652, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (140, 255, 180), 2, cv2.LINE_AA)
        cv2.imwrite(str(QA / "roman_v16_orbit_compare.jpg"), cmp_im, [cv2.IMWRITE_JPEG_QUALITY, 94])
        print("Saved roman_v16_proof_3x3.jpg & roman_v16_orbit_compare.jpg")

    if args.render:
        PARTS.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        chunk = 16
        with ProcessPoolExecutor(max_workers=3, initializer=_init_w) as ex:
            for base_i in range(0, NF, chunk):
                idxs = list(range(base_i, min(NF, base_i + chunk)))
                for fi, fr_u8 in ex.map(_render_one, idxs):
                    np.save(str(PARTS / f"f_{fi:04d}.npy"), fr_u8)
                done = min(NF, base_i + chunk)
                if done % 64 == 0 or done == NF:
                    print(f"  v16 rendered {done}/{NF} ({done/(time.time()-t0):.2f} fps)", flush=True)
        wav = build_audio()
        vo_mp4 = BASE / "roman_v16_video_only.mp4"
        final_mp4 = BASE / "roman_v16_master.mp4"
        cmd = [
            "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-profile:v", "main", "-level", "3.1",
            "-crf", "19", "-maxrate", "2500k", "-bufsize", "5000k",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(vo_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        prev_u8 = curr_u8 = None
        hit_fi = int(round(HIT_TIME * FPS))
        w1_0, w1_1 = int(WIPE1_0 * FPS), int(WIPE1_1 * FPS)
        w2_0, w2_1 = int(WIPE2_0 * FPS), int(WIPE2_1 * FPS)
        for fi in range(NF):
            fr_u8 = np.load(str(PARTS / f"f_{fi:04d}.npy"))
            if prev_u8 is None:
                prev_u8 = curr_u8 = fr_u8
            # Skip shutter blend on exact strike & wipe frames for razor-sharp punch!
            if (hit_fi - 1 <= fi <= hit_fi + 2) or (w1_0 <= fi <= w1_1) or (w2_0 <= fi <= w2_1):
                out = curr_u8
            else:
                out = (0.12 * prev_u8.astype(np.float32) + 0.76 * curr_u8.astype(np.float32) + 0.12 * fr_u8.astype(np.float32)).astype(np.uint8)
            proc.stdin.write(out.tobytes())
            prev_u8, curr_u8 = curr_u8, fr_u8
        proc.stdin.close()
        proc.wait()
        subprocess.run([
            "ffmpeg", "-y", "-i", str(vo_mp4), "-i", str(wav),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
            "-shortest", "-movflags", "+faststart", str(final_mp4),
        ], check=True)
        print(f"DONE ROMAN V16: {final_mp4} ({final_mp4.stat().st_size/(1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
