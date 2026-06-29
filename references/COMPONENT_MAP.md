# COMPONENT_MAP — element → library asset (reuse!) or flagged custom

**Rule: if the "Library asset" column has a name, you MUST reuse it** (`ok.append_component(name, ...)`,
`scale=1`). Only build custom when the column says `— (custom)`, and then **log a ⚠ line**.
Run `ok.list_pack()` to confirm the exact names available in the loaded `.blend`.

## V1 library is the DEFAULT — reuse main devices (scaling allowed)
Default library: **`assets/Optical_components_pack_V1.blend`**. These main devices MUST be appended & reused
(scaling is fine; do NOT hand-model them):
- `Laser source` · `Biconvex spherical lens` · `Spatial light modulator` · `Photodetector` · `Objective lens`
- `Planar lens` / `Mirror` / `Prism` — usable as approximate bases/substrates.

**Only these — which V1 lacks — may be self-drawn (flag each ⚠, build with the unified `rh.AUX` scale):**
- `SLM_active_face` / active stripe — `rh.slm_active_face(...)`
- `dichroic_coating_plate` — `rh.dichroic_plate(...)`  (V1 has no dichroic)
- coupling ports — `rh.coupling_port(...)`; objective entrance/exit pupil markers — `rh.objective_pupil_markers(...)`
- sample slide — `rh.sample_slide(...)`; chip inset / grating coupler / pump pattern / waveguide / wave packets — `ok.photonic_chip_inset(...)`
- the beams themselves — `rh.ribbon / beam / spot / focus_cone` (no usable beam exists in V1).

**Unified scale rule:** set `rh.AUX = <factor>` ONCE per scene; all self-drawn helpers multiply by it so they
stay proportional to the appended library parts. Never give self-drawn parts ad-hoc per-part scales.

Pack convention: optical-axis = local **+Y**, up = **+Z**. Rotations below put the optic on a horizontal
(+X) beam or vertical (−Z) axis. (See GOTCHAS for the fold-plate special case.)

| Element | Library asset (in pack) | Orientation (rotation_deg) | Notes |
|---|---|---|---|
| Plano/biconvex/concave lens | `Plano-convex spherical lens` / `Biconvex spherical lens` / `Plano-concave  spherical lens` | `(0,0,90)` (axis→X) | optical axis along the beam |
| Flat window / planar lens | `Planar lens` | `(0,0,90)` | beamsplitter substrate / window |
| Mirror (flat) | `Mirror` | fold +X→−Z: `(90,45,0)` | normal is +Y → needs the (90,45,0) fold |
| Prism | `Prism` | as needed | dispersion / fold |
| SLM | `Spatial light modulator` | on-axis: `(0,0,-90)`; or fold `(90,45,0)` | dark panel; add a green active stripe if the reference shows one |
| Objective | `Objective lens` | point −Z: `(-90,0,0)` | nose down onto sample |
| Photodetector | `Photodetector` | face beam: `(0,0,-90)` | dark body + red windows |
| CCD / camera | `CCD Camera` | face beam | imaging arm |
| Laser head | `Laser source` | emit +X: `(0,0,-90)` | use scaled-down for a small probe head |
| Optical fibre | `Optical fibre` (fixed curve) or `ok.fiber(path)` | along path | `ok.fiber` for arbitrary routing + glow core |
| Free-space beam (3/4 view) | `ok.beam(p1,p2,λ)` | — | wavelength color, taper, halo. The pack `Beam` renders WHITE + fat when scaled — don't use it |
| Free-space beam (flat 2.5-D) | `replica_helpers.beam / ribbon / spot / focus_cone / combined_beam / combined_focus_cone` | in X-Z plane at depth y | the proven airbrush-ribbon look (V5/V6); beams are hand-made, NOT in the library |
| Dichroic mirror | `ok.dichroic(loc, transmit=…, tilt=45)` | `(0,45,0)` (kit plate, thin axis Z) | kit part: tinted + folds +X→−Z correctly |
| Objective NA focus cone | `ok.objective_focus_cone(nose, sample, NA=…)` | — | half-angle `asin(NA/n)` EXACT |
| Photonic-chip inset | `ok.photonic_chip_inset(center)` | — | substrate + grating couplers + guided mode + pump pattern |
| Label / legend | `ok.label`, `ok.legend` | camera-facing | dark, low emission |

## Elements the pack does NOT have → custom (flag every one)
The bundled `Optical_components_pack_V1.blend` lacks these; if a figure needs them and the user has not
supplied a richer library, build minimal procedural geometry and **log `⚠ custom-built: <name> (not in library)`**:
- Pump–probe **delay line** (retroreflector + translation stage) — `ok.delay_line` (kit fallback).
- **Chopper** wheel — `ok.chopper` (kit fallback).
- **Lock-in amplifier** / instrument box — `ok.lockin` (kit fallback).
- **Grating-coupler "bowtie"** stylization, **red wave packets**, **PIC chip with pins**, **notched chrome
  laser housing** — only if a specific reference shows them and no asset matches; build minimally and flag.
- **Beam dump**, **iris/aperture**, **waveplate/polarizer**, **AOM/EOM**, **translation stage**, **post/mount/breadboard**.

