---
name: blender-optical-figure
description: Build a high-quality 3D optical-path / lab-setup figure in Blender (via the blender MCP) from a reference image or a textual description — faithfully reproducing layout, proportions and beam path, rendered in a chosen style, with optical-physics and fidelity self-checks. Use when the user wants to draw, create, or replicate an optical-path diagram, optical setup, beam-path figure, laser/microscopy/interferometer/pump-probe schematic, or photonic-chip setup in Blender, or to reproduce a reference optics figure. Requires the `blender` MCP server.
owner: ZenghaoL
status: stable
version: 1.0.0
---

# Blender Optical-Path Figure

Produce a 3D optical-setup figure in Blender that is **optically correct** and (when given a reference)
**a faithful replica** of it. Bundled `assets/optics_kit.py` does the heavy lifting; the `references/`
encode the physics, the build procedure, the render styles, and the hard-won pitfalls.

## THREE NON-NEGOTIABLE PRINCIPLES (read first)

1. **Asset-library-FIRST — do NOT hand-model.**
   Before building anything, detect the optical-components asset library. **The default library is
   `assets/Optical_components_pack_V1.blend`** (or any `.blend` the user points to). For every element, if a
   matching component exists in the library, you **must** use it (`ok.append_component`, **scaling allowed**,
   origin auto-recentered). V1 main devices that MUST be reused: `Laser source`, `Biconvex spherical lens`,
   `Spatial light modulator`, `Photodetector`, `Objective lens` (and `Planar lens`/`Mirror`/`Prism` as
   approximate bases). Only fall back to custom geometry when V1 genuinely lacks that element — and when you
   do, **log it explicitly** ("⚠ custom-built X: not in library") and build it with the unified `rh.AUX` scale
   so it stays proportional. Check coverage with `ok.list_pack()` and `references/COMPONENT_MAP.md`.

2. **Optical physics must be rigorous.**
   Honor `references/OPTICS_REFERENCE.md` for every beam and material: dichroic transmit-vs-reflect is fixed by
   the geometry (transmit = straight-through, reflect = 90° fold); objective cone half-angle = `asin(NA/n)`
   EXACT; lenses show collimation/waist correctly; grating couplers use realistic tilt; invisible IR (≥700 nm)
   is drawn FALSE-COLOR and captioned; materials use real indices (N-BK7 1.52, Si 3.47@1550, SiO₂ 1.44, Au,
   protected silver). Run the §5 checklist before delivering.

3. **Beams must COUPLE to real device surfaces — never float in front of them.**
   Light enters and leaves actual surfaces. **Every beam segment must start AND end on a named optical anchor**
   (`laser_exit`, `lens_entry_surface`, `lens_exit_surface`, `SLM_active_face`, `dichroic_coating_plane`,
   `objective_entrance_pupil`, `objective_exit_pupil`/`objective_nose`, `sample_plane`, `detector_input_port`)
   — write a one-line comment per beam naming its two anchors. Folds happen **on a surface** (SLM active face,
   dichroic coating plane, mirror), not in mid-air. If the library lacks a surface, draw the small coupling
   helper for it (`slm_active_face`, `dichroic_plate`, `objective_pupil_markers`, `sample_slide`,
   `coupling_port`) — these mark/where coupling happens but **never replace** the device. Decorative
   "beam-near-the-part" lines are a hard FAIL. Full anchor catalog, the coupling checklist, and a worked
   example are in **`references/COUPLING.md`** — run that checklist before delivering.

## Reproducing a reference image → the gated methodology

For any real reference image (especially complex, labelled diagrams), follow **`references/IMAGE_TO_FIGURE.md`** —
the 6-stage gated loop:
**Observe (write an Observation Sheet) → Spec → Gate-1 offline-validate → Build + Gate-2 in-Blender validate →
Gate-3 compare-to-reference → Gate-4 style sweep → Deliver + regression**, with three HUMAN CHECKPOINTS (confirm
topology BEFORE building; lock the style; accept the deliverable). Stage 0 copies
`references/OBSERVATION_SHEET_TEMPLATE.md`; the semantic spec → validate → build toolchain is
`references/SCENE_SCHEMA.md` + `references/ASSET_REGISTRY.md` + `scripts/validate_optical_scene.py` +
`scripts/build_from_spec.py` (see `scripts/PIPELINE.md`). This formalizes — and supersedes — the looser "device
mapping table" in step 0 below.

