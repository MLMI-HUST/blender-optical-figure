# EXAMPLE_MAPPINGS — ARPL & coherence reference scenes (object → semantics → anchors)

Two user-provided reference `.blend` scenes teach the **device semantics, device↔device mapping, and
beam↔device coupling** of real micro-PL / micro-cavity setups. This file records what they actually contain
(extracted read-only from `ARPL(1)(1).blend` = 44 objects / `coherence(1)(1).blend` = 54 objects) and how to
rebuild each part: **reuse V1** where possible, **self-draw** (with `replica_helpers`) only what V1 lacks.

> **Method rule:** when learning/replicating either scene you MUST first build the device mapping table below
> (object → semantic role → source → anchors), THEN define anchors on the placed devices, THEN draw beams
> anchor→anchor. Never draw a beam first. (See SKILL.md "Correct generation order".)

## 0. Scene conventions (BOTH examples)
- **Axes:** X = right, **Y = forward/into the table**, Z = up. Optical plane at **z ≈ 2** (`ZH`). Floor `平面` at z = −2.
- **Camera** `Camera` at (−5, −7.5, 19), rot (60°,0,320°) → a 3/4 top-down view. One `Light` (point, 1000 W).
- **Sample at the origin**, micro-cavity axis along **+Y**; the collection relay runs along **+X** at y = 13, z = 2.
- 1 unit ≈ a coarse "table" unit (objective body ~3 units). Scale self-drawn parts with `rh.AUX` to match appended V1 parts.
- **Beam meshes are thin extruded cylinders/cones** with emissive materials (`激发光` blue = excitation, `发射光`
  green = emission). In our toolkit, reproduce them with `ok.beam(p1,p2,λ)` (3D tube) for this 3/4 style.

---

## 1. ARPL (Angle-Resolved PhotoLuminescence) — object → role → source → anchors

| Object (real name) | Semantic role | Build source | Optical anchors |
|---|---|---|---|
| `显微物镜` + `柱体`/`柱体.001`/`柱体.002` | microscope **objective** (body + housing rings; `柱体.002`=front element, mat `材质.004` blue) | **V1 `Objective lens`** (append, scale); rings are part of it | `objective_pupil` (back, +Y toward BS), `objective_front` (−Y toward sample) |
| `substrate`,`DBR`,`钙钛矿`,`薄膜`,`substrate-top`,`DBR-top` | **layered DBR micro-cavity sample** (glass substrate / TiO₂ DBR / perovskite active / emitting film / top DBR+substrate; cavity axis +Y) | **custom** `rh.layered_sample_stack()` (V1 has no layered sample) | `sample_surface` (active-layer centre, faces +Y) |
| `Cube`(TiO₂),`Cube.001`(SiO₂) | material **reference swatches** at origin (NOT in the optical path) | ignore / omit | — |
| `BS` + `平面.001` | **beam-splitter cube** + internal 45° **coating plane** | **custom** `rh.beam_splitter_cube()` (coating plane alone ≈ V1 `Planar lens`) | `coating_plane` (centre), `port_negX/posX/negY/posY` |
| `滤波片` | long-pass **optical filter** (passes green emission, blocks blue excitation) | **custom** `rh.filter_plate()` (or scaled V1 `Planar lens`) | `input_port`, `output_port` |
| `透镜` (+`柱体.007`,`棱角球.001`) | **excitation lens** (conditions excitation before BS); rings/`棱角球`=lens-shaping aux | **V1 `Biconvex spherical lens`** | `lens_entry_surface`, `lens_exit_surface` |
| `透镜2`,`透镜3` (+ rings, `棱角球.00x`) | **collection / relay lenses** (4f relay to the slit) | **V1 `Biconvex spherical lens`** ×2 | `lens_entry_surface`, `lens_exit_surface` each |
| `狭缝` + `平面.002`/`平面.003` (blades) + `柱体.006` + `旋钮`(`磨砂金属`) | spectrometer **entrance slit** (two dark blades + mount + knob) | **custom** `rh.spectrometer_slit()` | `slit_plane` (the gap centre) |
| `光谱仪` + `立方体.001` | **spectrometer** housing | **custom** `rh.spectrometer_body()` (or V1 `CCD Camera`/`Photodetector` as a stand-in body) | `input_port` (slit-side face) |
| `激发光` | **excitation beam** (blue, +X, source → 透镜 → BS) | `ok.beam(...,λ_exc)` blue | from far −X → `BS.port_negX` |
| `入射光` | **incident beam** (blue, BS → objective → sample, along −Y) | `ok.beam` blue | `BS.port_negY` → `objective_pupil` → `sample_surface` |
| `出射光` | **emission near sample** (green) | `ok.beam` green | `sample_surface` → `objective_front` |
| `出射光2` | **collected emission** (green, collimated, objective → BS) | `ok.beam` green | `objective_pupil` → `BS.port_negY` |
| `出射光3` | **transmitted emission** (green, BS → filter → 透镜2, +X) | `ok.beam` green | `BS.port_posX` → `filter.input_port` |
| `锥体` + `锥体.001` | **intermediate focus** (converging + diverging cone between 透镜2 and 透镜3) | `ok.beam` taper / `rh.beam`+spot | `透镜2.lens_exit` → focus → `透镜3.lens_entry` |
| `出射光4` | **emission to slit** (green, 透镜3 → slit) | `ok.beam` green | `透镜3.lens_exit` → `slit_plane` |

