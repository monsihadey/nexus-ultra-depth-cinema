# 03 — Rigid Cinema Composition & Rule-of-Thirds Law

> Applies to **100% of scenes** (Engine A, Engine B, maps, cards, and real archival photos — ZERO exemptions!). Audited by `tools/cinema_core_v16.py`.

```
+-------------------+-------------------+-------------------+  y=0.00
|  headroom margin  |  0.05H - 0.16H    |                   |
|                   * (0.333, 0.333)    * (0.667, 0.333)    |  y=0.333  <-- EYE-LINE [0.29H..0.42H]
|   thirds_left     |   power_center    |   thirds_right    |
|  [0.28W..0.39W]   |  [0.45W..0.55W]   |  [0.61W..0.72W]   |
+-------------------+-------------------+-------------------+  y=0.667
|  clean lower-3rd  * (0.333, 0.667)    * (0.667, 0.667)    |  <-- TEXT SCRIM / ANCHOR SAFE ZONE
+-------------------+-------------------+-------------------+  y=1.00
```

## 12 Classical Cinema Rules (Hard Gate)
1. **Rule of Thirds**: `thirds_left` `[0.28..0.39W]`, `thirds_right` `[0.61..0.72W]`, or justified imperial/monumental `power_center` `[0.45..0.55W]`.
2. **Eye-Line Lock**: Hero eyes always in `[0.29H..0.42H]`.
3. **Headroom**: `[0.05H..0.16H]` above crown of head.
4. **Lead Room**: Left-third subject looks RIGHT into open `2/3`; right-third subject looks LEFT.
5. **180° Axis Continuity**: Never cross the action axis unmotivated.
6. **30° Cut Rule**: Change camera angle `>= 30°` or jump shot-size tier between cuts (`EWS → CU`).
7. **Anatomical Prop Scale**: `hand/prop ∈ [0.85..1.45]`. Macro hands **BANNED** on `EWS/WS/MS` shots.
8. **Zero Cut Limbs**: Limbs anchor cleanly past frame borders (`L_min_x <= 0`, `R_max_x >= W-1`).
9. **Figure-Ground Separation**: CoC bokeh + Nuke light wrap + value contrast + outer FG framing columns.
10. **Unified Lighting**: One key direction + one post-composite `apply_unified_scene_light(lamp_gain)` exposure bus.
11. **Single Accent Color Discipline**: Desaturated backgrounds; one primary accent rationed to focal beats.
12. **Clean Negative Space & Instant Readability**: Minimum 3 readable depth planes; instant `< 0.5 s` clarity.

## 12 Camera Angle Archetypes (`audit_camera_angle_diversity`)
`EXTREME_WIDE_CRANE`, `HIGH_ANGLE_DESCENT`, `LOW_ANGLE_HERO_PUSH`, `ARC_ORBIT_LEFT`, `ARC_ORBIT_RIGHT`, `MACRO_RACK_CU`, `DUTCH_TENSION_SNAP`, `OVER_THE_SHOULDER`, `TOP_DOWN_TACTICAL_MAP`, `HITCHCOCK_DOLLY_ZOOM`, `WHIP_PAN_TRACK`, `STATIC_DEAD_HOLD_BEAT`.
- **Zero consecutive duplicate `angle_type` or `shot_size` (except `MAP`/`CARD`).**
- **Max `25%` share per angle when `N >= 6`.**
