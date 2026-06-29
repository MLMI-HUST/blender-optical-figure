# GOTCHAS — Blender 5.1 + blender-MCP traps (read before coding)

These cost real time the first time. Each has a tested fix.

## Rendering / MCP
- **MCP `execute_blender_code` times out on heavy renders.** A Cycles render (or EEVEE >~150 samples /
  >~1700 px) blocks Blender's main thread past the MCP timeout → "No data received". The scene is usually
  fine; the call just timed out.
  - Fix: preview via MCP at **≤96–150 samples, ≤1700 px**. For the FINAL high-res, render **headless** with
    `scripts/headless_render.py` and set `BLENDER_EXE` to the local Blender executable. No timeout.
- **Compositor Glare blows the whole frame WHITE** (both `BLOOM` and `FOG_GLOW`) in 5.1.
  - Fix: don't use it. Get beam glow from the emissive **core + transparent halo** cones (`ok.beam` does this).
- **No FFMPEG** in this build → `image_settings.file_format` has no `FFMPEG`. To make a video: render a PNG
  sequence, then assemble with the `imageio-ffmpeg` bundled binary
  (`python -c "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())"`). Pillow won't pip-build on Py3.15.

## Engine / color
- **Engine enum is `BLENDER_EEVEE`** (this *is* EEVEE Next in 5.x). `BLENDER_EEVEE_NEXT` is NOT valid.
- **View transform**: `Standard` = vivid saturated beams (best for S1/S2 schematic/illustration);
  `AgX`/`Filmic` = graceful highlights but desaturated beams (use for S3 realism, and boost emission).
- For glass/chrome in EEVEE you must enable **raytracing** (`scene.eevee.use_raytracing=True`) and
  transmission shows via raytraced refraction.

## Asset library
- **Pack components have origins FAR from their geometry** (mesh offset in local space). If you rotate
  about the origin the geometry flies off-screen (X=14, Y=−12…). 
  - Fix: `ok.append_component` already runs `origin_set(BOUNDS)` after appending — always use it. If you
    append manually, recenter the origin yourself before placing.
- **Orientation convention**: pack optical-axis = local **+Y**, up = **+Z**, front faces along Y. So:
  horizontal-beam optics → rotate **+90° about Z**; objective pointing down → **−90° about X**;
  45° fold plate whose thin axis is Z (e.g. `ok.dichroic`) → **45° about Y**; a fold plate whose normal is +Y
  (pack `Mirror`, `SLM`) → needs **(90°,45°,0)** to fold +X→−Z.
