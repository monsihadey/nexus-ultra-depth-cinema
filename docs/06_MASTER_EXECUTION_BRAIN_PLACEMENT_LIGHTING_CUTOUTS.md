# MASTER EXECUTION BRAIN (v16.1) — Deep Narration-to-Scene, Placement, Cutouts, Reactive Lighting, Puppet-Pin/Liquify, Volumetrics, Color LUTs & 10× QA

> **WHY THIS MODULE EXISTS (READ FIRST — MANDATORY FOR EVERY AI):**
> When other AIs skim only a plugin's overview, they produce **lousy surface-level slop**: a single character sitting motionless in a chair across an action narration, random off-grid placements, scrappy white-halo cutouts, ugly opaque fog overlays, mismatched orange rays in a blue night storm, dead unlit hands during a lightning flash, and zero real animation or SFX sync.
>
> **EVERY AI reading this plugin MUST obey ALL 12 sections below on EVERY scene and EVERY frame — zero shortcuts, zero deletions of prior rules, zero skipping!**

---

## 1. Anti-Skim Protocol — Mandatory Read-Receipt & Full-Scene Fulfillment
Before generating **a single image, cutout, or video frame**, the AI MUST:
1. Read **every** `.md`, `.json`, and `.py` module listed in this plugin (never stop at `SKILL.md`!).
2. Fill out `plugin_read_receipt.json` (template bundled) listing **every file** + a real operative summary (`>= 15 chars`) and pass **`scene_placement_and_lighting_v16.audit_plugin_read_receipt()`**.
3. Build `scene_manifest.json` passing **`audit_scene_manifest()`** — proving every single plugin task is fulfilled on **every scene**!

---

## 2. Exact Narration → Duration → Literal Beat-by-Beat Visual Pattern
For **every** narration sentence in `word_timings.json`:
1. **Compute exact spoken duration:** `duration_s = last_word_end - first_word_start + 0.25s breath`.
2. **Decompose verbs & nouns into literal physical action sub-beats** (`1.5–4.0 s` each).
   - **Test:** Mute the audio. Can a viewer literally tell what sentence is being spoken from the movement alone? If NO → **redesign the shot!**
3. **Enumerate EVERY asset up front** (`bg_plate`, `fg_occluders[]`, `mid_characters[]`, `separate_animated_limbs[]`, `props[]`, `volumetric_planes[]`, `fx_assets[]`, `3d_cards[]`, `sfx_cues[]`).
4. **Animate every action with a physical reaction** (see Section 5).

