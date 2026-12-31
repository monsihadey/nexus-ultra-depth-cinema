---
name: nexus-ultra-depth-cinema
description: Standalone Ultra-Depth 2.5D/3D Cinematic Parallax Plugin (v1.0.0) combining Depth-Anything-V2 sculptural 3D facial relief, Schaefer (2006) Rigid MLS puppet-pin acting, 12 Z-stratified planes, 21-24 deg wide camera orbits, EWS crane plunges, focus racks, 48->21mm Hitchcock Dolly-Zooms, near-camera bokeh dust motes, strict Rule-of-Thirds & 12 classical cinema rules, dual-engine routing (Engine A majority / Engine B <=3 crisp maps & real photos), unified scene lighting, VFX restraint, and earshot audio gating. FROZEN: never modify plugin files during video iterations unless explicitly asked.
---

# NEXUS Ultra-Depth Cinema Plugin (v1.0.0 — Standalone)

> **PERMANENT FREEZE LAW (`docs/05_PLUGIN_FREEZE_POLICY.md`):**
> **NEVER edit, patch, or overwrite ANY file in this plugin when building or revising videos unless the user EXPLICITLY asks to update the plugin!** Video-specific tweaks live solely inside each video's own output directory.

## When to Use This Plugin
Use whenever a user asks for ultra-deep, dramatic, museum-grade **2.5D / 3D cinematic parallax** documentary or historical scenes with:
- Sculptural 3D-turning hero portraits (**not** flat 2D billboard cards!)
- Rigid articulated limbs, fingers, blades, crowns, and billowing banners
- Wide sweeping 3D camera orbits, establishing crane plunges, rack focuses, and Hitchcock Dolly-Zooms
- Strict Rule-of-Thirds framing, 12 classical cinema composition rules, and zero slop

## Core Execution Workflow
1. **Plan & Gate BEFORE Rendering (`tools/cinema_core_v16.py`)**
   - **`audit_engine_balance_and_routing()`**:
     - **Engine A (`MULTI_LAYER_PUPPET_25D`)** = **majority (`>= 60%`)** of shots & **100% of `painted_scene` beats** (BANNED on `map` / `archival_photo`!).
     - **Engine B (`NEURAL_DEPTH_3D_ORBIT`)** = **`<= 3` well-made scenes per 60 s video**, strictly on crisp **`>= 1000 px`** `map` and `archival_photo` plates!
   - **`audit_camera_angle_diversity()`**: Rotate across 12 angle archetypes; **zero consecutive duplicate `angle_type` or `shot_size`**, `<= 25%` per angle.
   - **`audit_rule_of_thirds_and_cinema()`**: Applies to **100% of scenes** (Engine A + Engine B + maps + real photos — zero exemptions!). Eyes on `thirds_left` `[0.28..0.39W]`, `thirds_right` `[0.61..0.72W]`, or justified `power_center` `[0.45..0.55W]`; eye-line `[0.29..0.42H]`; headroom `[0.05..0.16H]`; lead room; 180° axis; 30° cut rule; full limbs past border; `hand/prop ∈ [0.85..1.45]` (macro hands banned on `EWS/WS/MS`!).

2. **Build 12 Z-Stratified Planes (`docs/01_ULTRA_DEPTH_3D_ARCHITECTURE.md`)**
   - Compute `Depth-Anything-V2-Small-hf` depth maps for both backgrounds AND RGBA hero cutouts via **`tools/relief_portrait_3d.py:compute_portrait_depth_map()`**.
   - **Order per shot (back → front):**
     1. Deep BG plate (`z=4.0–18.5 m`, `overscan=1.42–1.48`, `aperture_k=2.4–2.8` thin-lens CoC bokeh!)
     2. Distant atmospheric haze & rear architectural glow
     3. Background Tyndall godray plane + shaft-locked dust (`render_godray_with_shaft_dust`)
     4. Floating world-space title / plaque card (`z=3.15–4.20 m` — occluded behind FG hero/columns!)
     5. Midground props (e.g., blazing brazier with `roaring_flame_liquify` + 3-freq `heat_haze` + localized embers!)
     6. Rear prop arc (e.g., back crown half `z=2.56 m`)
     7. Hero portrait: **`rig_hero_portrait_mls()`** → **`warp_relief_portrait_3d()`** (true 3D nose/brow/cheek turn + micro-normal shading!) → **`warp_card_3d()`** → BG drop shadow → gamma-2.2 3-octave Nuke **`apply_cinematic_light_wrap()`**
     8. Contact shadow (e.g., brow shadow under descending crown) + `0 ms` instant impact burst (`render_ballistic_blood_burst` — dark oxblood, zero smoke/blobs!)
     9. Front prop arc (e.g., front crown half `z=2.42 m`) & foreshortened close action arm (`z=1.96 m` — full-length off-edge Rembrandt sleeves touching `x=0` / `x=W-1`!)
     10. Foreground diagonal Tyndall ray + **large near-camera bokeh dust motes (`render_near_bokeh_motes`, `z=1.05–1.65 m`)**
     11. Widened outer framing FG columns (`z=0.92 m`, `±0.64..0.74 m`, zero limb clipping!)
     12. **`apply_unified_scene_light(lamp_gain)`** applied **ONCE** over the full composite!

3. **Camera Choreography (`tools/camera_rig_3d.py`)**
   - Opening **`EXTREME_WIDE_CRANE`** (`30→43 mm`, high→low plunge) → speed-ramp masked marble pillar wipe (`cuts=0`).
   - Action **`ARC_ORBIT_LEFT`** (`21°` sweep, focus rack hero → foreground blade, `-3.4°` Dutch snap on `0 ms` hit).
   - Heroic **`LOW_ANGLE_HERO_PUSH`** (`24°` arc, billowing banners, full-length MLS finger release + wrist peel-back).
   - Finale **`HITCHCOCK_DOLLY_ZOOM`** (`48→21 mm`, `cam_z=0→1.32 m`, colonnade explodes backward behind hero).

4. **VFX Restraint, Text Safe-Zone & `earshot` Audio Gate**
   - **Ban** full-screen cheesy stock fire/spark/fog video overlays (`audit_vfx_restraint()`).
   - **WCAG `>= 4.5:1`** contrast + zero face/prop collisions (`audit_text_safe_zone()`).
   - **`earshot rank`** every music/SFX track (`music_z >= +2.5`, `sfx_z >= +2.0`, zero jazz/rock/romantic mismatch!) + **`earshot realness`** (`p_real >= 0.77`) + post-AAC `ebur128` (`-14 ± 1 LUFS`, `<= -1.0 dBTP`).
   - Always anchor audio bed with `anullsrc` so `amix`/`sidechaincompress` never truncates duration!

## Reference & Proof
- Runnable reference: `examples/build_roman_v16.py` + `examples/shot_plan_example.json`
- Visual proofs: `evidence/roman_v16_final_MP4_verify.jpg`, `evidence/roman_v16_orbit_compare.jpg`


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
