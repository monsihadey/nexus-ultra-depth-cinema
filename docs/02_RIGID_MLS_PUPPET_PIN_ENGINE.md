# 02 — Schaefer (2006) Rigid MLS Puppet-Pin Engine (`tools/mls_puppet_v15.py`)

## Core Pin Roles
- **`hold` (`w=4.0`)**: Locks off-screen shoulders, garment edges, and portrait bases to the frame anchor.
- **`starch` (`w=3.5–5.5`)**: Locks rigid geometry — **forged steel blades, crowns, palms, cuffs, and eye-bridges** — so metal and faces NEVER bend like rubber.
- **`bend` (`w=2.0–3.5`)**: Natural rotational pivots for wrists, elbows, and necks.
- **`pos` (`w=1.2–1.6`)**: Expressive offsets — `32–46 px` thumb & 4-finger splay on release, `±18°` wrist peel-back, jaw drop (`24 px`), shoulder sag (`42 px`), and secondary toga sleeve drape lag.

## Mandatory Limb & Cloth Rules
- **Full-length off-edge arms**: Always verify `L_min_x == 0` and `R_max_x >= W-1` across the entire camera orbit (e.g., `arm_sc=0.64` across a `24°` arc). **ZERO** median-extruded tube sleeves or floating chopped wrists!
- **Cloth wind ripple (`apply_cloth_wind_ripple`)**: Ripple hanging banners/flags/drapes **before** 3D pinhole projection (clamped zero-NaN).
- **0 ms Impact Collapse (`immediate_impact_collapse_kinematics`)**: Instant shock frame (`skip shutter blend` for `±2` frames around strike!), `-10°` recoil, `-48°` gravity buckle receding into Z-depth (`~1.0 s` exit `y > 720`).