- **`scale=1` for every pack part** (1 BU = 62.5 mm, 0.4 BU = 1"). Per-part fudge factors = wrong proportions.
- Pack file is **Cycles + Filmic** natively; its materials are simple Principled (lens IOR 1.5, prism 1.53,
  mirror Metallic1/Rough0, beam Emission ~15, glowing text ~10).

## THE definitive beam technique for flat-illustration style (learned the hard way)
> **Now a SAVED, tested helper** — don't re-derive it inline. `assets/replica_helpers.py` provides
> `ribbon_mat / spot_mat / ribbon(p1,p2,w1,w2) / beam(...) / combined_beam(...) /
> spot(center,r) / focus_cone(nose,sample,w_back) / combined_focus_cone(...)`,
> reconstructed byte-for-byte from the verified V6 replica. Use these for any flat 2.5-D illustration.

3D cones (even with facing-fade + halo shells) ALWAYS read as "plastic objects" — their silhouette is a hard
geometric boundary. The reference-style "airbrushed light" look needs **flat gradient RIBBONS**:
- Build each beam segment as a camera-facing flat QUAD (mesh.from_pydata + UV layer), wedge-shaped
  (half-width w1 at start, w2 at end). Make the GEOMETRIC width ~2x the intended visible width.
- Material: UV.V → |v-0.5|*2 → ColorRamp (EASE, white@0 → black@~0.9) → Mix(Transparent, Emission).
  Brightness falls off smoothly to ZERO before the geometry edge → **no visible outline at all**.
- Two layers per beam: tight bright core ribbon (edge≈0.55, strength~3) + wide soft glow ribbon
  (edge≈0.95, strength~1.4), offset slightly in view-depth (e.g. y=-0.08 / -0.05).
- Interaction/coupling spots = small quads with RADIAL gradient (UV distance from center → same ramp):
  laser port, lens crossing, SLM impact, dichroic pass/impact, sample focus. These sell the coupling.
- Labels: use a flat EMISSION dark material (lighting-independent) — Principled dark text renders
  inconsistently (white-ish) depending on local lighting.
- Works only for near-frontal cameras (ribbons face the view); for 3/4 cameras use the 3-layer cone method.

## Render-style discipline (don't overcook it)
- **Do NOT overexpose.** Keep beam `Emission Strength` and World strength restrained — core ribbon ≈3,
  glow ribbon ≈1.3, coupling spot ≈4–5, World ≈0.5. Overdriven emission (or any compositor Glare) blows the
  frame toward white and kills the colors. If it looks washed out, lower strength / exposure before anything else.
- **Express coupling with ribbon + soft spot, never hard primitives.** Beams are flat fade-to-zero `ribbon`s;
  interfaces are soft radial `spot`s. No hard-edged triangles, no fat opaque cylinders — those read as plastic.
- **Every interaction point gets a soft `coupling_port` spot — but the spot does NOT replace the real surface.**
  The device's actual surface (lens aperture, `slm_active_face`, `dichroic_plate`, `objective` nose,
  `sample_slide`, detector window) must be present; the spot only marks where the light couples to it.
- **Define anchors FIRST, then draw beams to them — never pull beam lines by eye.** Set the anchor (x,z) from
  the appended parts' surfaces, then connect anchor→anchor. Eyeballed lines drift off the apertures and read as
  decorative. (See `COUPLING.md` for the anchor catalog + build order.)

## Beam glow & beam↔component COUPLING (recurring user pain — get this right)
- **Compositor Glare is UNUSABLE here**: even via `scene.compositing_node_group` with Type='Fog Glow'
  (note: enum values are DISPLAY names — 'Fog Glow'/'Bloom', not 'FOG_GLOW'), Threshold 1.0, low Strength,
  wired to the Glare 'Image' output, the whole frame still renders PURE WHITE (the scene-comp group input
  is not the render image in this build). Do NOT spend time on it.
- **Fake bloom with GEOMETRY (reliable)**: per beam, stack 3 coaxial open cones — core (bright, facing-fade
  edge≈0.6), inner glow (×1.7 radius, strength≈1.6, edge≈0.4), outer glow (×2.8 radius, strength≈0.7,
  edge≈0.22). Open cones (`end_fill_type='NOTHING'` — NOT 'NOFILL') so caps don't bulge into bright balloons.
- **COUPLING is non-negotiable**: beams must live ON the components' optical plane (y≈0), not float on a
  separate front plane — they have to pass THROUGH the lens/dichroic glass and INTO the objective barrel.
  Endpoints must land exactly on each element (port→lens center→SLM face→dichroic center→objective→sample),
  and the beam should pinch/expand AS the lens dictates. Add small bright emissive "interaction spots" at
  each interface (lens flare, SLM reflection, dichroic transmit dot, sample focus, red impact-on-dichroic) —
  these sell the coupling and the luminosity far more than raw beam brightness.
- Volumetric beams (Principled Volume) look hazy/dim in this clean illustration style — geometry halos beat them.