### Worked Gold-Standard Case Study *(Exact Blueprint — Copy This Level of Thinking!)*
- **Narration:** *"Hitler says goodbye to his soldiers before dying, shook their hands."* (`~4.8 s`)
- **BANNED Lazy AI Output:** One static photo of Hitler sitting on a chair with a generic 2D pan/zoom!
- **REQUIRED Multi-Shot Dramatic Execution (`2` linked shots, `14+` assets, `8–10` Z-layers):**
  - **Shot A (`0.0–2.6 s`, `OVER_THE_SHOULDER` / `WS`, `180°` axis locked):**
    - `z=16.0 m` BG: Overcast ruined Chancellery courtyard (`>= 1000 px`, `Laplacian >= 35.0`).
    - `z=6.2 m` Volumetric: Cool slate-blue overcast **depth-occluded godrays** (`overcast_slate_day` `#C2D6E6`) with shaft-locked drifting ash/dust (`0.000` outside rays!).
    - `z=3.8, 3.4, 3.1, 2.8 m` **Left Third (`x=0.11..0.41W`, `foot_y_norm=0.81..0.90`)**: **`4` individually cut-out matte soldier figures** staggered via `place_crowd_staggered(4, "left")` facing **RIGHT** (lead room!). Each checked on dark/white/magenta checkerboard!
    - `z=2.55 m` **Right Third (`x=0.667W`, `eye_y=0.34H`, `headroom=0.09H`)**: **Hitler full-body cutout** placed via `place_hero_on_thirds(..., "thirds_right")` sliding smoothly **LEFT** toward the front soldier (`ease_out_expo` stride glide) with **Schaefer (2006) Rigid MLS** subtle coat-hem sway, shoulder lean, and reaching forearm!
    - `z=2.45 m`: Front soldier **separate reaching arm cutout** extending rightward toward Hitler (`reach_arm_cutout.png`)!
    - `z=1.30 m`: Near-camera out-of-focus ash/dust bokeh motes.
    - `z=0.92 m`: Dark ruined stone archway pillar framing outer edge (seamless parallax occluder!).
    - **SFX (`earshot`-ranked):** muffled courtyard boots on gravel + faint distant artillery rumble + wool coat rustle.
  - **Shot B (`2.6–4.8 s`, `MACRO_RACK_CU` / `ECU`, matched zoom & SAME courtyard BG heavily blurred `aperture_k=2.8`!):**
    - `z=8.0 m`: Exact same courtyard BG optically blurred into creamy overcast bokeh (zero jarring location jump!).
    - `z=6.0 m`: Matching cool overcast sky volumetric beam + gentle dust.
    - `z=2.18 m`: **`soldier_hand_sleeve_left_rgba.png`** entering cleanly off-screen **LEFT (`L_min_x == 0`)**!
    - `z=2.12 m`: **`hitler_hand_sleeve_right_rgba.png`** entering cleanly off-screen **RIGHT (`R_max_x >= W-1`)**!
    - **Exact palm clasp anchor `(0.50W, 0.56H)`** animated via **Schaefer (2006) Rigid MLS**: `starch` pins locking both wrist bones & gripped palm knuckle geometry (zero rubber bending!), `bend` pivots at forearms, `pos` pins driving **vertical handshake pump `±18 px` @ `2.2 Hz` + thumb squeeze + secondary wool-cuff lag!**
    - Soft **inter-palm contact shadow** + **directional overcast sky rim wrap** (`apply_directional_reactive_light`) + **`COLD_BUNKER_SLATE` LUT**!
    - **SFX:** subtle leather/skin palm clasp + coat-sleeve brush + somber low orchestral cello sustain!

---

## 3. Exact Mathematical Character, Two-Shot & Crowd Placement (ZERO Random Dropping!)
Use **`tools/scene_placement_and_lighting_v16.py`** — NEVER guess pixel offsets by eye!
- **Single Hero:** `place_hero_on_thirds(W, H, mode, eye_local_xy, head_top_local_y, src_w, src_h, target_eye_y_norm=0.35, target_headroom_frac=0.09)`
  - `thirds_left`: `eye_x = 0.333W` (`[0.28..0.39W]`), gazes **RIGHT**.
  - `thirds_right`: `eye_x = 0.667W` (`[0.61..0.72W]`), gazes **LEFT**.
  - `power_center`: `eye_x = 0.500W` (`[0.45..0.55W]`), **ONLY** for deliberate symmetry/coronation/headline/climax!
  - Eye-line: **`[0.29H..0.42H]`** · Headroom: **`[0.05H..0.16H]`**.
- **Two-Shot Interaction:** `place_two_shot_interaction(...)` — locks left & right characters on opposing thirds with matched eye-line (`|ey_L - ey_R| <= 0.03H`).
- **Multi-Figure Crowd / Soldiers:** `place_crowd_staggered(n, side, z_near=2.8, z_far=4.1)` — perspective-correct `scale ∝ 1/Z`, grounded foot-line height, progressive haze (`0.05 → 0.27`), progressive CoC blur (`0.3 → 2.9 px`). **ZERO floating feet, ZERO pasted clone stacks!**
- **Action Limbs & Props:** `hand/prop ∈ [0.85..1.45]`; macro hands **BANNED** on `EWS/WS/MS`; sleeves MUST anchor cleanly off-screen (`L_min_x == 0`, `R_max_x >= W-1`).

---