### ARPL physical chain
`激发光 excitation(蓝) → 透镜(excitation lens) → BS(reflect ↓) → 入射光 → 显微物镜(objective) → sample_surface`
`→ 出射光(emission 绿) → objective(collect) → 出射光2 → BS(transmit →) → 滤波片(long-pass) → 透镜2 → [锥体 focus] → 透镜3 → 狭缝(slit_plane) → 光谱仪(spectrometer)`.
This is a **4f collection relay** that images the objective back focal plane (angle/Fourier space) onto the spectrometer slit ⇒ *angle-resolved* PL.

---

## 2. coherence — inherits ARPL's sample/objective/excitation/collection chain, ADDS:

| Object (real name) | Semantic role | Build source | Optical anchors |
|---|---|---|---|
| `BS2` + `平面.004` | **second beam splitter** (interferometric splitter, x=26) | **custom** `rh.beam_splitter_cube()` | `coating_plane`, `port_negX/posX/negY/posY` |
| `反射镜` + `柱体.009`(`金属.001` face) | **mirror** arm (end of +X arm, x=34, normal −X) | **V1 `Mirror`** | `mirror_surface` |
| `棱镜` + `平面.002` | **prism** / redirected arm (below BS2, y=5) | **V1 `Prism`** | `input_face`, `output_face` |
| `透镜4`,`透镜5` (+ rings,`棱角球.004/005`) | **vertical imaging relay lenses** (along +Y, x=26: y≈20 and y≈25) | **V1 `Biconvex spherical lens`** ×2 | `lens_entry_surface`, `lens_exit_surface` |
| `CCD` + `立方体`/`立方体.002`/`立方体.003` | **camera / detector** module (body stack, sensor at −Y) | **V1 `CCD Camera`** body + `rh.ccd_camera_body()` for the sensor face | `CCD_sensor_plane` (−Y window) |
| `出射光4` (extended) | emission 透镜3 → **BS2** | `ok.beam` green | `透镜3.lens_exit` → `BS2.port_negX` |
| `出射光5` | **vertical arm** (green, prism/BS2 → 透镜4, along +Y at x=26) | `ok.beam` green | `BS2.port_posY` → `透镜4.lens_entry` |
| `锥体.002` | **focus** in the vertical arm (透镜4 → 透镜5) | `ok.beam` taper | `透镜4.lens_exit` → focus → `透镜5.lens_entry` |

### coherence physical chain
ARPL collection arm … `透镜3 → 出射光4 → BS2`. At **BS2** the beam is split into an interferometer:
- **reflect →** `反射镜`(mirror, x=34) = reference arm (retro-reflects back to BS2);
- **down (−Y) →** `棱镜`(prism, y=5) = redirected/delay arm;
- the recombined light goes **UP (+Y) →** `出射光5` → `透镜4` → [`锥体.002` focus] → `透镜5` → **`CCD`**.
⇒ a **beam-splitter network (BS2 + mirror + prism) feeding a vertical imaging relay onto a CCD** — real-space /
interference (coherence) imaging of the cavity emission.

---

## 2b. SHG + interferometer (小红书 884951191) — object → role → source → anchors
A nonlinear-optics setup: a laser pumps a frequency-doubling crystal (red→green), then the green is split to a
spectral/camera arm and an interferometric detector/camera network.