## Component placement & orientation traps (from the SHG / interferometer build)
> **Auto-catch all of these:** run `replica_helpers.validate_optical_scene()` before the final render — it
> reports EMISSION-CLIP (white-washed glow), FLAT-FILTER (plate lying flat), and FLOAT-BEAM (beam end off any
> device). Built after these bugs kept recurring; treats a Principled with default Emission-Strength=1 + black
> colour as NON-emitting (don't regress that — it's why glass cubes/detectors aren't mistaken for beams).
>
> **Reading the warnings (two are interpretable):** EMISSION-CLIP enforces `secondary_channel × strength ≲ 1`
> — if it fires on a beam, the colour is too un-saturated (use a proper line colour, 532 green ≈ `(0.05,1,0)`,
> NOT `(0.55,1,0.1)`). FLOAT-BEAM also fires for a beam that *intentionally* exits to free space (the last beam
> leaving the final element / through scattering media off-frame) — review and ignore those. FLAT-FILTER and a
> real beam-gap FLOAT-BEAM are always worth fixing.

- **A beam must EMERGE from the source aperture — no floating gap.** Start the beam a hair INSIDE the
  laser/source body so its end-cap is hidden and the light visibly comes out of the device. Query the source's
  world bbox to find the front face (`max X` etc.); don't eyeball a start point in front of it. (User flag:
  "光线不合理" — a red beam started ~1 unit in front of the laser, floating.)
- **Transmissive optics (filter / polarizer / waveplate) STAND UPRIGHT across the beam — they do NOT lie flat
  on the table.** A disc made from a cylinder has its axis (normal) along +Z by default = lying flat; rotate
  90° so the normal lies ALONG the beam axis and light passes through the FACE. Use
  `replica_helpers.filter_disc(beam_axis='X'|'Y'|'Z')` (it sets the right rotation). (User flag: "偏振片…不是
  平放在台子上，而是让光穿过".)
- **Radian/degree DOUBLE-conversion (this caused the flat-polarizer bug).** `rh.box/cyl/cone` take rotation in
  **DEGREES** and convert internally (`_rot` applies `radians()`). Passing an already-radian value
  (`math.radians(90)`) gets `radians()` applied AGAIN → 90 becomes ~1.57° → the part lies nearly flat. **Always
  pass DEGREES to the rh helpers.** (`ok.append_component(rotation_deg=…)` is also degrees.)
- **Emission strength clips hue to WHITE** (recurring — also bit the green crystal here): a glowing
  crystal/sample at strength ×10 pushes every RGB channel ≥1 → renders white, not coloured. Keep
  `secondary_channel × strength ≲ 0.7`. A green SHG crystal wants `(0.06,1.0,0.10)` at strength ~2.5 — NOT
  strength 10. `rh.nonlinear_crystal()` defaults to a safe glow.

## Beam PHYSICS that users actually notice (cost real rework in V6)
- **Straight-line propagation — the zigzag trap.** Free-space beams travel in straight lines, so every
  segment's *axis* must be a straight line (constant height between folds). When the laser/lens/SLM origins
  sit at slightly different heights and you route the beam origin→lens-center→next-center, the axis **slopes
  and zigzags** — the user immediately calls it out ("不是直线"). Fix: pin the axis to ONE constant z (or one
  straight line between two real folds) and vary ONLY the ribbon WIDTH (w1→w2) to show a lens converging the
  beam — keep `ribbon(p1,p2,...)` endpoints collinear.
- **Combined beams CONVERGE, they don't fan out.** Two beams leaving a dichroic on the same axis (red reflected
  + green transmitted) are superposed: overlay both colors on one straight axis with a hair of Y-offset
  (z-fight) → reads as one combined orange beam, which then **focuses** through the objective. Drawing it
  diverging past the dichroic is wrong ("要聚焦，不是发散").
- Helper default: use `combined_beam()` for the shared straight segment and `combined_focus_cone()` for
  the shared objective focus; do not hand-place duplicate ribbons unless matching an existing reference exactly.
- **Natural focus = converging fade-ribbons + soft spot.** A hard-edged triangle capped by a hard bright dot
  reads as "特别不自然". Use `focus_cone(nose, sample, w_back, rgb)`: smooth fade-to-zero converging core+glow
  ribbons from the wide back aperture to a near-point at the sample, plus a soft radial `spot_mat` glow
  (a near-white tint of the beam color) at the focal point.

