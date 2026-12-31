#!/usr/bin/env python3
"""NEXUS Character Completeness & Zero-Half-Cut Gate (v16.3).

Dependencies: stdlib + numpy + opencv-python ONLY.

PERMANENT HARD RESTRICTION: Completely disallows placing ANY character, bust, statue,
or subject cutout that is cut in half, missing a shoulder, cropped flat along an internal
side/top/bottom straight line, or floating unanchored mid-frame!

Detects ALL 5 crop/half-body defects:
  1. Straight vertical LEFT side chop (e.g. sliced toga shoulder / arm) not exiting frame x<=0
  2. Straight vertical RIGHT side chop not exiting frame x>=W-1
  3. Straight horizontal TOP head / crown chop not exiting frame y<=0
  4. Hard horizontal BOTTOM waist / torso cut floating above y<H-1 with no occluder
  5. Asymmetric shoulder cutoff (one shoulder dramatically truncated vs the other side)
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

import cv2
import numpy as np


def _load_alpha(src: str | Path | np.ndarray) -> np.ndarray:
    if isinstance(src, np.ndarray):
        if src.ndim == 2:
            return np.clip(src.astype(np.float32) / (255.0 if src.dtype == np.uint8 else 1.0), 0.0, 1.0)
        if src.shape[2] == 4:
            return np.clip(src[..., 3].astype(np.float32) / (255.0 if src.dtype == np.uint8 else 1.0), 0.0, 1.0)
        raise ValueError("Expected 2D alpha mask or 4-channel RGBA array")
    im = cv2.imread(str(src), cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim != 3 or im.shape[2] != 4:
        raise ValueError(f"Expected readable RGBA image at {src}")
    return im[..., 3].astype(np.float32) / 255.0


def _longest_edge_run_frac(line_bool: np.ndarray) -> float:
    """Longest contiguous opaque straight-edge run fraction (distinguishes flat chops from curves!)."""
    if line_bool.size == 0:
        return 0.0
    best = 0
    cur = 0
    for v in line_bool:
        if v:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return float(best) / float(line_bool.size)


def detect_crop_defects(
    alpha: np.ndarray,
    placed_bbox_xyxy: Optional[Tuple[int, int, int, int]] = None,
    canvas_wh: Optional[Tuple[int, int]] = None,
    occluded_bottom: bool = False,
    allow_edge_entry: Optional[str] = None,  # "left" | "right" | None (for off-edge arms only!)
    side_run_thresh: float = 0.14,
    top_run_thresh: float = 0.14,
    bottom_run_thresh: float = 0.22,
    min_shoulder_sym_ratio: float = 0.52,
    check_shoulder_symmetry: bool = True,
) -> Dict:
    """Inspect cutout alpha silhouette & optional placement box for ANY half-cut defect."""
    h, w = alpha.shape[:2]
    fg = alpha > 0.5
    ys, xs = np.where(fg)
    if ys.size == 0:
        return {"ok": False, "defects": ["empty alpha mask"], "metrics": {}, "fg_bbox": (0, 0, 0, 0)}

    bx0, by0, bx1, by1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
    bh = max(1, by1 - by0 + 1)
    bw = max(1, bx1 - bx0 + 1)

    # Map source cutout borders into canvas coordinates if provided
    if placed_bbox_xyxy is not None and canvas_wh is not None:
        px0, py0, px1, py1 = placed_bbox_xyxy
        cw, ch = canvas_wh
        exits_left = px0 <= 2
        exits_right = px1 >= cw - 3
        exits_top = py0 <= 2
        exits_bottom = py1 >= ch - 3
    else:
        exits_left = False
        exits_right = False
        exits_top = False
        exits_bottom = False

    # Measure longest contiguous razor-straight opaque run along exact outermost 1px edge of cutout bbox
    left_strip = fg[by0:by1 + 1, bx0]
    right_strip = fg[by0:by1 + 1, bx1]
    top_strip = fg[by0, bx0:bx1 + 1]
    bot_strip = fg[by1, bx0:bx1 + 1]

    left_run = _longest_edge_run_frac(left_strip)
    right_run = _longest_edge_run_frac(right_strip)
    top_run = _longest_edge_run_frac(top_strip)
    bot_run = _longest_edge_run_frac(bot_strip)

    defects = []
    if left_run >= side_run_thresh and not exits_left and allow_edge_entry != "left":
        defects.append(
            f"LEFT_SHOULDER_OR_SIDE_CHOP (straight vertical cut={left_run*100:.1f}% of height at x={bx0}, "
            "NOT exiting left frame edge!)"
        )
    if right_run >= side_run_thresh and not exits_right and allow_edge_entry != "right":
        defects.append(
            f"RIGHT_SHOULDER_OR_SIDE_CHOP (straight vertical cut={right_run*100:.1f}% of height at x={bx1}, "
            "NOT exiting right frame edge!)"
        )
    if top_run >= top_run_thresh and not exits_top:
        defects.append(
            f"TOP_HEAD_OR_CROWN_CHOP (flat horizontal top cut={top_run*100:.1f}% of width at y={by0}!)"
        )
    if bot_run >= bottom_run_thresh and not exits_bottom and not occluded_bottom:
        defects.append(
            f"FLOATING_HALF_BODY_BOTTOM_CUT (flat horizontal cut={bot_run*100:.1f}% of width at y={by1} "
            "floating mid-frame with no desk/ledge occluder and not anchored at y>=H-1!)"
        )

    # Shoulder symmetry check (lower 72%..92% of bust/figure height vs upper-head center X)
    sym_ratio = 1.0
    if check_shoulder_symmetry and allow_edge_entry is None and bh >= 60:
        head_y0, head_y1 = by0 + int(bh * 0.14), by0 + int(bh * 0.42)
        h_xs = np.where(fg[head_y0:head_y1, :])[1]
        if h_xs.size > 0:
            head_cx = float(np.median(h_xs))
            sh_y0, sh_y1 = by0 + int(bh * 0.72), by0 + int(bh * 0.92)
            sh_band = fg[sh_y0:sh_y1, :]
            if sh_band.any():
                s_xs = np.where(sh_band)[1]
                lw = max(0.0, head_cx - float(s_xs.min()))
                rw = max(0.0, float(s_xs.max()) - head_cx)
                if max(lw, rw) > 10.0:
                    sym_ratio = min(lw, rw) / max(lw, rw)
                    if sym_ratio < min_shoulder_sym_ratio and (
                        (lw < rw and left_run >= 0.08 and not exits_left)
                        or (rw < lw and right_run >= 0.08 and not exits_right)
                    ):
                        side = "LEFT" if lw < rw else "RIGHT"
                        defects.append(
                            f"MISSING_{side}_SHOULDER_ASYMMETRY (ratio={sym_ratio:.2f} < {min_shoulder_sym_ratio:.2f})"
                        )

    return {
        "ok": len(defects) == 0,
        "defects": defects,
        "fg_bbox": (bx0, by0, bx1, by1),
        "metrics": {
            "left_run": round(left_run, 3),
            "right_run": round(right_run, 3),
            "top_run": round(top_run, 3),
            "bot_run": round(bot_run, 3),
            "shoulder_sym_ratio": round(sym_ratio, 3),
            "exits_left": exits_left,
            "exits_right": exits_right,
            "exits_top": exits_top,
            "exits_bottom": exits_bottom,
        },
    }


def audit_character_completeness(
    src: str | Path | np.ndarray,
    placed_bbox_xyxy: Optional[Tuple[int, int, int, int]] = None,
    canvas_wh: Optional[Tuple[int, int]] = None,
    occluded_bottom: bool = False,
    allow_edge_entry: Optional[str] = None,
    check_shoulder_symmetry: bool = True,
) -> Tuple[bool, str]:
    """High-level PASS/FAIL gate forbidding half-cut characters, missing shoulders & floating torsos."""
    name = Path(src).name if isinstance(src, (str, Path)) else "array_cutout"
    res = detect_crop_defects(
        _load_alpha(src),
        placed_bbox_xyxy=placed_bbox_xyxy,
        canvas_wh=canvas_wh,
        occluded_bottom=occluded_bottom,
        allow_edge_entry=allow_edge_entry,
        check_shoulder_symmetry=check_shoulder_symmetry,
    )
    if not res["ok"]:
        return False, (
            f"FAIL HALF-CUT [{name}]: " + " | ".join(res["defects"])
            + " -> FIX: regenerate uncropped full body / BOTH shoulders with 15% margin, "
              "OR anchor cut edge cleanly past frame border (x<=0 / x>=W-1 / y>=H-1), "
              "OR occlude lower torso behind a real desk/ledge/pillar!"
        )
    m = res["metrics"]
    return True, (
        f"PASS COMPLETE [{name}]: L={m['left_run']:.2f} R={m['right_run']:.2f} "
        f"T={m['top_run']:.2f} B={m['bot_run']:.2f} sym={m['shoulder_sym_ratio']:.2f}"
    )


def annotate_cutout_completeness(
    rgba_path: str | Path,
    out_jpg: str | Path,
    placed_bbox_xyxy: Optional[Tuple[int, int, int, int]] = None,
    canvas_wh: Optional[Tuple[int, int]] = None,
    allow_edge_entry: Optional[str] = None,
) -> Tuple[bool, Path]:
    """Draw red/green diagnostic overlay highlighting any flat chopped shoulder/head/torso edge."""
    im = cv2.imread(str(rgba_path), cv2.IMREAD_UNCHANGED)
    if im is None or im.shape[2] != 4:
        raise ValueError(f"Expected RGBA cutout at {rgba_path}")
    h, w = im.shape[:2]
    bgr = im[..., :3].astype(np.float32) / 255.0
    a = im[..., 3:4].astype(np.float32) / 255.0
    bg = np.full((h, w, 3), (30 / 255, 28 / 255, 26 / 255), np.float32)
    vis = np.clip((bgr * a + bg * (1.0 - a)) * 255.0, 0, 255).astype(np.uint8)
    res = detect_crop_defects(a[..., 0], placed_bbox_xyxy=placed_bbox_xyxy, canvas_wh=canvas_wh, allow_edge_entry=allow_edge_entry)
    bx0, by0, bx1, by1 = res["fg_bbox"]
    col = (0, 220, 90) if res["ok"] else (0, 0, 255)
    cv2.rectangle(vis, (bx0, by0), (bx1, by1), col, 4)
    # Highlight exact offending flat border segments in bright red!
    for d in res["defects"]:
        if d.startswith("LEFT_"):
            cv2.line(vis, (bx0 + 3, by0), (bx0 + 3, by1), (0, 0, 255), 10)
        elif d.startswith("RIGHT_"):
            cv2.line(vis, (bx1 - 3, by0), (bx1 - 3, by1), (0, 0, 255), 10)
        elif d.startswith("TOP_"):
            cv2.line(vis, (bx0, by0 + 3), (bx1, by0 + 3), (0, 0, 255), 10)
        elif d.startswith("FLOATING_"):
            cv2.line(vis, (bx0, by1 - 3), (bx1, by1 - 3), (0, 0, 255), 10)
    tw = 520
    th = max(240, int(round(h * tw / w)))
    out = cv2.resize(vis, (tw, th), interpolation=cv2.INTER_AREA)
    tag = "PASS: COMPLETE" if res["ok"] else "FAIL: HALF-CUT DETECTED"
    cv2.putText(out, tag, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(out, tag, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.72, col, 2, cv2.LINE_AA)
    out_p = Path(out_jpg)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_p), out, [cv2.IMWRITE_JPEG_QUALITY, 93])
    return res["ok"], out_p


def _self_test() -> None:
    # 1. Clean full figure (both shoulders intact, head clear, generous margins) -> PASS!
    clean = np.zeros((320, 260), np.float32)
    cv2.circle(clean, (130, 82), 38, 1.0, -1)               # head
    cv2.ellipse(clean, (130, 210), (76, 95), 0, 0, 360, 1.0, -1)  # full rounded both shoulders + torso!
    assert audit_character_completeness(clean)[0], "Clean full silhouette must pass!"

    # 2. Half-cut LEFT shoulder floating mid-frame -> FAIL!
    left_chop = clean.copy()
    left_chop[:, :105] = 0.0
    ok_lc, msg_lc = audit_character_completeness(left_chop)
    assert not ok_lc and "LEFT_SHOULDER_OR_SIDE_CHOP" in msg_lc, msg_lc

    # 3. Same left-cut arm intentionally anchored flush to x=0 frame border -> PASS!
    assert audit_character_completeness(
        left_chop, placed_bbox_xyxy=(0, 20, 220, 319), canvas_wh=(1280, 720), allow_edge_entry="left"
    )[0]

    # 4. Head chopped flat across top -> FAIL!
    top_chop = clean.copy()
    top_chop[:68, :] = 0.0
    ok_tc, msg_tc = audit_character_completeness(top_chop)
    assert not ok_tc and "TOP_HEAD_OR_CROWN_CHOP" in msg_tc, msg_tc

    # 5. Waist/torso cut flat floating above ground with no desk/edge -> FAIL!
    bot_chop = clean.copy()
    bot_chop[210:, :] = 0.0
    ok_bc, msg_bc = audit_character_completeness(bot_chop)
    assert not ok_bc and "FLOATING_HALF_BODY_BOTTOM_CUT" in msg_bc, msg_bc
    # Same bust anchored cleanly flush to bottom border y=H-1 -> PASS!
    assert audit_character_completeness(
        bot_chop, placed_bbox_xyxy=(200, 420, 460, 719), canvas_wh=(1280, 720)
    )[0]
    # Same bust behind a foreground desk/ledge (occluded_bottom=True) -> PASS!
    assert audit_character_completeness(bot_chop, occluded_bottom=True)[0]

    print("SELF-TEST PASS: ALL 5 character_completeness_gate_v16 checks verified OK!")


def main() -> None:
    ap = argparse.ArgumentParser(description="NEXUS Character Completeness & Zero-Half-Cut Gate v16.3")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--check", type=str)
    ap.add_argument("--annotate", type=str)
    ap.add_argument("--allow-edge", type=str, default=None, choices=["left", "right"])
    args = ap.parse_args()
    if args.self_test:
        _self_test()
    if args.check:
        ok, msg = audit_character_completeness(args.check, allow_edge_entry=args.allow_edge)
        print(msg)
        if args.annotate:
            _, p = annotate_cutout_completeness(args.check, args.annotate, allow_edge_entry=args.allow_edge)
            print("Saved diagnostic:", p)
        raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