| Element | Semantic role | Build source | Optical anchors |
|---|---|---|---|
| Laser | fundamental **laser** | V1 `Laser source` | `laser_exit` (beam starts INSIDE the body) |
| Nonlinear crystal | **SHG crystal** (red pump → green doubled) | ⚠ `rh.nonlinear_crystal()` (green-glow block) | `input_face` (red in), `output_face` (green out) |
| Lens | imaging/relay **lens** | V1 `Biconvex spherical lens` | `lens_entry/exit_surface` |
| Blue cube | **beam-splitter cube** (blue-tinted) | `rh.beam_splitter_cube(glass_tint=blue)` | `coating_plane`, `port_*` |
| Prism | dispersing **glass cube/prism** | ⚠ `rh.glass_cube()` (or V1 `Prism`) | `input/output_face` |
| BS | **plate beam-splitter** (thin tilted plate) | ⚠ tilted thin glass plate (`box`, 45°) | `coating_plane` |
| Mirror | round fold **mirror** | ⚠ `rh.filter_disc(metal=1,alpha=1)` tilted, or V1 `Mirror` | `mirror_surface` |
| Polarizer / Waveplate | **polarizer/waveplate** (dark plate, detector arm) | ⚠ `rh.filter_disc()` (stands UPRIGHT) | `input/output_port` |
| Yellow / Magenta filter | colour **filters** | ⚠ `rh.filter_disc(tint=…)` (UPRIGHT) | `input/output_port` |
| Detector | **photodetector** | V1 `Photodetector` | `detector_input_port` |
| Camera ×2 | **cameras** (recolour: copper+blue sensor / red+green sensor) | V1 `CCD Camera` (recolour `CCD red`/`CCD glass` slots) | `CCD_sensor_plane` |

### SHG-interferometer physical chain
`Laser →(red fundamental)→ Nonlinear crystal →(green SHG)→ Lens → Blue cube`;
Blue cube **transmit** → `Prism → magenta filter → Green camera`; Blue cube **reflect ↑** → `BS`;
`BS` **↑→ Mirror → polarizer → Detector** and **→ yellow filter → Camera`.
Key: colour changes AT the crystal (red in / green out); every filter/polarizer stands ACROSS its beam; the
red pump beam emerges from INSIDE the laser aperture (no floating gap). Built end-to-end:
`deliverables/shg_interferometer.blend/.png`.

---

## 3. Material → canonical role (both scenes use the same palette)
| Material(s) | Role |
|---|---|
| `玻璃1`,`玻璃1.001/.005/.006`,`玻璃2` | **glass** — lens elements & BS-cube body / coating plane → toolkit glass `mat(...,transmission≈0.9,IOR≈1.5)` |
| `金属`,`金属.001` | neutral **metal** (objective body, mirror substrate) → `metal_mat('mid')` |
| `黑金属` | dark **housing metal** (slit blades, spectrometer base, CCD body) → dark `mat((0.05,0.05,0.06),rough0.4)` |
| `磨砂金属` | **frosted metal** (knobs) → `mat((0.8,0.8,0.8),rough0.5)` |
| `材质.003` | dark instrument body (spectrometer/CCD), metallic 0.17 |
| `材质.004` | **objective front element** tint (blue 0,0.2,0.8) |
| `TiO2`,`SiO2`,`glass`,`glass.001` | **DBR / substrate** dielectric stack (high/low index) |
| `材质.001` | **perovskite** active layer |
| `滤波片.001` | **filter** glass |
| `激发光` | **excitation beam** emission — blue `(0,0.16,1)` str≈16 → `ok.beam(λ≈445–488)` |
| `发射光`,`发射光.001` | **emission/collection beam** — green `(0.02,1,0)` str≈32 → `ok.beam(λ≈532)` |
| `激发光.002` | emitting **thin film** (green, IOR 2.2, low str) |

**Excitation is shorter-λ (blue), emission is longer-λ (green); the `滤波片` is a long-pass that passes the
green emission and blocks the blue excitation scatter — this fixes the filter's transmit/block direction.**

---

## 4. V1-library vs custom (coverage summary)
- **Reuse from V1 (append + scale):** `Objective lens`→`显微物镜`; `Biconvex spherical lens`→`透镜/透镜2/透镜3/透镜4/透镜5`;
  `Mirror`→`反射镜`; `Prism`→`棱镜`; `CCD Camera`→`CCD` body; `Planar lens`→ BS coating plane / `滤波片` (thin plates).
- **Custom (⚠ not in V1) — use `replica_helpers`:** layered sample (`layered_sample_stack`), BS/BS2 cube
  (`beam_splitter_cube`), filter (`filter_plate`), slit (`spectrometer_slit`), spectrometer housing
  (`spectrometer_body`), CCD sensor detail (`ccd_camera_body`), all beams (`ok.beam`), anchor markers
  (`optical_anchor_marker`). DBR/perovskite/thin-film are layers INSIDE `layered_sample_stack`.

---

## 5. Minimal worked example — semantics → anchors → beams (ARPL core)
```python
import optics_kit as ok, replica_helpers as rh
rh.AUX = 1.0
GREEN, BLUE = 532, 470