## 4. Minimum `7–8` (Up to `15`) True Parallax Z-Planes + Angles & Smoothness
Verified by **`audit_layer_stack(layers, min_layers=7, max_layers=15)`**:
1. `BG` (`10–18 m`): Far sky/horizon/distant hall (`overscan=1.42–1.48`, `aperture_k=2.4–2.8` CoC bokeh).
2. `MID_ARCH` (`6–10 m`): Midground walls, columns, ridges, ruins.
3. `VOLUMETRIC` (`5–7 m`): Ambiance-matched **depth-occluded** godrays + shaft-locked dust.
4. `WORLD_TEXT_CARD` (`3.2–4.2 m`): Floating 3D dates/callouts/Polaroids with homography tilt & drop shadows.
5. `CROWD` (`2.8–4.0 m`): Individual staggered secondary cutouts (`scale ∝ 1/Z`).
6. `HERO` (`2.4–2.6 m`): Hero portrait/body (`rig_hero_portrait_mls` → `warp_relief_portrait_3d` → cast drop shadow → reactive directional light wrap!).
7. `ACTION_LIMB` / `PROP` (`1.95–2.25 m`): Dedicated off-edge animated arms, handshakes, blades, crowns, pouring jerrycans, roaring fires!
8. `NEAR_BOKEH` (`1.1–1.65 m`): Sparse large out-of-focus foreground dust/ash/ember motes.
9. `FG_OCCLUDER` (`0.85–1.05 m`): Widened outer framing pillars/doorways/archways (`±0.64..0.74 m`).

- **Camera Angles:** Rotate across all **12** canonical archetypes — **zero consecutive repeats**, `<= 25%` share per angle, `>= 30°` cut rule or shot-size tier jump, silky cubic/exponential easing (`smooth_dolly`, `ease_out_expo`, `whip_s_curve`), and seamless transitions (masked pillar sweep, speed-ramp whip slide, match-on-action, crimson ink wipe strictly `0.25–0.55 s` at cut boundaries!).

---

## 5. Every Action Has a Reaction — Master Puppet-Pin & Liquify Research Bible
1. **Disney's 12 Principles Adapted to Documentary Motion:**
   - **Anticipation** (`0.25–0.45 s` wind-up before strike, reach, lever pull, or step).
   - **0 ms Contact Reaction** (skip shutter blend on `±2` frames around hit/bolt/slam; instant shock face swap + recoil impulse + camera micro-jolt + `-3.4°` Dutch roll + brief exposure drop!).
   - **Follow-Through & Overlapping Action** (coat hems, cloak sleeves, flags, cuffs, and hair lag `80–160 ms` behind rigid bone motion!).
   - **Slow In / Slow Out** (NEVER linear constant-speed pans — always ease-in/out!).
   - **Arcs** (hands, heads, blades, crows, arrows travel along curved arcs, never robotic straight lines!).
2. **Schaefer (2006) Closed-Form Rigid MLS Puppet-Pin (`tools/mls_puppet_v15.py`):**
   - `hold` (`w=4.0`) off-screen anchors · `starch` (`w=3.5–5.5`) rigid bones/blades/crowns/palms/eyes · `bend` (`w=2.0–3.5`) wrists/elbows/knees/necks · `pos` (`w=1.2–1.8`) fingers (`32–46 px` splay!), jaws (`24 px`), shoulders (`42 px`), cloth drape lag!
3. **Flow-Field Liquify Recipes (Organic Living World!):**
   - **Roaring fire / explosion flame:** `amp_x=40–44 px`, `amp_y=36–40 px`, multi-octave rising warp + dual fire bloom + **3-freq heat haze (`1.65–1.85 px`)** above flame tip.
   - **Candle / match flame:** `amp_x=9–12 px`, `amp_y=11–14 px`, high-frequency flicker synced to coupled face light `L(t)`!
   - **Flags / banners / cloaks / curtains:** `apply_cloth_wind_ripple(amp_x=4.8–5.6, amp_y=1.6–1.9, freq_y=0.044, speed=2.6)` **before** 3D pinhole warp!
   - **Water / smoke wisps / hair drift:** low-amplitude divergence-free sine/curl displacement field (`zero NaN`, clamped coords!).

