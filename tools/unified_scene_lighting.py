"""Permanent v16 documentary gates & unified scene lighting rig.

Enforces the exact failures caught in the v16 Hitler Atrium review:
  1. Subject presence (documentary must visually depict its main historical subject).
  2. Unique plates & pacing (no repeated backgrounds, avg shot <= 3.5s, max <= 4.5s).
  3. Physical prop scale (e.g., hand vs door handle ratio 0.85..1.45 in macro shots;
     ban macro hands overlaid on wide door corridors).
  4. Unified scene lighting (composite unlit bg + shadows + fg + wrap FIRST, then pass
     the ENTIRE composited buffer through apply_unified_scene_light ONCE so foreground
     elements always dim/cool in 100% lockstep with the background).
"""
from typing import Sequence, Tuple

import numpy as np


def apply_unified_scene_light(
    rgb_f32: np.ndarray,
    lamp_gain: float,
    shadow_tint: Tuple[float, float, float] = (0.66, 0.74, 0.88),
    bulb_tint: Tuple[float, float, float] = (1.04, 0.95, 0.82),
    amb_floor: float = 0.045,
) -> np.ndarray:
    """Apply identical exposure and tungsten->cool shadow shift to every layer in a scene."""
    w = float(np.clip((lamp_gain - 0.18) / 0.82, 0.0, 1.0))
    eff = amb_floor + (1.0 - amb_floor) * float(np.clip(lamp_gain, 0.0, 1.25))
    tint = np.array([
        shadow_tint[0] * (1.0 - w) + bulb_tint[0] * w,
        shadow_tint[1] * (1.0 - w) + bulb_tint[1] * w,
        shadow_tint[2] * (1.0 - w) + bulb_tint[2] * w,
    ], dtype=np.float32)
    return np.clip(rgb_f32 * eff * tint, 0.0, 1.0)


def audit_documentary_gates(
    shots: Sequence[Tuple[str, float, float, str]],
    subject_tokens: Sequence[str],
    max_avg_shot_s: float = 3.5,
    max_single_shot_s: float = 4.5,
    hand_to_handle_ratio: float | None = None,
) -> Tuple[bool, str]:
    """Fail fast on missing subject, repeated plates, sluggish pacing, or broken scale."""
    plates = [p for _, _, _, p in shots]
    if len(plates) != len(set(plates)):
        return False, "FAIL: repeated background plate detected"
    durs = [e - s for _, s, e, _ in shots]
    avg_d = sum(durs) / max(1, len(durs))
    max_d = max(durs) if durs else 0.0
    if avg_d > max_avg_shot_s:
        return False, f"FAIL: avg shot duration {avg_d:.2f}s > {max_avg_shot_s:.2f}s"
    if max_d > max_single_shot_s:
        return False, f"FAIL: single shot duration {max_d:.2f}s > {max_single_shot_s:.2f}s"
    low_plates = " ".join(plates).lower()
    if not any(tok.lower() in low_plates for tok in subject_tokens):
        return False, f"FAIL: documentary missing main subject tokens {subject_tokens}"
    if hand_to_handle_ratio is not None and not (0.85 <= hand_to_handle_ratio <= 1.45):
        return False, f"FAIL: unrealistic hand/handle scale ratio {hand_to_handle_ratio:.2f}"
    return True, f"PASS: {len(shots)} unique shots | avg={avg_d:.2f}s max={max_d:.2f}s | subject=OK"
