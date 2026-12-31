# ZERO HALF-CUT CHARACTERS, MISSING SHOULDERS & FLOATING TORSOS LAW (v16.3)

> **HARD RESTRICTION — ZERO EXCEPTIONS:** It is **COMPLETELY DISALLOWED** to place any character, portrait, statue, soldier, or subject cutout in a frame if they are **cut in half, missing a shoulder, sliced straight along a side/arm, decapitated at the crown, or floating with a flat bottom cut mid-frame!**

Enforced automatically by **`tools/character_completeness_gate_v16.py`**.

---

## 1. The 5 Banned Crop Defects (Caught Automatically!)
| Defect | What It Looks Like | Hard Fix Required |
|---|---|---|
| `LEFT_SHOULDER_OR_SIDE_CHOP` | Straight razor-sliced left toga/shoulder/arm hanging inside open background | Regenerate/fetch **BOTH complete shoulders** with `>= 15%` empty side margin, OR anchor cut edge strictly at **`x <= 0`**! |
| `RIGHT_SHOULDER_OR_SIDE_CHOP` | Straight vertical right arm/shoulder cutoff floating mid-frame | Regenerate with full right shoulder & margin, OR anchor strictly at **`x >= W - 1`**! |
| `TOP_HEAD_OR_CROWN_CHOP` | Flat sliced forehead/hair/laurel wreath floating below top frame | Regenerate full head + hair + **`0.05–0.16H` headroom**! |
| `FLOATING_HALF_BODY_BOTTOM_CUT` | Character ends abruptly in mid-air at chest/waist with horizontal cut line | Use a **full-body standing figure** grounded on the floor, OR anchor bottom edge flush at **`y >= H - 1`**, OR physically hide lower body behind a real **foreground desk / podium / wall / ledge** (`occluded_bottom=True`)! |
| `MISSING_LEFT/RIGHT_SHOULDER_ASYMMETRY` | One shoulder visibly truncated (`< 0.52×` opposite side) with flat cut border | Regenerate symmetrical complete upper body / full body! |

## 2. Mandatory Image-Generation Prompt Clause (Every Character!)
Always append this exact clause whenever generating ANY character or crowd cutout:
> **"FULL UNCROPPED SILHOUETTE, BOTH LEFT AND RIGHT SHOULDERS COMPLETELY VISIBLE, FULL HEAD AND CROWN INTACT, generous 15% empty background margin on left, right, and top edges, ZERO cropped shoulders, ZERO cut-off arms, ZERO flat side slices, ZERO mid-body floating cuts."**

For **edge-entering arms** (e.g., handshake, sword, lever, crown hands):
> **"LONG FULL-LENGTH ARM extending seamlessly past the outer left/right edge of the 16:9 canvas (`x <= 0` or `x >= W - 1`) across the ENTIRE camera orbit — NEVER stop the sleeve inside the visible frame!"**

## 3. Mandatory Gate Before Compositing ANY Character
1. Run `python3 tools/character_completeness_gate_v16.py --check <cutout.png> --annotate <diag.jpg>`
2. Inspect the red/green diagnostic border overlay AND the triple-BG cutout proof sheet!
3. If **ANY** red border bar appears on a floating edge → **STOP! Do NOT composite that cutout!** Regenerate uncropped OR anchor flush to frame border / behind foreground occluder!

## 4. Real Catch Recorded (`character_completeness_proof.jpg`)
When audited directly against our own earlier `caesar_cu.png` used in `shadow_physics_proof_sheet.jpg`, the gate **immediately caught** the straight sliced left toga shoulder (`LEFT_SHOULDER_OR_SIDE_CHOP`)! Our clean re-render (`shadow_physics_proof_sheet_clean.jpg`) fixes it by anchoring the bust strictly off the left/bottom frame borders with zero exposed mid-frame cut seam!
