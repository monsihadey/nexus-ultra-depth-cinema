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
