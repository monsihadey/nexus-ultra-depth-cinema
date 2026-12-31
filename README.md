# NEXUS Ultra-Depth Cinema Plugin (`v1.0.0`)

A **standalone, self-contained plugin** for ultra-deep **2.5D/3D cinematic parallax**, sculptural **3D neural-depth facial relief**, **Schaefer (2006) Rigid MLS puppet-pin acting**, wide sweeping **21°–24° camera orbits**, **EWS crane plunges**, **focus racks**, **48→21 mm Hitchcock Dolly-Zooms**, **near-camera bokeh motes**, and **rigid Rule-of-Thirds + 12 classical cinema composition laws**.

> **Frozen Policy:** This plugin is **separate** from `SUPREME_STYLE_PLUGIN (v16.0)` and is **FROZEN by default**. Never modify plugin files when revising or rendering individual videos unless explicitly requested. See [docs/05_PLUGIN_FREEZE_POLICY.md](docs/05_PLUGIN_FREEZE_POLICY.md).

## What's Inside
- **`SKILL.md`** — Executable end-to-end workflow & gate checklist.
- **`tools/relief_portrait_3d.py`** — Clean standalone `Depth-Anything-V2` portrait relief parallax (`warp_relief_portrait_3d`), depth extractor (`compute_portrait_depth_map`), and `render_near_bokeh_motes`.
- **`tools/cinema_core_v16.py`** — Enforces all **9** automated gates (Engine A/B routing balance, 12 camera angles, rigid Rule-of-Thirds, image quality/clarity, VFX restraint, WCAG text safe-zones, `earshot` audio audition, unified scene light, documentary completeness).
- **`tools/camera_rig_3d.py`** — Unified `PinholeCamera3D`, `arc_orbit_pose`, `dolly_zoom_focal`, ray-marched BG CoC bokeh, `warp_card_3d`.
- **`tools/mls_puppet_v15.py`** — Closed-form Schaefer (2006) Rigid MLS puppet-pin + cloth wind ripple.
- **`tools/cinema_fx_v12.py` / `v13.py` / `v14.py`** — Fire flicker, roaring flame liquify, 3-freq heat haze, ballistic oxblood streaks, blade stain, gamma-2.2 3-octave Nuke light wrap, Tyndall godray shaft-locked dust, `0 ms` instant impact collapse.
- **`tools/unified_scene_lighting.py`** — Single post-composite exposure/color-temp bus.
- **`examples/build_roman_v16.py`** — Verified `21.5 s`, `1280×720 @ 30 fps` Caesar → Augustus reference (`-13.8 LUFS`, `-1.0 dBFS`, `earshot p_real = 0.97`, `L=0 / R=1279` arm bounds).

## Quick Verification
```bash
python3 tools/cinema_core_v16.py
python3 tools/relief_portrait_3d.py
```

## Evidence
- `evidence/roman_v16_final_MP4_verify.jpg` — 8 verified frames from the encoded 21.500 s master MP4.
- `evidence/roman_v16_orbit_compare.jpg` — Side-by-side `-13°` vs `+13°` 3D facial relief & temple banner sweep.


