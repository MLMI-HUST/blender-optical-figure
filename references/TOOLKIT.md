# TOOLKIT — which module, which convention, which beam (the consolidation map)

Two modules, two deliberate roles. They are **NOT merged** — each is the right tool for a different job, and
their low-level primitives differ on purpose (see the box note). This page is the single decision guide.

## The two modules
| Module | Role | Use it for |
|---|---|---|
| **`assets/optics_kit.py`** (`import optics_kit as ok`) | the **procedural 3D library + asset-pack integration** | `append_component` / `list_pack` / `detect_asset_library` (V1 hardware); `ok.beam` (3D cone+halo beam); `wavelength_to_rgb` (THE source of λ→colour); `glass_mat`/`metal_mat`; `style_preset`; `objective_focus_cone`; `photonic_chip_inset`; `legend`/`label`; the parametric builders (laser_head, lens, dichroic, slm, …) |
| **`assets/replica_helpers.py`** (`import replica_helpers as rh`) | **primitives + flat-illustration beams + example-derived 3D parts + the validator** | low-level `box`/`cyl`/`cone`/`mat`/`emis`; the frontal **ribbon** beams (`ribbon`/`beam`/`spot`/`focus_cone`/`combined_beam`); the 3D-table example helpers (`beam_splitter_cube`, `filter_disc`, `nonlinear_crystal`, `glass_cube`, `layered_sample_stack`, `spectrometer_slit/body`, `ccd_camera_body`, `objective_pupil_markers`, `optical_anchor_marker`); `scene_rig`; **`validate_optical_scene`** |

Typical build = **both**: `ok.append_component` for the real hardware + `rh.*` helpers for the parts V1 lacks +
beams (ribbon or cone, see below) + `rh.validate_optical_scene()` before rendering.

## Which BEAM convention (the one rule)
- **Flat 2.5-D schematic / illustration replica** (frontal camera, white panel) → **`rh` ribbons**:
  `rh.beam`/`ribbon` (+ `combined_beam` for coaxial colours, `focus_cone` for an objective focus, `spot` for
  coupling dots). Camera looks down −Y; beams live in the X–Z plane.
- **3/4 optical-table or realistic product shot** → **`ok.beam(p1,p2,λ)`** (3D emissive cone + halo). Works for
  any 3D path; this is what the ARPL/coherence/SHG/Michelson builds use. Get the colour from
  `ok.wavelength_to_rgb(nm)` (single source of truth) or pass an explicit linear rgb.
- Both styles produce scenes that `validate_optical_scene()` can check (it detects beams as pure-emission
  elongated meshes either way).

## Coordinate conventions (don't mix within one figure)
- **Frontal panel** (`rh` ribbon figures, `scene_rig`): X right, **Z up, Y = depth toward camera** (camera at −Y);
  components ~y=0, beams ~y=−0.04 in the X–Z plane. 1 BU ≈ 1/10 panel width.
- **3/4 table** (ARPL/coherence/SHG/Michelson; the example helpers): X right, **Y forward into the table, Z up**;
  optical plane z≈2, camera above looking down. The example helpers (`beam_splitter_cube`, `filter_disc`, …)
  assume this.

## Primitives & materials — what NOT to merge
- **`rh.box` (size=2 → exact dims) vs `optics_kit._box` (size=1 → HALF dims).** These intentionally differ
  (the legacy `_box` halving bug; `_box`'s builders were tuned around it). **Never assume one's dims in the
  other's code.** Prefer `rh.box`/`rh.cyl`/`rh.cone` for exact dimensions in new code.
- Materials: `rh.mat`/`rh.emis` (quick Principled / emission) and `ok.glass_mat`/`ok.metal_mat`/`ok._principled`
  both exist; either is fine, but a **mirror** is metal (Metallic≈1) and a **filter/waveplate** is a
  non-metal transmissive plate — the validator's FLAT-FILTER check relies on that distinction.
- **λ→colour lives in one place: `ok.wavelength_to_rgb(nm)`.** Don't re-derive colours; call it and pass the
  rgb to `rh` beams if needed.

## Self-check is mandatory
Whatever you build, finish with **`rh.validate_optical_scene()`** and resolve every issue (EMISSION-CLIP /
FLAT-FILTER / FLOAT-BEAM) before the final render. See SKILL.md generation-order step 9.