## V2 stylized library (assets/Optical_components_pack_V2.blend)
Built to 1:1-replicate the bright-chrome pump-probe reference illustration. Appendable named objects
(use `ok.append_component(name, ..., pack=<path to V2>)`; conventions: X right, Z up, Y = view depth;
parts pre-posed for a frontal figure, beams flattened in Y):
- `PL_*` — layered satin-aluminum pump-laser enclosure (base/mid/top with recessed tray + island, front panel, aperture)
- `OPT_A_lens_*` — thin glass lens + satin chrome rim; `OPT_B_slm_*` — dark tilted SLM slab + glowing green window; `OPT_C_dic_*` — tilted dichroic glass ellipse + rim
- `DET_*` — charcoal detector (body, bezel, 3 crimson glowing bars) + thick red beam cones
- `PRB_*` — pale butterfly-package probe laser (body/lid/window, 18 fanned gold pins, fiber, ferrule)
- `OBJ_*` — glossy chrome objective (cap, knurled band + 40 ridges, barrel, nose, tip), sample slab, green hourglass/vertical/focus beam set, dark column
- `CHIP_*` — slate inset slab, waveguide bridge, 2 striped bowtie grating couplers, green pump-pattern stripes, red wave-packet curves + arrows
Prefer V2 parts when replicating this illustration style; V1 remains the generic photoreal library.

## Two replica paths (V5 hand-made vs V6 strict-library) — pick per user intent
The pump-probe reference was replicated two ways; the user ultimately chose **strict library use**:
- **V5 — hand-made stylized parts** (`Optical_components_pack_V2.blend`): every component custom-built to match
  the illustration's exact shapes. Highest shape fidelity, most effort, least "library-first".
- **V6 — strict library (RECOMMENDED default)**: append the **V1** pack hardware (laser, lens, SLM, dichroic,
  objective, detector, fibre — **scaling allowed**), recenter origins, and **hand-make ONLY the beams** (the
  library has no usable beam) with `replica_helpers` ribbons/spots/focus_cone plus
  `combined_beam/combined_focus_cone` for coaxial red+green paths. This honours the
  asset-library-FIRST principle while still matching the reference. Deliverable: `optical_setup_v6_strict.blend/.png`.
  Remove any stray components that ride along on an append (e.g. `Connector`/`Detector` came with `Optical fibre`).

## ARPL / coherence example devices (V1 asset → example object → custom fallback)
From the user's `ARPL(1)(1).blend` / `coherence(1)(1).blend` (full mapping + anchors in `EXAMPLE_MAPPINGS.md`).

| Example object | V1 asset to reuse (scale) | Orientation note | If custom |
|---|---|---|---|
| `显微物镜` (objective) | `Objective lens` | axis +Y toward sample: `(90,0,0)` | — |
| `透镜`/`透镜2`/`透镜3`/`透镜4`/`透镜5` | `Biconvex spherical lens` | on X-rail `(0,90,0)`; on Y-rail `(90,0,0)` | — |
| `反射镜` (mirror) | `Mirror` | fold per geometry (45° about the in-plane axis) | — |
| `棱镜` (prism) | `Prism` | as the redirect/delay arm | — |
| `CCD` (camera body) | `CCD Camera` | sensor faces the incoming arm | add sensor face via `rh.ccd_camera_body` |
| BS/BS2 **coating plane**, `滤波片` | `Planar lens` (thin substrate) | tilt 45° for the BS coating; ⟂ beam for filter | `rh.beam_splitter_cube` / `rh.filter_plate` |

**V1 has NO equivalent → self-draw (flag ⚠), via `replica_helpers`:**
- **layered sample stack** (substrate / DBR / 钙钛矿 perovskite / 薄膜 film / DBR-top / substrate-top) → `rh.layered_sample_stack()`
- **beam-splitter CUBE body** (glass cube around the coating plane) → `rh.beam_splitter_cube()`
- **DBR & perovskite thin-film layers** → built inside `layered_sample_stack` (high/low-index dielectric plates + emissive active layer)
- **spectrometer entrance slit** (two dark blades + gap = `slit_plane`) → `rh.spectrometer_slit()`
- **spectrometer housing** → `rh.spectrometer_body()`
- **CCD sensor-plane detail** → `rh.ccd_camera_body()`
- **excitation / emission beams** → `ok.beam(p1,p2,λ)` (blue excitation, green emission)
- **optical anchor markers** (input_port / output_port / coating_plane / objective_pupil / sample_surface / slit_plane / CCD_sensor_plane) → `rh.optical_anchor_marker()`
- **SHG / nonlinear crystal** (pump→doubled, green-glow block) → `rh.nonlinear_crystal()`
- **polarizer / waveplate / colour filter** (thin disc STANDING UPRIGHT across the beam) → `rh.filter_disc(beam_axis=…)` — do NOT lay it flat
- **dispersing prism / generic glass cube** → `rh.glass_cube()` (or V1 `Prism` for a triangular prism)
- **plate beam-splitter** (thin tilted glass plate) → `rh.box(thin, rot 45°)`; **cube beam-splitter** → `rh.beam_splitter_cube()`
- **camera recolour** (copper+blue / red+green like the SHG reference) → recolour the appended V1 `CCD Camera` material slots `CCD red` (body) + `CCD glass` (sensor)

All self-drawn parts use the unified `rh.AUX` scale so they stay proportional to the appended V1 hardware.

## When the user supplies their own asset library
Call `ok.detect_asset_library(path=<their .blend>)`. Re-derive this map from `ok.list_pack()` of THAT file
(names/orientations may differ). Prefer the user's library over custom geometry for any element it covers.

## Coverage report (do this every run)
After mapping, print:
- `reused from library: [...]`
- `⚠ custom (not in library): [...]`  ← so the user can add assets to the library later.