<!-- V16.1_DEEP_EXECUTION_BRAIN_LOCK -->
## MANDATORY V16.1 DEEP EXECUTION BRAIN (ADDITIVE — ZERO PRIOR RULES REMOVED!)
Before generating ANY image, cutout, animation, or audio frame, EVERY AI MUST:
1. **Read EVERY `.md`, `.json`, and `.py` file in this plugin** and pass `tools/scene_placement_and_lighting_v16.py:audit_plugin_read_receipt()` (`examples/plugin_read_receipt_template.json`) — **ZERO surface-skimming!**
2. **Literal Narration → Duration → Sub-Beats → Dedicated Asset Manifest** (`examples/hitler_farewell_handshake_manifest.json` — e.g. *"Hitler says goodbye to his soldiers, shook their hands"* = Shot A wide staggered soldier cutouts + Hitler sliding left, Shot B zoomed-in match-BG handshake close-up with two dedicated off-edge MLS arms clasping at `(0.50W, 0.56H)` — **NEVER a static seated chair pan!**).
3. **Exact Placement Math (`place_hero_on_thirds`, `place_two_shot_interaction`, `place_crowd_staggered`)** — NEVER drop characters randomly!
4. **7–8 Min (up to 15) True Z-Layers** (`audit_layer_stack`), **3–4 Min / 9–10 Max Motivated FX Assets** (`audit_scene_fx_budget`), **zero bad fog/smog overlays**.
5. **1200% Cutout Perfection** — `audit_cutout_alpha_quality()` + visual inspection of **dark + white + magenta checkerboard** `build_cutout_triple_bg_proof()` (caught shirt-cuff bite vs clean `halo=0.000` proof in evidence!).
6. **Ambiance-Matched 2.5D/3D Volumetric Rays (`render_depth_volumetric_rays`) + Reactive Multi-Source Directional Lighting & Thunderstorm Lightning (`compute_lightning_storm_profile`, `apply_directional_reactive_light`)** — blue storm → blue rays; red moon → crimson rays; left window lightning → left side of face/body/props flashes identically!
7. **Cinema Color Design & 6 LUTs (`apply_cinema_grade_lut`)** + **Action→Reaction Rigid MLS/Liquify Physics** + **3D Factually-Correct Maps & Animated Cards** + **`earshot`-Audited Realistic SFX** + **10× Visualize→Critique→Auto-Fix Loop**!
<!-- /V16.1_DEEP_EXECUTION_BRAIN_LOCK -->



<!-- V16.2_REALISTIC_SHADOW_CASTING_LOCK -->
## MANDATORY V16.2 REALISTIC SHADOW CASTING & LIGHT-OCCLUSION LAW (ADDITIVE!)
Whenever ANY subject, character, arm, pillar, prop, crown, or card sits between **ANY light source** and a surface or camera, it MUST cast a physically accurate shadow via `tools/realistic_shadow_caster_v16.py` (never dead `#000000` ovals or floating cutouts!):
- **Contact AO** (`cast_contact_ao`) grounds feet/hands/props right at the surface seam.
- **Floor PCSS** (`cast_floor_shadow_pcss`) stretches away from light with sharp-at-feet → soft-at-tip progressive blur + ambient fill tint.
- **Point / Spot Radial Wall Shadows** (`cast_point_light_wall_shadow`) expand/blur by `M=(wall_z-light_z)/(occ_z-light_z)` and `source_radius_px` (crisp for bare bulbs/lightning; soft for windows).
- **Ray-Marched Volumetric Shadow Lanes** (`carve_volumetric_shadow_lanes`) let occluders literally carve dark crepuscular shadow rays straight through godrays, fog, blue storm shafts, or red moon haze!
- **Multi-Light Reactivity** (`apply_multi_light_shadows`) stacks independent opposing shadows scaling proportionally with each light's live flicker/lightning intensity!
- Visual 4-scenario proof bundled: `shadow_physics_proof_sheet.jpg`.
<!-- /V16.2_REALISTIC_SHADOW_CASTING_LOCK -->


<!-- V16.3_ZERO_HALF_CUT_CHARACTERS_LOCK -->
## MANDATORY V16.3 ZERO HALF-CUT CHARACTERS, MISSING SHOULDERS & FLOATING TORSOS LAW (ADDITIVE!)
COMPLETELY DISALLOWS placing ANY character, bust, soldier, or subject cutout that is cut in half, missing a shoulder, sliced straight along a side/arm, decapitated at the crown, or floating with a flat bottom cut mid-frame!
- **Enforcer Tool:** `tools/character_completeness_gate_v16.py` (`audit_character_completeness()`, `annotate_cutout_completeness()`).
- **Mandatory Spec:** Always include `"FULL UNCROPPED SILHOUETTE, both left and right shoulders completely visible, full head and crown intact, generous 15% empty background margin"` in character generation prompts — OR anchor edge-entering arms strictly past `x <= 0` / `x >= W-1` across the entire camera orbit, OR anchor busts flush at `y >= H-1` / behind a real foreground desk/ledge occluder!
- **Visual Proofs Added:** `character_completeness_proof.jpg` (real gate catching straight shoulder chops on `caesar_cu.png` and `augustus_cu.png`!) + `shadow_physics_proof_sheet_clean.jpg` (clean unchopped column shadow proof — zero half-cut characters!).
<!-- /V16.3_ZERO_HALF_CUT_CHARACTERS_LOCK -->
