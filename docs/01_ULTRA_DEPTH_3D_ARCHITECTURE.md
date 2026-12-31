# 01 — Ultra-Depth 3D Architecture (12 Z-Planes + Facial Relief + Orbits)

## Why Flat 2.5D Cards Fall Short
Warping a hero portrait as a flat billboard (`warp_card_3d` alone) makes the nose, ears, wreath, and back shoulder slide as one flat sheet of paper once camera yaw exceeds `±6°`.

## The Ultra-Depth Stack (`tools/relief_portrait_3d.py` + `tools/camera_rig_3d.py`)
1. **Background Depth Plate (`Depth-Anything-V2-Small-hf`, `z=4.0–18.5 m`)**
   - Always use `overscan=1.42–1.48` for `21°–24°` wide orbits so ZERO edge mirroring leaks in.
   - Thin-lens CoC bokeh: `aperture_k=2.4–2.8`, `dof_max=4.2` so deep architecture softens cinematically when focus locks on foreground action.
2. **Foreground Portrait 3D Relief (`warp_relief_portrait_3d`)**
   - Extract normalized foreground-dilated depth (`compute_portrait_depth_map`) on every RGBA hero cutout (smooth Gaussian dilation prevents border tearing).
   - Apply **AFTER** `rig_hero_portrait_mls()` acting and **BEFORE** `warp_card_3d()` projection:
     - `dx = -radians(yaw_deg) * relief_px * 3.1 * (d_sm - 0.44)`
     - `dy = -radians(pitch_deg) * relief_px * 1.9 * (d_sm - 0.44)`
     - Sobel `gx` directional micro-normal shading (`[0.90..1.12]`) so cheekbones, nose bridge, and wreath catch key light as the camera sweeps!
3. **12 Z-Stratified Planes (Back → Front)**
   1. Deep BG plate (`4.0–18.5 m`)
   2. Atmospheric haze / architectural glow (`5.5 m`)
   3. Rear diagonal Tyndall godray + shaft-locked dust (`6.2 m`)
   4. World-space carved title/plaque (`3.15–4.20 m` — occluded behind FG!)
   5. Midground live fire/prop (`2.28 m` — `roaring_flame_liquify` + 3-freq `heat_haze` + localized embers)
   6. Rear crown/prop arc (`2.56 m`)
   7. Sculptural 3D-relief hero (`2.50–2.55 m` + drop shadow + gamma-2.2 3-octave Nuke light wrap)
   8. Dynamic contact shadow + `0 ms` ballistic burst (dark oxblood streaks, zero smoke/blobs)
   9. Front crown/prop arc (`2.42 m`) & foreshortened close action arm (`1.96 m` — full-length off-edge sleeves!)
   10. Foreground diagonal Tyndall ray (`1.50 m`)
   11. **Large near-camera bokeh dust motes (`render_near_bokeh_motes`, `1.05–1.65 m`)**
   12. Widened outer FG framing columns (`0.92 m`, `±0.64..0.74 m`, zero limb slicing)
4. **Wide Cinematic Camera Archetypes**
   - **`EXTREME_WIDE_CRANE`**: `30 → 43 mm`, `y=-0.34 → +0.02`, `z=-0.92 → +0.56`, plunging toward the subject before a speed-ramp masked pillar wipe (`cuts=0`).
   - **`ARC_ORBIT_LEFT` (Action)**: `21°` sweep (`-12.5° → +8.5°`), dynamic focus rack (`2.55 m` hero → `1.96 m` foreground blade), `-3.4°` Dutch snap on `0 ms` impact.
   - **`LOW_ANGLE_HERO_PUSH` (Triumph)**: `24°` sweep (`-11.5° → +12.5°`), heroic low-angle rise (`y=+0.14 → 0.0`, `pitch=+2.8° → +1.0°`).
   - **`HITCHCOCK_DOLLY_ZOOM` (Finale)**: `48 → 21 mm` (`cam_z=0 → 1.32 m`, `R=2.52 → 1.20 m`) keeping hero locked center while the colonnade explodes backward.
