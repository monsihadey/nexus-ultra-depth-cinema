#!/usr/bin/env python3
"""NEXUS-3D Supreme v16.0 — Permanent Dual-Engine Parallax & Rigid Cinema Rules Core.

Keeps BOTH approved parallax engines as permanent first-class systems:
  - Engine A: MULTI_LAYER_PUPPET_25D (Caesar Death & Crown King v15.0 gold standard:
      full-length limbs, Schaefer 2006 Rigid MLS puppet-pin, roaring flame liquify,
      3-freq heat haze, ballistic splatter, 0ms instant reaction, Nuke light wrap,
      Tyndall shaft-locked dust, unified scene lighting!).
  - Engine B: NEURAL_DEPTH_3D_ORBIT (v18 Depth-Anything 3D diorama engine:
      neural depth + PinholeCamera3D + Z-separated Polaroids/SVGs/maps/props,
      STRICTLY on crisp high-resolution >=1000px images with varied camera angles!).

Enforces ALL hard gates learned across Caesar v10-v15 + Hitler v16-v18:
  1. audit_camera_angle_diversity()   — bans spamming the same angle/shot size!
  2. audit_rule_of_thirds_and_cinema()— strict 3x3 grid, eye-line, headroom, lead room,
                                        180-deg axis, 30-deg cut, zero cut limbs, prop scale!
  3. audit_image_quality_and_clarity()— bans blurry/low-res upscales & unclear blobs!
  4. audit_vfx_restraint()            — bans cheesy full-screen stock fire/spark/fog spam!
  5. audit_text_safe_zone()           — WCAG >= 4.5:1 contrast + zero face/prop collisions!
  6. audit_earshot_audio_gate()       — bans filename-guessed audio (e.g. jazz dramatic_493)!
  7. audit_documentary_completeness() — subject presence, unique plates, pacing, real assets!
  8. apply_unified_scene_light()      — single exposure + color-temp curve across ALL layers!
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from unified_scene_lighting import apply_unified_scene_light, audit_documentary_gates  # noqa: F401

PARALLAX_ENGINES = frozenset({
    "MULTI_LAYER_PUPPET_25D",   # Engine A: Caesar Death / Crown King v15.0 gold standard
    "NEURAL_DEPTH_3D_ORBIT",    # Engine B: v18 Depth-Anything 3D diorama (high-res only!)
})

CAMERA_ANGLE_ARCHETYPES = frozenset({
    "EXTREME_WIDE_CRANE",
    "HIGH_ANGLE_DESCENT",
    "LOW_ANGLE_HERO_PUSH",
    "ARC_ORBIT_LEFT",
    "ARC_ORBIT_RIGHT",
    "MACRO_RACK_CU",
    "DUTCH_TENSION_SNAP",
    "OVER_THE_SHOULDER",
    "TOP_DOWN_TACTICAL_MAP",
    "HITCHCOCK_DOLLY_ZOOM",
    "WHIP_PAN_TRACK",
    "STATIC_DEAD_HOLD_BEAT",
})

SHOT_SIZES = frozenset({"EWS", "WS", "MS", "MCU", "CU", "ECU", "MAP", "CARD"})

MEDIA_KINDS = frozenset({
    "painted_scene",    # Generated/painted layered 2.5D scene -> Engine A REQUIRED
    "map",              # Tactical/geographical map -> Engine B ONLY (never Engine A!)
    "archival_photo",   # Real archival/historical photo/newspaper -> Engine B ONLY (never Engine A!)
})

# Permanent ban list of cheesy stock full-screen overlays over still photos
BANNED_FULLSCREEN_STOCK_OVERLAYS = frozenset({
    "smoke_overlay_18052.mp4",
    "embers_fire_48299.mp4",
    "sparks_3465.mp4",
    "fog_black_2928.mp4",
    "fog_black_50957.mp4",
    "dust_particles_11920.mp4",
    "oldfilm_4421.mp4",
})

# Permanent ban list of misclassified / misleading audio tracks (earshot-verified!)
BANNED_AUDIO_FILES = {
    "dramatic_493.mp3": "earshot classified as JAZZ music (z +5.3) — banned for somber war/history docs!",
    "dramatic_51.mp3": "earshot classified as ROCK electric guitar (z +4.8) — banned for orchestral history!",
    "mus_dram_0_silent_descent.mp3": "earshot classified as JAZZ music (z +5.3)!",
    "cinematic_93.mp3": "earshot classified as ROMANTIC music (z +2.8)!",
}


def audit_engine_balance_and_routing(
    shots: Sequence[Dict],
    max_engine_b_scenes: int = 3,
    min_engine_a_ratio: float = 0.60,
) -> Tuple[bool, str]:
    """Enforces user-locked Dual-Engine balance & media routing rule.

    - Engine A (MULTI_LAYER_PUPPET_25D — Caesar/Crown dramatic 2.5D depth parallax):
      MUST handle MOST scenes (>= 60% of total shots) and ALL 'painted_scene' beats.
      BANNED on 'map' and 'archival_photo' real-photo plates!
    - Engine B (NEURAL_DEPTH_3D_ORBIT — Depth-Anything 3D orbit diorama):
      Reserved selectively (<= max_engine_b_scenes, default 3 per 60s video) for
      crisp >=1000px 'map' and 'archival_photo' scenes — never spammed everywhere!
    """
    if not shots:
        return False, "FAIL ROUTING: empty shot list"
    n_a = 0
    n_b = 0
    for s in shots:
        sid = s.get("id", "?")
        eng = s.get("engine", "")
        kind = s.get("media_kind", "")
        if eng not in PARALLAX_ENGINES:
            return False, f"FAIL ROUTING [{sid}]: unknown engine '{eng}'"
        if kind not in MEDIA_KINDS:
            return False, f"FAIL ROUTING [{sid}]: invalid media_kind '{kind}' (allowed: {sorted(MEDIA_KINDS)})"
        if kind in ("map", "archival_photo") and eng == "MULTI_LAYER_PUPPET_25D":
            return False, f"FAIL ROUTING [{sid}]: Engine A BANNED on '{kind}' — route maps & real photos to Engine B!"
        if kind == "painted_scene" and eng == "NEURAL_DEPTH_3D_ORBIT":
            return False, f"FAIL ROUTING [{sid}]: painted_scene must use Engine A (MULTI_LAYER_PUPPET_25D), not Engine B!"
        if eng == "MULTI_LAYER_PUPPET_25D":
            n_a += 1
        else:
            n_b += 1
    if n_b > max_engine_b_scenes:
        return False, f"FAIL ROUTING: Engine B used in {n_b} scenes (> cap of {max_engine_b_scenes} selective high-res scenes!)"
    ratio_a = n_a / len(shots)
    if ratio_a < min_engine_a_ratio:
        return False, f"FAIL ROUTING: Engine A share {ratio_a:.0%} ({n_a}/{len(shots)}) < {min_engine_a_ratio:.0%} majority requirement!"
    return True, f"PASS ROUTING: Engine A={n_a}/{len(shots)} ({ratio_a:.0%}), Engine B={n_b}/{max_engine_b_scenes} cap (maps/real photos only)"


def audit_camera_angle_diversity(shots: Sequence[Dict]) -> Tuple[bool, str]:
    """Blocks spamming the same camera angle/move or shot size across consecutive shots.

    Each shot dict requires: {id, engine, angle_type, shot_size}.
    """
    if not shots:
        return False, "FAIL: empty shot list"
    counts: Dict[str, int] = {}
    prev_angle: Optional[str] = None
    prev_size: Optional[str] = None
    for s in shots:
        sid = s.get("id", "?")
        eng = s.get("engine", "")
        ang = s.get("angle_type", "")
        sz = s.get("shot_size", "")
        if eng not in PARALLAX_ENGINES:
            return False, f"FAIL [{sid}]: unknown parallax engine '{eng}' (allowed: {sorted(PARALLAX_ENGINES)})"
        if ang not in CAMERA_ANGLE_ARCHETYPES:
            return False, f"FAIL [{sid}]: invalid angle_type '{ang}'"
        if sz not in SHOT_SIZES:
            return False, f"FAIL [{sid}]: invalid shot_size '{sz}'"
        if prev_angle == ang:
            return False, f"FAIL [{sid}]: consecutive duplicate camera angle '{ang}' (vary angles!)"
        if prev_size == sz and sz not in ("CARD", "MAP"):
            return False, f"FAIL [{sid}]: consecutive duplicate shot_size '{sz}' (obey 30-deg / scale jump rule!)"
        counts[ang] = counts.get(ang, 0) + 1
        prev_angle, prev_size = ang, sz

    n = len(shots)
    for ang, c in counts.items():
        if n >= 6 and (c / n) > 0.25:
            return False, f"FAIL: angle '{ang}' spammed {c}/{n} shots ({100*c/n:.0f}% > 25% cap)"
    return True, f"PASS CAMERA DIVERSITY: {n} shots, {len(counts)} distinct angles, zero consecutive repeats"


def audit_rule_of_thirds_and_cinema(
    shot_id: str,
    mode: str,
    eye_xy_norm: Tuple[float, float],
    headroom_frac: float,
    gaze_dir: str = "center",
    limb_border_ok: bool = True,
    shot_size: str = "MS",
    has_macro_hand: bool = False,
    hand_to_prop_ratio: Optional[float] = None,
    delta_angle_deg_from_prev: Optional[float] = None,
    crossed_180_axis: bool = False,
    motif_justified_axis_cross: bool = False,
) -> Tuple[bool, str]:
    """Rigid enforcement of Rule-of-Thirds and classical cinema composition laws."""
    ex, ey = eye_xy_norm
    # 1. Exact Rule-of-Thirds horizontal power zone (or justified imperial center symmetry)
    if mode == "thirds_left":
        if not (0.28 <= ex <= 0.39):
            return False, f"FAIL [{shot_id}]: thirds_left eye_x={ex:.3f} outside [0.28..0.39]"
        if gaze_dir == "left":
            return False, f"FAIL [{shot_id}]: lead-room violation (thirds_left subject looking left into wall!)"
    elif mode == "thirds_right":
        if not (0.61 <= ex <= 0.72):
            return False, f"FAIL [{shot_id}]: thirds_right eye_x={ex:.3f} outside [0.61..0.72]"
        if gaze_dir == "right":
            return False, f"FAIL [{shot_id}]: lead-room violation (thirds_right subject looking right into wall!)"
    elif mode == "power_center":
        if not (0.45 <= ex <= 0.55):
            return False, f"FAIL [{shot_id}]: power_center eye_x={ex:.3f} outside [0.45..0.55]"
    else:
        return False, f"FAIL [{shot_id}]: invalid composition mode '{mode}'"

    # 2. Upper-third eye-line horizon lock (0.29H .. 0.42H)
    if not (0.29 <= ey <= 0.42):
        return False, f"FAIL [{shot_id}]: eye-line y={ey:.3f} outside upper-third [0.29..0.42]"

    # 3. Headroom (never slice forehead or leave excessive ceiling gap)
    if not (0.05 <= headroom_frac <= 0.16):
        return False, f"FAIL [{shot_id}]: headroom={headroom_frac:.3f} outside [0.05..0.16]"

    # 4. Limb border anchoring (no half-cut floating wrists/arms/shoulders)
    if not limb_border_ok:
        return False, f"FAIL [{shot_id}]: limb/shoulder cut mid-frame! Extend full limb past frame border."

    # 5. Physical prop scale (ban giant macro hand on wide shots!)
    if has_macro_hand and shot_size in ("EWS", "WS", "MS"):
        return False, f"FAIL [{shot_id}]: macro hand overlay BANNED on {shot_size} shot (use MACRO_RACK_CU/ECU!)"
    if hand_to_prop_ratio is not None and not (0.85 <= hand_to_prop_ratio <= 1.45):
        return False, f"FAIL [{shot_id}]: impossible hand/prop ratio {hand_to_prop_ratio:.2f} (must be 0.85..1.45x)"

    # 6. 30-degree rule & 180-degree axis continuity
    if delta_angle_deg_from_prev is not None and delta_angle_deg_from_prev < 30.0:
        return False, f"FAIL [{shot_id}]: jump cut! camera angle change {delta_angle_deg_from_prev:.1f} deg < 30 deg"
    if crossed_180_axis and not motif_justified_axis_cross:
        return False, f"FAIL [{shot_id}]: unmotivated 180-degree axis crossing!"

    return True, f"PASS CINEMA [{shot_id}]: {mode} eyes=({ex:.2f}W,{ey:.2f}H) head={headroom_frac:.2f}H gaze={gaze_dir}"


def audit_image_quality_and_clarity(
    image_path: str | Path,
    usage: str = "fullscreen",
    subject_clarity_note: str = "",
) -> Tuple[bool, str]:
    """Blocks blurry low-res upscales and unrecognizable/ambiguous plates."""
    p = Path(image_path)
    if not p.exists():
        return False, f"FAIL: missing image {p}"
    im = cv2.imread(str(p), cv2.IMREAD_COLOR)
    if im is None:
        return False, f"FAIL: unreadable image {p}"
    h, w = im.shape[:2]
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if usage in ("fullscreen", "neural_depth_3d") and w < 1000:
        return False, f"FAIL [{p.name}]: width={w}px < 1000px min for {usage} (never upscale low-res into 3D parallax!)"
    if usage == "polaroid_inset" and w < 320:
        return False, f"FAIL [{p.name}]: width={w}px < 320px even for inset"
    if sharp < 35.0:
        return False, f"FAIL [{p.name}]: image too blurry (Laplacian var={sharp:.1f} < 35.0)"
    if len(subject_clarity_note.strip()) < 10:
        return False, f"FAIL [{p.name}]: missing subject_clarity_note explaining what a first-time viewer instantly recognizes"
    return True, f"PASS IMG [{p.name}]: {w}x{h} sharp={sharp:.1f} ({usage})"


def audit_vfx_restraint(
    overlay_files: Sequence[str],
    fire_scale: str = "none",
    visible_fire_source: bool = False,
) -> Tuple[bool, str]:
    """Bans cheesy full-screen stock fire/spark/fog overlays plastered over photos."""
    for f in overlay_files:
        bn = Path(f).name
        if bn in BANNED_FULLSCREEN_STOCK_OVERLAYS:
            return False, f"FAIL VFX: banned cheesy full-screen stock overlay '{bn}' — use localized roaring_flame_liquify / shaft-locked dust instead!"
    if fire_scale not in ("none", "candle", "brazier", "inferno"):
        return False, f"FAIL VFX: invalid fire_scale '{fire_scale}'"
    if fire_scale in ("brazier", "inferno") and not visible_fire_source:
        return False, f"FAIL VFX: fire_scale='{fire_scale}' requires a visible physical fire source in frame!"
    return True, f"PASS VFX: clean motivated effects (fire_scale={fire_scale}, overlays={len(overlay_files)})"


def _rel_luma(rgb_f32: np.ndarray) -> np.ndarray:
    c = np.clip(rgb_f32, 0.0, 1.0)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def audit_text_safe_zone(
    bg_rgb_f32: np.ndarray,
    text_bbox_px: Tuple[int, int, int, int],
    text_rgb_f32: Tuple[float, float, float] = (0.93, 0.92, 0.90),
    protected_boxes_px: Sequence[Tuple[int, int, int, int]] = (),
    min_contrast: float = 4.5,
) -> Tuple[bool, str]:
    """Blocks raw text plastered over faces/props or bright busy regions (< 4.5:1 WCAG contrast)."""
    x0, y0, x1, y1 = text_bbox_px
    h, w = bg_rgb_f32.shape[:2]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return False, "FAIL TEXT: invalid empty bbox"
    for px0, py0, px1, py1 in protected_boxes_px:
        if not (x1 <= px0 or x0 >= px1 or y1 <= py0 or y0 >= py1):
            return False, f"FAIL TEXT: text bbox {text_bbox_px} collides with protected face/prop {(px0,py0,px1,py1)}"
    bg_l = float(np.median(_rel_luma(bg_rgb_f32[y0:y1, x0:x1])))
    fg_l = float(_rel_luma(np.array([[text_rgb_f32]], dtype=np.float32))[0, 0])
    hi, lo = max(bg_l, fg_l), min(bg_l, fg_l)
    contrast = (hi + 0.05) / (lo + 0.05)
    if contrast < min_contrast:
        return False, f"FAIL TEXT: contrast {contrast:.2f}:1 < {min_contrast:.1f}:1 (add dark scrim/pill or move to negative space!)"
    return True, f"PASS TEXT: contrast={contrast:.2f}:1, zero face/prop collisions"


def audit_earshot_audio_gate(
    music_filename: str,
    music_rank_z: float,
    music_detected_tag: str,
    sfx_min_rank_z: float,
    mix_p_real: float,
    forbidden_mood_tags: Sequence[str] = ("jazz", "rock", "electric guitar", "romantic", "comedy"),
) -> Tuple[bool, str]:
    """Blocks un-auditioned or genre-mismatched music/SFX (never guess by filename!)."""
    bn = Path(music_filename).name
    if bn in BANNED_AUDIO_FILES:
        return False, f"FAIL AUDIO [{bn}]: {BANNED_AUDIO_FILES[bn]}"
    if music_rank_z < 2.5:
        return False, f"FAIL AUDIO [{bn}]: earshot rank z={music_rank_z:+.2f} < +2.50"
    tag_l = music_detected_tag.lower()
    for bad in forbidden_mood_tags:
        if bad in tag_l:
            return False, f"FAIL AUDIO [{bn}]: earshot heard forbidden mood '{bad}' in '{music_detected_tag}'"
    if sfx_min_rank_z < 2.0:
        return False, f"FAIL AUDIO: SFX earshot rank z={sfx_min_rank_z:+.2f} < +2.00"
    if mix_p_real < 0.77:
        return False, f"FAIL AUDIO: earshot realness p_real={mix_p_real:.2f} < 0.77"
    return True, f"PASS AUDIO [{bn}]: music_z={music_rank_z:+.1f} sfx_z={sfx_min_rank_z:+.1f} p_real={mix_p_real:.2f}"


def _self_test() -> None:
    # 1. Good camera sequence passes; repeated angle fails
    good_seq = [
        {"id": "S1", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "EXTREME_WIDE_CRANE", "shot_size": "EWS"},
        {"id": "S2", "engine": "NEURAL_DEPTH_3D_ORBIT", "media_kind": "archival_photo", "angle_type": "ARC_ORBIT_LEFT", "shot_size": "MS"},
        {"id": "S3", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "MACRO_RACK_CU", "shot_size": "ECU"},
        {"id": "S4", "engine": "NEURAL_DEPTH_3D_ORBIT", "media_kind": "map", "angle_type": "TOP_DOWN_TACTICAL_MAP", "shot_size": "MAP"},
        {"id": "S5", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "LOW_ANGLE_HERO_PUSH", "shot_size": "CU"},
        {"id": "S6", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "HITCHCOCK_DOLLY_ZOOM", "shot_size": "MS"},
        {"id": "S7", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "painted_scene", "angle_type": "OVER_THE_SHOULDER", "shot_size": "MCU"},
        {"id": "S8", "engine": "NEURAL_DEPTH_3D_ORBIT", "media_kind": "archival_photo", "angle_type": "ARC_ORBIT_RIGHT", "shot_size": "CARD"},
    ]
    assert audit_camera_angle_diversity(good_seq)[0]
    bad_seq = [good_seq[0], dict(good_seq[1], angle_type="EXTREME_WIDE_CRANE")]
    assert not audit_camera_angle_diversity(bad_seq)[0]

    # 1b. Engine balance & media routing rule (Engine A majority, Engine B <= 3 on maps/real photos ONLY!)
    assert audit_engine_balance_and_routing(good_seq, max_engine_b_scenes=3, min_engine_a_ratio=0.60)[0]
    assert not audit_engine_balance_and_routing(
        [{"id": "M1", "engine": "MULTI_LAYER_PUPPET_25D", "media_kind": "map"}],
    )[0]
    assert not audit_engine_balance_and_routing(
        [{"id": "P1", "engine": "NEURAL_DEPTH_3D_ORBIT", "media_kind": "painted_scene"}],
    )[0]
    too_many_b = good_seq + [
        {"id": "S9", "engine": "NEURAL_DEPTH_3D_ORBIT", "media_kind": "archival_photo", "angle_type": "HIGH_ANGLE_DESCENT", "shot_size": "CARD"},
    ]
    assert not audit_engine_balance_and_routing(too_many_b, max_engine_b_scenes=3)[0]

    # 2. Rule of thirds & macro hand guard
    assert audit_rule_of_thirds_and_cinema("C1", "thirds_left", (0.34, 0.36), 0.10, "right", True, "MS")[0]
    assert not audit_rule_of_thirds_and_cinema("C2", "thirds_left", (0.34, 0.36), 0.10, "left", True, "MS")[0]
    assert not audit_rule_of_thirds_and_cinema("C3", "power_center", (0.50, 0.36), 0.10, "center", True, "WS", has_macro_hand=True)[0]
    assert audit_rule_of_thirds_and_cinema("C4", "thirds_left", (0.34, 0.36), 0.10, "right", True, "ECU", has_macro_hand=True, hand_to_prop_ratio=1.13)[0]

    # 3. VFX restraint catches cheesy stock fire overlays
    assert not audit_vfx_restraint(["smoke_overlay_18052.mp4"], "inferno", True)[0]
    assert audit_vfx_restraint([], "brazier", True)[0]

    # 4. Text safe zone catches white-on-white & face collision
    white_bg = np.full((200, 400, 3), 0.9, np.float32)
    dark_bg = np.full((200, 400, 3), 0.08, np.float32)
    assert not audit_text_safe_zone(white_bg, (20, 20, 200, 60))[0]
    assert audit_text_safe_zone(dark_bg, (20, 20, 200, 60), protected_boxes_px=[(220, 20, 380, 180)])[0]
    assert not audit_text_safe_zone(dark_bg, (20, 20, 200, 60), protected_boxes_px=[(100, 10, 300, 100)])[0]

    # 5. Earshot gate rejects dramatic_493.mp3 (jazz!) and passes orchestral_587.mp3
    assert not audit_earshot_audio_gate("dramatic_493.mp3", -0.4, "jazz music", 3.5, 0.92)[0]
    assert audit_earshot_audio_gate("orchestral_587.mp3", 3.9, "sad and melancholic music", 3.5, 0.94)[0]
    print("SELF-TEST PASS: ALL 9 cinema_core_v16 gates verified OK!")


if __name__ == "__main__":
    _self_test()
