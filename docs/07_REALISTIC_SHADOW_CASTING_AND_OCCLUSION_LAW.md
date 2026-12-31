# REALISTIC SHADOW CASTING & LIGHT-OCCLUSION LAW (v16.2)

> **PERMANENT NON-NEGOTIABLE LAW:** Whenever **ANY** subject, character, hand, pillar, prop, crown, or card sits **between ANY light source and a surface or camera**, it **MUST** cast a physically accurate shadow — **NEVER** a floating unshadowed cutout and **NEVER** a dumb flat `#000000` shifted grey oval!

Implement via **`tools/realistic_shadow_caster_v16.py`** (`numpy` + `opencv-python` only).

---

## 1. The 5 Laws of Physically Accurate Shadows
1. **Perspective-Exact Projection Away From the Light (`SceneLight`)**
   - **Point / Spot Light** (bulb, candle, brazier, window lightning origin, searchlight): rays fan **radially outward** with magnification `M = (wall_z - light_z) / (occluder_z - light_z)` (`cast_point_light_wall_shadow()`). Closer light → larger, dramatic looming shadow!
   - **Directional Light** (sun, moon, overcast sky): parallel projection skewed cleanly across the ground plane anchored rigidly at the feet (`cast_floor_shadow_pcss()`).
2. **PCSS Distance-Dependent Softness (Umbra + Penumbra)**
   - **Razor-sharp (`sigma = 1.2–2.5 px`, high opacity)** right where the object touches the surface (`cast_contact_ao()`).
   - **Progressively blurred & fainter** as the shadow stretches away (`s_near → s_mid → s_far`), scaled by **`source_radius_px`** (`bare bulb / lightning bolt = 8–18 px crisp shadow`; `overcast window / bounce = 45–90 px wide soft shadow`).
3. **Ambient Fill-Colored Shadows in Linear Space (NO Pure `#000000` Slop!)**
   - Multiply in **gamma-2.2 linear light** preserving real stone/wood/concrete grain right through the shadow!
   - Tint shadows by the scene's ambient fill (`fill_tint_rgb`: e.g., **cool slate-blue** under warm fire/sun; **deep indigo** under blue storm moonlight/lightning).
4. **True Volumetric Light-Shaft Occlusion (`carve_volumetric_shadow_lanes()`)**
   - Ray-march the occluder alpha radially away from the volumetric light origin so every character, arm, doorway, or pillar **literally carves crisp dark crepuscular shadow lanes straight through godrays, mist, blue storm shafts, or red moon haze!**
5. **100% Dynamic Multi-Light Reactivity (`apply_multi_light_shadows()`)**
   - Multiple lights cast **independent simultaneous shadows** weighted by each light's relative brightness (`w_share = intensity / total_intensity`).
   - **Flickering bulb / brazier / lightning bolt:** when `intensity → 0`, its cast shadow **vanishes instantaneously in exact lockstep** — paired with `apply_directional_reactive_light()` flashing the same side of the character/object!

---

## 2. Exact Per-Scenario Checklist
| Light Scenario | Light Config | Required Shadow Stack |
|---|---|---|
| Sun / Moon Courtyard (`S_FAREWELL_A`) | `directional`, `source_radius=35–60 px` | `cast_contact_ao` + `cast_floor_shadow_pcss` + `carve_volumetric_shadow_lanes` |
| Bare Bulb / Brazier Interior | `point`, `source_radius=18–32 px`, flicker `L(t)` | `cast_point_light_wall_shadow` + `apply_directional_reactive_light` (same side!) |
| Thunderstorm Window Lightning | `point`, `source_radius=10–16 px`, double-spike `compute_lightning_storm_profile(t)` | Sudden sharp blue-tinted shadow snapping opposite window + blue-white face flash! |
| Subject Blocking Godray Beam | `spot`/`directional` volumetric origin | `carve_volumetric_shadow_lanes()` carving dark shadow beams BEHIND subject! |
| Dual Cross-Lit Scene (Fire + Storm) | `2 × SceneLight` in `apply_multi_light_shadows()` | TWO opposing independent shadows reacting separately! |

## 3. Mandatory Verification
- Run `python3 tools/realistic_shadow_caster_v16.py --self-test` (`5/5` physics assertions PASS!).
- Render & visually inspect contact shadow seams (`no floating feet!`), shadow direction (`strictly opposite light!`), texture retention (`no dead black blobs!`), and carved volumetric lanes before final encoding!