# 1) APPEND V1 hardware (asset-library-FIRST)
obj  = ok.append_component("Objective lens", (0,6,2), scale=1.5, rotation_deg=(90,0,0))
lensE= ok.append_component("Biconvex spherical lens", (-6.3,13,2), scale=7, rotation_deg=(0,90,0))  # excitation lens 透镜
lens2= ok.append_component("Biconvex spherical lens", (13.2,13,2), scale=7, rotation_deg=(0,90,0))  # 透镜2
lens3= ok.append_component("Biconvex spherical lens", (19.2,13,2), scale=7, rotation_deg=(0,90,0))  # 透镜3

# 2) BUILD the parts V1 lacks (each returns its anchors)
S  = rh.layered_sample_stack("Sample", (0,0,2), cavity_axis='Y')      # -> S['sample_surface']
BS = rh.beam_splitter_cube("BS", (0,13,2), size=4.0)                  # -> BS['port_*'], coating_plane
F  = rh.filter_plate("Filter", (7,13,2), normal='X')                 # -> F['input_port'/'output_port']
SL = rh.spectrometer_slit("Slit", (24,13,2), beam_axis='X')          # -> SL['slit_plane']
SP = rh.spectrometer_body("Spectro", (29,18,2), input_face='-X')     # -> SP['input_port']

# 3) DEFINE optical anchors from the placed devices (read real surfaces, don't guess)
A = {
  "objective_pupil": (0,7.5,2), "objective_front": (0,4.5,2),     # objective back/front faces
  "lensE_in": (-6.6,13,2), "lensE_out": (-6.0,13,2),
  "lens2_in": (12.9,13,2), "lens2_out": (13.5,13,2),
  "lens3_in": (18.9,13,2), "lens3_out": (19.5,13,2),
  "sample": S['sample_surface'],
  "bs_xin": BS['port_negX'], "bs_down": BS['port_negY'], "bs_xout": BS['port_posX'],
  "filt_in": F['input_port'], "filt_out": F['output_port'],
  "slit": SL['slit_plane'], "spectro": SP['input_port'],
}

# 4) DRAW beams ONLY between anchors (each segment names its two anchors; folds happen ON surfaces)
# excitation (blue): source -> excitation lens -> BS coating -> down -> objective -> sample
ok.beam((-23,13,2), A["lensE_in"], BLUE);  ok.beam(A["lensE_out"], A["bs_xin"], BLUE)
ok.beam(A["bs_down"], A["objective_pupil"], BLUE)                      # reflects ON BS coating, goes -Y
ok.beam(A["objective_front"], A["sample"], BLUE)
# emission (green): sample -> objective(collect) -> BS(transmit) -> filter -> lens2 -> focus -> lens3 -> slit -> spectrometer
ok.beam(A["sample"], A["objective_front"], GREEN)
ok.beam(A["objective_pupil"], A["bs_down"], GREEN)                     # up into BS from -Y
ok.beam(A["bs_xout"], A["filt_in"], GREEN)                             # transmits ON BS coating, +X
ok.beam(A["filt_out"], A["lens2_in"], GREEN)
ok.beam(A["lens2_out"], A["lens3_in"], GREEN, r=0.18, r2=0.04)         # converge to intermediate focus
ok.beam(A["lens3_out"], A["slit"], GREEN)
ok.beam(A["slit"], A["spectro"], GREEN)
```
Every beam endpoint is one of the named anchors that sits on a real device surface; the BS fold and transmit
both happen ON `coating_plane`; the excitation/emission split is enforced by the long-pass `滤波片`. For
**coherence**, continue from `lens3` to a second `beam_splitter_cube("BS2",(26,13,2))`, append `Mirror`(34,13,2)
and `Prism`(26,5,2), then relay UP through two `Biconvex` lenses to `ccd_camera_body("CCD",(26,25,2),'-Y')`,
anchoring each beam to `BS2.port_*`, `mirror_surface`, the lens surfaces, and `CCD_sensor_plane`.