---

## 6. Ambiance-Matched 2.5D/3D Volumetric Lights & Reactive Multi-Source Directional Lighting
- **Color-Match Law (`match_volumetric_color()` + `render_depth_volumetric_rays()`):**
  | Scene Ambiance | Required Volumetric Ray Color | Preset |
  |---|---|---|
  | Night rain / thunderstorm | **Cool Blue (`#75B8FF`)** | `blue_night_storm` |
  | Red blood moon / burning skyline | **Crimson-Red (`#FF4738`)** | `red_moon_crimson` |
  | Candle / brazier / fireplace | **Warm Amber (`#FFAD4C`)** | `amber_fire_brazier` |
  | Overcast daylight / ruins | **Cool Slate-Cyan (`#C2D6E6`)** | `overcast_slate_day` |
  | Sunset imperial hall / temple | **Golden Hour (`#FAC270`)** | `imperial_golden_sunset` |
  | Fluorescent bunker corridor | **Steel Cyan (`#94CCE8`)** | `cyan_fluorescent_bunker` |
  | Thunderstorm lightning bolt | **Electric Blue-White (`#C7E6FF`)** | `lightning_bolt_flash` |
- **Foreground Depth Occlusion:** Pass real `bg_depth_norm` so pillars/roofs/window frames carve **dark shadow bands** across the volumetric cone! Dust particles stay **strictly inside visible shafts (`0.000` outside)**.
- **Reactive Multi-Source Directional Lighting (`apply_directional_reactive_light()` + `compute_lightning_storm_profile()`):**
  - **Rule:** ANY active light source (left flickering bulb, right brazier, **outside window lightning crack**, red siren, muzzle flash) drives **simultaneously**:
    1. Room/fixture luminance bloom
    2. **Same-side (`left`/`right`/`top`) directional illumination & opposite-side shadow darkening on EVERY cutout character and object**
    3. **Gamma-2.2 3-octave Nuke directional light wrap** matching the exact `light_rgb`
    4. Coupled cast contact shadows & final **`apply_unified_scene_light(lamp_gain)`**!

---

## 7. `1200%` Clean Cutouts & Anti-Bad-Smog/Fog Law
- **ZERO** ugly opaque/grey rectangular smog or cheesy stock fog/fire overlays (`BANNED_BAD_FOG_AND_STOCK_ASSETS`).
- **ONLY** true transparent RGBA PNG/WebP cutouts (or verified clean screen-blend fire/light leaks / pure-solid keyed backdrops).
- **Mandatory Automated + Visual Gate:**
  1. Pass **`audit_cutout_alpha_quality(rgba_path, require_edge_touch=...)`** (`halo <= 0.14`, `stray_islands <= 2`, clean FG coverage, off-edge limb anchor check!).
  2. Run **`build_cutout_triple_bg_proof(rgba_path, proof.jpg)`** and **visually inspect the cutout on DARK (`#141416`), WHITE (`#F4F4F4`), AND MAGENTA CHECKERBOARD** — if ANY fringe, jagged edge, erased face hole, or debris speck appears, **fix & re-check BEFORE compositing!**

---

## 8. Scene Effects Budget: Minimum `3–4`, Maximum `9–10` Motivated FX Assets
Verified by **`audit_scene_fx_budget(fx_assets, min_fx=3, max_fx=10)`**:
Valid clean cinema FX asset categories (mix `3–10` per scene as story motivates):
1. Depth-occluded ambiance-matched volumetric godray
2. Shaft-locked Tyndall dust particles
3. Gamma-2.2 3-octave directional light wrap
4. Live flame/water/cloth/hair liquify or ripple
5. Reactive flicker / lightning shadow pulse
6. Soft cast contact shadow under props/hands/crowns/cards
7. Near-camera out-of-focus bokeh motes
8. Atmospheric depth veil / CoC lens blur
9. 3D tracked evidence card / animated highlighter / real SVG marker
10. Motivated cut-boundary transition (marble pillar wipe, crimson ink bleed, speed-ramp slide)