## Making beams look like LIGHT (not plastic)
- **The good recipe** (verified): emission cone with a **facing-fade**: LayerWeight.Facing → ColorRamp
  (white@0 → black@~0.85) → MixShader Fac, Transparent on slot 1, Emission on slot 2 → bright core,
  soft fading silhouette. PLUS an outer **halo shell** (same path, radius ×1.7, strength ~1, edge ~0.45)
  to fake bloom spill (compositor glare is unusable in 5.1). Flatten beams (scale Y ~0.45) for the fan look.
- **ALWAYS link MixShader output → Material Output.Surface** — forgetting it renders the material BLACK
  (links silently "work", nothing errors).
- **Emission strength clips hue toward the secondary channel**: (0.32,1,0)×3.2 → R=1.02 clips → YELLOW
  beam instead of green. Keep `secondary_channel × strength ≲ 0.7` for saturated hue; get extra brightness
  from the halo shell, not from strength.
- Hide beam end-caps inside the emitting hardware (exposed alpha-blended caps render swirl artifacts).

## Helper-function unit traps
- **box-helper halving bug**: `primitive_cube_add(size=1)` + `obj.scale = dims/2` yields HALF the intended
  dimensions (a size-1 cube already has half-extent 0.5). Cylinders/cones take radius/depth natively, so a
  scene mixing both renders with wildly wrong proportions (boxes half-size vs full-size cylinders) — this
  produced a "panel smaller than its components" render before being caught by querying world bounding boxes.
  - Fix: use `primitive_cube_add(size=2)` with `scale=dims/2` (replica_helpers does this), or scale=dims with size=1.
  - `assets/optics_kit.py`'s internal `_box` retains the legacy halving and its builders were visually tuned
    around it — do NOT mix exact-dims assumptions with optics_kit box dims.
- **Debug proportions with data, not eyes**: when a render's scale looks impossible, print world bounding
  boxes (`obj.matrix_world @ Vector(corner)`) of a few key objects — it localizes the bug in one shot.
- **Translucent beam end-caps render as swirl/ring artifacts** when exposed (alpha-blended cone caps).
  Hide beam starts INSIDE the emitting component's body.

## Importing optics_kit
- **Stale module cache**: if `optics_kit` was already imported earlier in the Blender session from a different
  path (e.g. a Desktop copy), a plain `import optics_kit` returns the OLD cached module and `importlib.reload`
  reloads it from the OLD file — so `detect_asset_library` / `style_preset` appear "missing".
  - Fix (always do this): `sys.modules.pop('optics_kit', None)` then `sys.path.insert(0, <skill>/assets)` then
    `import optics_kit as ok`. Guarantees THIS skill's version loads. (Found during the P3 regression test.)

## Geometry / API
- **Slotted Actions**: `action.fcurves` is gone in 5.1. For baked per-frame motion, just don't set
  interpolation (integer-frame renders don't care), or walk `action.layers[].strips[].channelbag(slot).fcurves`.
- **`scene.node_tree` / `scene.use_nodes` removed** for the compositor → use `scene.compositing_node_group`.
  The **Glare node's params are INPUT SOCKETS** (Type/Threshold/Size/Strength), not properties. (And it
  blows white anyway — see above.)
- `obj.dimensions` reads stale right after setting `scale` (depsgraph not updated) — don't trust it in the
  same call; `bpy.context.view_layer.update()` or just render to verify.
- `Material.use_nodes` / `World.use_nodes` emit a deprecation warning (fine in 5.1).

## Process discipline (the meta-gotcha)
- **Never trust geometry blindly. Render and visually compare to the reference at every step.** Most wasted
  effort came from building a chunk and assuming it looked right. One preview render catches it instantly.
- **Wrong composition > wrong details.** Confirm mode/style/layout with the user EARLY (AskUserQuestion)
  before sinking time into shapes — a 3/4 product shot vs a flat schematic is a total rebuild.