## Quick start

```python
import sys
sys.modules.pop('optics_kit', None)             # drop any stale cached copy from another path
sys.path.insert(0, r"<this-skill>/assets")      # ensure THIS skill's assets win the import
import optics_kit as ok
ok.detect_asset_library()      # confirms the .blend pack + prints available components
ok.list_pack()                 # what you MUST reuse (don't hand-model these)
```
Then follow the workflow below. **Always render and visually compare to the reference — never trust geometry blindly.**

## Correct generation order (anchors-FIRST — do NOT pull beams by eye)

This is the mandatory build sequence. Each step depends on the previous; never draw a beam before its anchors exist.

0. **Build the DEVICE MAPPING TABLE first** (especially when learning/replicating a reference `.blend` or a
   named real setup). For every element record: `object/element → semantic role → build source (V1 asset or
   custom helper) → its optical anchors`. Do NOT start modelling until this table exists. For the
   **ARPL / micro-PL / micro-cavity / coherence** family the table is already done — see
   `references/EXAMPLE_MAPPINGS.md` (real object names → roles → anchors + a minimal worked example).
1. **Choose the library — default `assets/Optical_components_pack_V1.blend`** (or the user's `.blend`).
2. **Append & scale the main devices** from the library (laser, lens, SLM, objective, detector, …),
   recenter origins. Set the unified self-draw scale once: `rh.AUX = <factor>`.
3. **Define optical anchors** from each appended part's REAL surfaces — the (x,z) of `laser_exit`,
   `lens_entry/exit_surface`, `SLM_active_face`, `dichroic_coating_plane`, `objective_entrance_pupil`,
   `objective_nose`, `sample_plane`, `detector_input_port` (catalog in `references/COUPLING.md`).
4. **Fill missing coupling surfaces** the library lacks, with the small helpers (`slm_active_face`,
   `dichroic_plate`, `objective_pupil_markers`, `sample_slide`) — flag each as ⚠ custom.
5. **Draw beams ONLY between anchors** — every segment named `anchor → anchor`; no free-floating endpoints.
6. **Check lens width relations** — beam widens into the focus lens, widest near it, narrows after toward the
   SLM; the axis stays straight (only width changes).
7. **Check reflect/transmit/focus relations** — beam folds ON the `SLM_active_face`; red+green meet ON the
   `dichroic_coating_plane`; combined beam enters the `objective_entrance_pupil`, exits the `objective_nose`,
   converges to `sample_plane`; probe ends at `detector_input_port`. (Full list: `references/COUPLING.md` §2.)
8. **Then** add coupling spots, labels, legend, and any local inset (chip, etc.).
9. **Self-check before rendering** — run `rh.validate_optical_scene()`. It auto-flags the recurring bugs:
   **EMISSION-CLIP** (a coloured glow whose strength clips it to white), **FLAT-FILTER** (a filter/polarizer/
   waveplate lying flat instead of standing across the beam), and **FLOAT-BEAM** (a beam end not on any
   device). Fix everything it reports, then do the final render.

## Workflow (details in `references/WORKFLOW.md`)

1. **Connect** — verify the `blender` MCP (`get_scene_info`). If down, ask the user to connect it.
2. **Intent & style** — use AskUserQuestion to lock: mode (A replicate a reference / B design from a spec / A+B),
   style (S1 flat-schematic / S2 bright-chrome-illustration / S3 realistic-3-4-product — see `references/STYLES.md`),
   output (resolution, want `.blend`?, want animation?).
3. **Detect library** — `ok.detect_asset_library()`; map every needed element → library asset via
   `references/COMPONENT_MAP.md`. Note any element with no asset (custom fallback, flag it).
4. **Parse reference** (mode A) — record each element's normalized position, relative size, orientation,
   the beam paths (wavelength/endpoints/folds), labels, background, and overall style.
5. **Scale & layout** — ONE physical scale (1 BU = 62.5 mm ⇒ 0.4 BU = 1" optic), **`scale=1` everywhere,
   never per-part fudge** (that is the #1 cause of wrong proportions). Build the placement table.
6. **Scene setup** — `ok.style_preset("S1"|"S2"|"S3")` sets engine/world/lights/camera/view-transform.
7. **Build** — append library hardware (step 1); draw beams with `ok.beam` / `ok.objective_focus_cone(NA=…)`
   for 3/4 views, or `replica_helpers` ribbons for a flat replica. Beam physics that users notice:
   **straight-line axis** (collinear; vary only width through a lens — no zigzag), **combined beams CONVERGE**
   (superposed colors after a dichroic focus, not fan out), **natural focus** (fade-ribbon cone + soft spot,
   not a hard triangle+dot). For flat replicas, use `replica_helpers.combined_beam()` and
   `replica_helpers.combined_focus_cone()` instead of manually offsetting duplicate ribbons. Add
   `ok.photonic_chip_inset`, labels, legend.
8. **Iterate** — render a low-sample preview, **compare side-by-side to the reference**, list deltas, fix, repeat.
9. **Self-check** — run the proportion checklist + the optics checklist (`references/OPTICS_REFERENCE.md` §5).
10. **Deliver** — MCP preview render; high-res via `scripts/headless_render.py` (MCP times out on heavy renders);
    save `.blend`; add mandatory false-color / scale captions.

⚠ **Before coding anything, skim `references/GOTCHAS.md`** — it lists the Blender-5.1 + MCP traps
(render timeout, Glare blow-out, asset origins, engine enum, etc.) that will otherwise bite you.

## References (load on demand)
- `references/IMAGE_TO_FIGURE.md` — **THE methodology for turning a reference image into a figure: the 6-stage gated loop + 3 human checkpoints. Start here for any reference replication.**
- `references/OBSERVATION_SHEET_TEMPLATE.md` — fill-in Stage-0 template (OS-0..OS-7); copy it per figure before authoring a spec.
- `references/SCENE_SCHEMA.md` — the Component/Anchor/BeamSegment/OpticalPath spec model + the 8 hard validation rules.
- `references/ASSET_REGISTRY.md` — V1 part roles/anchors/scale + the must-self-draw list.
- `scripts/validate_optical_scene.py` — OFFLINE structural+geometric spec validator (8 rules; has a self-test). `scripts/build_from_spec.py` — spec → Blender scene + in-Blender validate + render. See `scripts/PIPELINE.md`.
- `references/TEMPLATES.md` — **ready-to-build recipes for common setups (Michelson ✓verified, Mach-Zehnder, 4f) + pointers to the delivered complex .blends; every recipe ends with `validate_optical_scene()`.**
- `references/EXAMPLE_MAPPINGS.md` — **ARPL & coherence reference scenes: real object → semantic role → V1/custom source → optical anchors, the two physical chains, and a minimal semantics→anchors→beams example.**
- `references/COUPLING.md` — **device↔beam anchor catalog, the coupling checklist, and a worked pump-probe example (HARD rules).**
- `references/WORKFLOW.md` — the full step-by-step build SOP.
- `references/OPTICS_REFERENCE.md` — physics rules, wavelength→sRGB, material indices, standard layouts, **checklist**.
- `references/STYLES.md` — the 3 render-style presets (exact engine/world/light/camera/beam settings).
- `references/COMPONENT_MAP.md` — element → library asset (or flagged custom) + orientation convention.
- `references/GOTCHAS.md` — Blender 5.1 + blender-MCP pitfalls and fixes.
- `references/TOOLKIT.md` — **which module / which beam convention / which coordinate system to use (the consolidation map): `optics_kit` vs `replica_helpers` roles, ribbon-vs-cone beam rule, and what NOT to merge.**
- `assets/optics_kit.py` — the component/material/beam/studio/render library (see its docstring).
- `assets/replica_helpers.py` — the **proven flat-illustration toolkit** (frontal panel rig + the
  airbrush-RIBBON beams `ribbon/beam/spot/focus_cone`, plus `combined_beam/combined_focus_cone`
  for coaxial red+green paths, reconstructed from the verified V6 1:1 replica). Use it, alongside
  `optics_kit.append_component` for the hardware, whenever the target is a flat 2.5-D schematic replica.
- `scripts/headless_render.py` — high-res render outside the MCP (no timeout).
- `scripts/inspect_blend.py` — dump objects/materials/lights/camera of any `.blend`.