---

## 9. 3D Factually-Correct Maps & 3D Animated Cards/Typography
- **Maps:** Cross-check historical borders/rivers/frontlines against **>= 2** verified historical/geographic sources (`Natural Earth`, `Wikimedia Commons` GeoJSON/SVG, historical atlases — zero hallucinated coastlines or unlabeled red blobs!). Displace with **real terrain relief (`Depth-Anything` / DEM)** inside `PinholeCamera3D`, draw glowing 3D-elevated curved route arcs + animated arrowheads, attach tilted **3D Polaroid evidence insets**, and keep every pill label WCAG `>= 4.5:1` with zero overlap!
- **3D Cards & Typography:** Perspective homography (`warp_card_3d`) with subtle drift + cast drop shadow, staggered `ease_out_expo` spring entry, **multiply-mode animated highlighter sweeps** behind real text ink, solid style-accent pill highlights, and strict WCAG `>= 4.5:1` + zero face/prop collisions!

---

## 10. Cinema Color Design, LUTs & Act-Based Grading (`apply_cinema_grade_lut()`)
- Linear working space (gamma 2.2) → 3-way Lift/Gamma/Gain → filmic contrast pivot → restrained saturation → warm highlight halation → organic 35 mm grain (`0.016–0.032`).
- **Act Progression:** Act I (establishing tension `OVERCAST` / `COLD_BUNKER_SLATE`) → Act II (rising dread `STORM_NIGHT_BLUE` / `CRIMSON_EMBER_WAR`) → Climax (high-contrast harsh split-tone) → Resolution (`DAWN_RESOLUTION_GOLD` / `IMPERIAL_REMBRANDT_GOLD`).
- **Black-point cohesion:** Match every cutout's black floor to the scene (`black_blend=0.26–0.32`) and verify skin tones stay natural (never green/magenta!).

---

## 11. God-Tier Realistic Sound Design (`earshot` + Plugin Libraries)
1. Assign a **dedicated SFX plan per scene step** (ambience bed + foley footsteps/cloth/doors/paper/clasp + physical action impact + low-end swell).
2. Source from documented free libraries (`Openverse Audio`, `Freesound`, `Mixkit`, `earshot` real-recording bank) — **NEVER guess by filename!**
3. **`earshot rank`** top 5 candidates per cue (`music_z >= +2.5`, `sfx_z >= +2.0`, reject jazz/rock/marimba/squelch mislabels!).
4. Anchor `ffmpeg` `amix` to **`anullsrc=r=48000:cl=stereo:d=<DUR>`** (`duration=first`) so `sidechaincompress` never clips the tail!
5. Pass **`earshot realness` (`p_real >= 0.77`)** + post-AAC `ebur128` (**`-14.0 ± 1.0 LUFS`**, **`True Peak <= -1.0 dBFS`**).

---

## 12. Mandatory `10×` Visualize → Critique → Auto-Fix Loop
Before delivering ANY scene:
1. **10 Ideas** → pick the strongest literal cinematic visual for the narration.
2. **10 Storyboards** → lock exact camera angles, thirds, lighting, and sub-beats.
3. **Asset & Cutout Audit** → run `audit_cutout_alpha_quality()` + visually inspect **triple-BG proof**.
4. **Render Proof Strip** → draw `3×3` Rule-of-Thirds + safe-zone overlay.
5. **10 Adversarial Self-Critique Rounds** checking: *(1) literal narration match, (2) Rule of Thirds/lead room, (3) 7–15 Z-layers, (4) FX budget 3–10 & zero bad fog, (5) cutout edges, (6) puppet-pin stiffness & action-reaction timing, (7) volumetric color match & depth occlusion, (8) reactive directional lighting/lightning match, (9) LUT/black-point cohesion & WCAG `>= 4.5:1`, (10) `earshot` SFX sync & realism*.
6. **Auto-Fix Loop:** If **ANY** item fails even slightly, fix that exact asset/animation/light/SFX and **re-render + re-inspect** until **100% pass**!
