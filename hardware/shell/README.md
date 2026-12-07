# Body shell (`R01-D`)

The torso's removable outer cosmetic panels.

**Current design (locked 2026-12-05):** The legacy marengo rev A sternum-split shell (`J:\code\marengo\cad\shell\`, `X = ±113 mm` 2020-extrusion frame, `shell white` band) is **superseded**. The Stage 1 torso uses **4 thin (`2.5–3 mm`) seamless removable `R01-D` cosmetic panels** wrapping the Open Hybrid Inner Skeleton at **`X = ±108 mm`**:

- **Full architecture, packaging gates, and visual North Star:** [hardware/torso/README.md](../torso/README.md)
- **Single source of truth for dimensions & Bambu P2S envelopes:** [cad/scripts/torso/dims.py](../../cad/scripts/torso/dims.py)

## 4-panel + 2-collar split (Bambu P2S `256 mm³` single-piece fit)

| Panel | Envelope (`X × Y × Z`, mm) | Key features |
| --- | --- | --- |
| `shell_chest_front` | `242 × 245 × 108` | Seamless matte titan-gray chest (`Y = 250..495`, zero center sternum seam); inner face `Z ≥ 84.0 mm` over Power Board B5 Mini-Fit Jr brake plugs; curved lower overhang hides heatsink intake. |
| `shell_chest_rear` | `242 × 245 × 102` | Seamless matte titan-gray upper back (`Y = 250..495`, zero center spine seam); paired shoulder-blade exhaust slots over the rear `2× HS50` plate (skeleton E-stop + Reset console rises cleanly above `Y = 495` at `Y = 495..545`). |
| `shell_pitch_collar` (L/R) | `166 × 166 × 30.5` | Modular flared socket collars (`X = ±121..±137.5`) seating on the circular armhole seam so chest shells print straight on the `256 mm` P2S bed. |
| `shell_waist_front` | `172 × 175 × 96` | Matte charcoal lower front panel (`Y = 115..290` center arch); 3 flush angled cooling slits per flank; nests cleanly under the chest overhang. |
| `shell_waist_rear` | `172 × 175 × 94` | Quick-remove matte charcoal rear service hatch (`Y = 115..290`); recessed clearance bezel for the skeleton-mounted `XT90S` 48 V bench-PSU inlet (`Y = 148–170 mm`). |

## Shoulder opening & clearance gates

- **Flared chest socket:** Flares smoothly from the `X = ±108.0 mm` structural side faces to `X = ±137.5 mm`, enclosing the fixed pitch cable cover (`X = 108.0..131.5 mm`, `r = 55.0..75.9 mm`).
- **Opening & running gap:** Minimum opening radius **`r = 79.5 mm` (`Ø159.0 mm`)** around the pitch axis (`Y = 424.86, Z = -0.014`), keeping **`2.5 mm` axial clearance** (`≥ 2.0 mm` axial and radial) to the rotating `Ø155.0 mm` Rev C pitch flange (`X = 140.0..142.2 mm`, including the `2.50 mm` `6061-T6` pitch-rotor spacer).
- **Inward roll clearance:** Lower waist skin (`X = ±86 mm` over `±75 mm` lower spine) preserves full `-11°` arm inward roll travel (`4.52 mm` nominal clearance at the `97.99 mm` Rev C + `2.5 mm` spacer stack). Re-verify against exported `Rev C` arm meshes before print release.

## Rules for every shell print file

- List every changed setting in the 3MF's `different_settings_to_system`, or Bambu Studio reloads the preset defaults on open (for example, infill drops to 15 %).
- Before shipping, scan each exported mesh for stray bodies, spikes, slivers, and thin walls, and generate an all-sides picture sheet that includes the bed side.
- Use tree supports. Use normal supports only where a face needs a flat slab.