- **Generic library parts ≠ a stylized reference's specific shapes.** If the reference is a particular
  illustration, asset-library-first still applies, but match its STYLE (chrome/translucent beams/white field)
  via the right `style_preset`, and only custom-build the shapes the library truly lacks (and log them).

## 2026-06-15 — DHM + THz-TDS spec→figure runs (multi-arm, false-color, dark-studio)
Lessons from building two labelled multi-arm systems from JSON specs (`scripts/make_dhm.py` +
`scripts/render_dhm.py`; `scripts/make_thz_tds.py` + `scripts/render_thz_tds.py`).

- **Saturated-colour beams need LOW `ok.beam` strength.** Emission renders as `colour × strength`, and under
  the `Standard` view ANY channel × strength > 1 clips → the hue washes toward the secondary channel. Red
  `(1.0,0.34,0.09)` @ 2.6 (`render_thz_tds.py` ORANGE) and cyan `(0.2,0.4,1.0)` @ 2.3 stay TRUE; the same red
  at strength 9 (0.34×9≈3 ⇒ green channel rises) renders YELLOW, not red. The in-Blender EMISSION-CLIP rule
  (`replica_helpers.validate_optical_scene`, `secondary × strength > 1`) correctly flags exactly this — **lower
  the strength, don't silence the warning.** Get extra brightness from the halo, never from strength.
- **Invisible light MUST be false-colored.** NIR ≥ 700 nm (e.g. 800 nm Ti:Sapph) and THz/far-IR have no real
  colour, so label the wavelength as a `"false-color:..."` string (`make_thz_tds.py` uses
  `"false-color:800"` → orange, `"false-color:THz"` → blue). The offline validator's IR-FALSECOLOR check fires
  on a bare `wavelength ≥ 700` int; `build_from_spec.py` maps a false-color string → a sensible linear colour
  ("800"/"ir"/"nir" → orange, "thz" → blue). Don't draw an 800 nm beam deep red as if it were visible.
- **Decorative faces must be built THIN along the VIEW axis so they face the camera.** Grating rainbow stripes,
  the sample dot-grid, and SLM pixels are flat detail — in the 3/4 view a plate thin along the beam axis but
  tall in Y shows edge-on (a sliver) and the detail vanishes. Build them thin along the axis the camera looks
  down (`render_dhm.py` `rainbow_grating`/`grid_sample` use `T≈0.14–0.16` along Y so the coloured face turns
  toward the camera). Orient the decorative face to the view, not to the optical normal.
- **Floor tone vs label readability.** White on-floor emission labels (`rh.emis("LabelW",(1,1,1),2.4)`) wash
  out on a bright floor — the early DHM floor `(0.80,0.81,0.85)` swallowed them. The publication look uses a
  darker studio floor ~`(0.46,0.47,0.52)` (`render_thz_tds.py`): colour beams pop against it and white labels
  read cleanly. Darken the floor before fighting the labels.
- **Compute mirror normals as `normalize(out_dir − in_dir)` in the spec author.** `make_thz_tds.py` derives
  every `mirror_surface` normal automatically from the beams that touch it (manual override only for BS/PBS
  coatings). This keeps the validator's REFLECT-ANGLE (law-of-reflection) check green even after you nudge
  components — the normal is regenerated from the actual fold geometry instead of being eyeballed and going
  stale.
- **A decorative emissive bar gets mis-classified as a BEAM by the live validator.** `is_beam` in
  `replica_helpers.validate_optical_scene` treats any pure-emission elongated mesh as a beam, so a thin glowing
  group/dashed-box frame triggers a spurious FLOAT-BEAM. Make such non-optical framing MATTE (non-emissive):
  `render_thz_tds.py` `group_frame` uses a plain Principled `(0.62,0.62,0.68)` matte mat specifically "not
  emissive: avoids beam mis-classify". Reserve emission for actual light.

See `IMAGE_TO_FIGURE.md` for the full image→spec→figure pipeline these runs exercised.
