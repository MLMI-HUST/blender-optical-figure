# STYLES — render-style presets

Three presets. `ok.style_preset("S1"|"S2"|"S3")` applies the engine/view-transform/world/lights/camera;
the tables below are the exact recipes (so you can tune by hand). All assume the native scale (1 BU = 62.5 mm,
parts ~0.3–0.8 BU, footprint a few BU).

## S1 — flat schematic (matches the classic 小红书-style reference)
Clean, bright, evenly-lit illustration on a white panel with a lavender border. Vivid beams.

| | setting |
|---|---|
| Engine / samples | `BLENDER_EEVEE`, taa ≈ 64–128, raytracing on (glass) |
| View transform | **Standard** (vivid wavelength colors), look None |
| World | flat lavender `(0.80,0.78,0.93)` strength ≈ 0.5 |
| Backdrop | large WHITE rounded panel `(0.93,0.93,0.96)`, slight emission ≈0.3, behind everything; world lavender shows as the BORDER |
| Lights | 2–3 big soft AREA, even/low-contrast (key ~120 W size 5, fill ~70, back ~60) |
| Camera | near-frontal, slight elevation, lens 58–66 mm |
| Beams | translucent emissive (alpha ≈0.5) + halo; **bold/thick**; hourglass focus at lenses |

## S2 — bright chrome illustration (premium product-illustration look)
Reflective chrome/glass, translucent glowing beams, soft contact shadows. Looks like a polished render.

| | setting |
|---|---|
| Engine / samples | `BLENDER_EEVEE`, taa ≈ 64–128, **raytracing on** (chrome/glass reflections) |
| View transform | **Standard**, exposure ≈ −0.5 (so chrome doesn't blow out) |
| World | light grey-lavender `(0.80,0.79,0.90)` strength ≈ 0.45 (gives chrome tonal variation) |
| Backdrop / floor | white field panel `(0.95)` + **medium-grey floor `(0.42)`** so chrome reflects a darker zone and reads as 3-D |
| Lights | studio AREA rig: Key ~180 W size 6, Fill ~70 size 7, Back/rim ~110 size 6 |
| Camera | frontal or shallow 3/4, slight elevation, lens 58–70 mm |
| Beams | translucent emissive volumes (alpha ≈0.5–0.55), thick; red beam thickest |
| Materials | chrome (Metallic 1, Rough 0.10), glass (Transmission 1, IOR 1.5), dark anodized for SLM/detector bodies |

## S3 — realistic 3/4 product shot
Photoreal, depth-of-field, contact shadows, gentle highlights. Best when using detailed library hardware.

| | setting |
|---|---|
| Engine / samples | **Cycles** GPU (OPTIX), 256–512 via MCP / 1024+ headless, OptiX denoise |
| View transform | **AgX — Medium High Contrast** (fallback Filmic) |
| World | lavender vertical gradient (Texture-Coord Window → ColorRamp), strength ≈ 0.6 |
| Floor | large plane, lavender, roughness 0.85 → soft contact shadows |
| Lights | downscaled 3-point AREA (key ~0.9 BU/60 W, fill ~1.2 BU/22 W, rim ~0.5 BU/45 W, top ~0.7 BU/18 W) aimed at subject centroid |
| Camera | 70 mm, 3/4 view, 12–18° downward tilt, distance ~3–3.5 BU, subtle DoF f/5.6–f/8 focused on the fold |
| Beams | emissive core + transparent halo cones (no compositor glare — it blows white in 5.1) |

## Picking a style
- **Replicating a flat 2.5-D schematic reference** → S1 (then push toward S2 if the reference shows glossy chrome/glass).
- **Reference is a glossy chrome illustration** (e.g. the pump-probe figure) → S2.
- **User wants a realistic render / hero image** → S3.

## Cross-style rules
- **Beams are light, not plastic**: always translucent-emissive; thickness ≈ 10–20 % of the clear aperture so they
  read but still pass through optics. IR (≥700 nm) is FALSE-COLOR red — caption it.
- **No compositor Glare** (BLOOM/FOG_GLOW blow the frame white in 5.1) — rely on the halo cones.
- **Labels**: dark, camera-facing, low/no emission (so glow doesn't catch them).
- Render a low-sample preview first; only crank samples/resolution for the final (and do the final headless).
