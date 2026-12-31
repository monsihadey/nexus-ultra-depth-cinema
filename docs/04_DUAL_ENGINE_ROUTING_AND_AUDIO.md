# 04 — Dual-Engine Routing, Lighting, VFX Restraint & `earshot` Audio Gate

## Engine Balance & Media Routing (`audit_engine_balance_and_routing`)
- **Engine A — `MULTI_LAYER_PUPPET_25D`**: Majority (**`>= 60%`** of shots) and **100% of `painted_scene` beats**. **BANNED** on `map` and `archival_photo` plates!
- **Engine B — `NEURAL_DEPTH_3D_ORBIT`**: Selective cap (**`<= 3` well-made scenes per 60 s video**), strictly on crisp **`>= 1000 px`** (`Laplacian >= 35.0`) `map` and `archival_photo` plates with distinct camera angles!

## Unified Scene Lighting (`tools/unified_scene_lighting.py`)
Composite unlit BG + contact shadow + limbs/props + Nuke light wrap **FIRST**, then apply `apply_unified_scene_light(lamp_gain)` **ONCE** over the whole frame so foreground limbs dim and cool in exact lockstep with the room.

## VFX Restraint & Text Safe-Zone
- **Banned full-screen stock overlays**: `smoke_overlay_18052.mp4`, `embers_fire_48299.mp4`, `sparks_3465.mp4`, `fog_black_2928.mp4`, `fog_black_50957.mp4`, `dust_particles_11920.mp4`, `oldfilm_4421.mp4`.
- Motivated localized FX only (`roaring_flame_liquify`, `heat_haze`, shaft-locked dust, near bokeh motes, pillar wipes at cuts).
- Text boxes MUST pass **WCAG `>= 4.5:1`** contrast and zero collisions with faces/eyes/props (`audit_text_safe_zone`).
- Online library assets ONLY (Wikimedia/Openverse/Mixkit SVGs & photos) — zero self-drawn PIL arrows, vials, clocks, jerrycans, or X's.

## `earshot` Audio Gate & Exact-Duration Anchor
- **Never pick music/SFX by filename!** Require `earshot rank` (`music_z >= +2.5`, `sfx_z >= +2.0`, zero genre mismatch like jazz/rock in solemn history docs!) + `earshot realness` (`p_real >= 0.77`).
- Permanent bans: `dramatic_493.mp3` (jazz), `dramatic_51.mp3` (rock), `mus_dram_0_silent_descent.mp3` (jazz), `cinematic_93.mp3` (romantic).
- Always anchor `ffmpeg` `amix` mixes to an `anullsrc=r=48000:cl=stereo:d=<DUR>` base track (`duration=first`) so `sidechaincompress` never clips the tail!
- Target post-AAC `ebur128`: **`-14.0 ± 1.0 LUFS`**, **`True Peak <= -1.0 dBFS`** (`alimiter=limit=0.79:level=false`).
