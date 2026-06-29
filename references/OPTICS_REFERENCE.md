# Optics drawing reference (for scientific optical-path figures in Blender)

Companion to `optics_kit.py`. Encodes the physics rules and conventions that are easy to get
wrong when drawing optical-setup figures. Read the **Common mistakes checklist** before finalizing.

---

## 0. Coordinate & style conventions (frontal pseudo-3D)
- **X** = left/right (+X right), **Z** = up/down (+Z up), **Y** = depth toward camera (camera at large −Y, looks +Y).
- Components sit on a rounded white **board** over a lavender world; camera is long-ish lens (≈47 mm) for a flat schematic look.
- Beams sit slightly in front of components at **Y ≈ −0.25**.
- **Collinear beams** (e.g. pump down + signal up sharing an axis): separate by a small offset to avoid z-fighting/occlusion. Prefer a small **X-rail** (≈0.1) so they read as parallel lines on screen (a Y-rail makes the front beam occlude the rear one, since Y is the view axis). Always note in the caption that they are physically collinear.
- **View transform = Standard** gives vivid, saturated wavelength colors. AgX/Filmic desaturate the beams — avoid for these figures unless you boost emission a lot.
- This Blender build has **no FFMPEG** → render PNG frames, assemble video with the `imageio-ffmpeg` bundled binary. Engine enum is `BLENDER_EEVEE` (= EEVEE Next in 5.x).

---

## 1. Component physics — the rules that bite

### Dichroic mirror (wavelength-selective beamsplitter)
- **Short-pass**: transmits shorter λ, reflects longer λ. **Long-pass**: opposite.
- The **transmitted** color leaves **undeviated** (straight through); the **reflected** color folds **90°** (at 45° AOI).
- **Geometry dictates which behavior you need.** Ask: which beam must continue straight, and which must turn? Example (this project): pump (532) arrives vertically from the SLM above and must continue straight **down** into the objective ⇒ pump must be **transmitted** ⇒ the dichroic is **short-pass** ⇒ it **reflects** the longer-λ probe/return sideways to the detector. A "reflect-green" long-pass here is *geometrically impossible*.
- Appearance: short-pass reflects red/NIR ⇒ looks **reddish** in reflection, clear/green in transmission. Long-pass looks **bluish**. Add thin-film iridescence.

### Light travels in STRAIGHT LINES (the axis is collinear; only the width changes)
- A free-space beam between two optics is a **dead-straight segment** — its **axis** does not bend, kink, or
  slope. **Trap that bit us:** when the source, lens, and next optic origins sit at slightly different heights,
  routing the beam origin→lens-center→next-center makes the axis **zigzag/slope** — wrong. Pin the beam axis to
  ONE constant height (or one straight line between two real folds) and let the components' beam ports align to
  it; never let part-origin jitter dictate the axis. (User feedback: "光沿着直线传播 — 它不是直线.")
- The **only** thing a lens changes along that straight axis is the **width**: collimated (constant) →
  converging to a waist → diverging (the hourglass). So a collimated rail through a focusing lens = a straight
  axis at constant z with the ribbon pinching to a waist at/just past the lens then opening again — NOT a
  beam that tilts to chase the lens center. `replica_helpers.ribbon(p1,p2,w1,w2)` does exactly this: keep p1/p2
  collinear, vary only w1→w2.

### Direction changes (folds) happen ONLY on a real device surface
- A beam axis may change direction **only at a physical surface**: an `SLM_active_face`, a
  `dichroic_coating_plane`, or a `mirror surface`. **No bending in mid-air, no kink beside a part.** Every fold
  point is also an optical anchor (catalog + checklist in `COUPLING.md`).
- **Focus-lens width profile (pump example):** the pump beam **widens as it approaches the focus lens, is
  WIDEST right at the lens, then narrows after the lens toward the SLM** — the axis stays straight the whole
  time; only the width follows converge→waist→diverge.
- **After the dichroic the transmitted green continues on the SAME vertical axis straight down into the
  objective** (it does not step sideways); the reflected red turns 90° on the coating plane.
- **The objective emits from the NOSE only** — light exits `objective_nose`/`objective_exit_pupil` and
  converges to the `sample_plane`; it must **never** glow from the barrel centre or a side face.
- **Co-axial / crossing red & green** are physically superposed: overlay them on the one axis with only a
  **tiny Y offset** to beat z-fighting — never two physically separated paths. **But** two separate colored
  beams at different depths make the FRONT color occlude the rear (Y is the view axis) → the combined leg just
  looks green. Use `replica_helpers.combined_beam(p1,p2,w1,w2,[GREEN,RED])` — it overlays each colour's soft
  glow (they blend) + one mixed-colour core, so the superposition reads as **orange** in any view.

### Lens / focusing & Gaussian beams
- A collimated beam stays ~constant diameter; **through a lens it converges to a waist then diverges** — it does **not** stay pinched. Show: collimated → waist (just past lens) → diverging.
- Waist & Rayleigh range: `w(z)=w0·sqrt(1+(z/zR)²)`, `zR=π·w0²/λ`. Bigger w0 ⇒ longer, softer waist.

### Beam combining (dichroic/beamsplitter) → superposition → CONVERGE, not diverge
- When two beams (e.g. a reflected red + a transmitted green) leave a dichroic on the **same axis**, they are
  physically **superposed/co-propagating**. Draw the combined beam as the two colors overlaid on one straight
  axis (offset only a hair in view-depth Y to avoid z-fighting — in V6: green at y≈−0.04/−0.07, red at
  −0.12/−0.15). They read as one combined (orange-ish) beam, which is correct.
- That combined beam then enters the objective and **CONVERGES to a focus** — it must **not diverge/fan out**
  past the dichroic. (User feedback: "物理叠加…经由物镜有聚焦效果，而不是发散效果.") Width goes wide-at-the-back-aperture
  → tiny-at-the-sample.

- Helper default: use `replica_helpers.combined_beam()` for the overlaid straight segment and
  `replica_helpers.combined_focus_cone()` for the shared objective focus. These helpers keep the
  Y offsets tiny and documented as z-fight avoidance only.

### A NATURAL objective focus (not a hard triangle + hard dot)
- A focus that reads as light: a **smooth converging cone** from the objective nose (wide, ≈ back-aperture
  half-width) to a **near-point** at the sample (half-width ≈ 0.01), built from the same fade-to-zero ribbons
  (so there is **no hard silhouette edge**), PLUS a **soft radial glow spot** at the focal point (a brighter,
  near-white tint of the beam color). A flat hard-edged triangle capped by a hard bright dot looks "unnatural"
  (user feedback: "聚焦的特别不自然"). Use `replica_helpers.focus_cone(nose, sample, w_back, rgb)` — it builds the
  converging glow+core ribbons and the soft spot in one call.

### Microscope objective (NA)
- Marginal-ray **half-angle θ = asin(NA/n)** (n=1 in air). NA 0.75 ⇒ θ = **48.6°**, full cone 2θ ≈ 97°.
- **Hold the cone angle exact**; the focal spot is diffraction-limited: `w0 ≈ 0.61·λ/NA` (Airy radius). Render the sub-µm spot enlarged but keep the **angle** true. State the exaggeration in the caption (don't claim "angles exact" while also enlarging axial scale — disclose the mixed scale).
- Use `optics_kit.objective_focus_cone()` — it derives the entrance radius from NA so the slope is exact. Keep the **working distance (nose→sample) short** or the cone entrance balloons.

### SLM (spatial light modulator)
- Reflective **LCOS** = phase-only, pixelated, reflects (never transmits, never changes λ). Illuminate with a **collimated** beam.
- The phase pattern → focal-plane **intensity** pattern requires a **Fourier/relay lens** between the SLM and the objective back aperture. A 1-D phase grating gives a **row of spots (sinc envelope)**, not a single dot.
- Real 1st-order steering & 0th–1st separation are **<5°**; exaggerate for readability but show a faint **0th-order ghost → beam dump**.

### Grating coupler / photonic waveguide
- A grating coupler diffracts a fiber mode into a waveguide; the **fiber sits ~8–12° off normal** (not vertical). It is **reciprocal**: input & output fibers tilt in **opposite** senses (mirror about chip center).
- The **output coupler radiates the guided mode up into free space** — this is the legitimate way a free-space objective/detector can "collect" the on-chip probe (resolves the fiber-vs-free-space modality question: input via fiber, output radiated up & collected).
- A **guided mode is laterally confined** (~core size + evanescent tail) — draw a tight glowing ribbon, **never a spreading cone**. Fan only across the adiabatic taper / inside the coupler.
- Si is a **high-index dielectric**, not a metal: Principled `Metallic=0`, `IOR≈3.47 @1550 nm` (≈3.88 only in the visible). SiO₂ cladding n≈1.44. The 3.47/1.44 contrast is what confines the mode.

### Pump–probe (what makes it actually "pump-probe")
- Defining hardware: a controllable **pump–probe delay τ** (delay line: retroreflector on a translation stage) **and** phase-sensitive detection of a tiny differential signal (**chopper/AOM + lock-in**, or balanced detection). Without these it's only *steady-state pump-modulated transmission* — don't label it "pump-probe".
- Put a **pump-blocking (long-pass) filter** before the probe detector so pump scatter doesn't swamp it.
- State a contrast mechanism, e.g. *532 pump injects free carriers in Si → free-carrier dispersion shifts the 1550 guided-mode phase/loss, read out vs τ via lock-in.*

---

## 2. Wavelength → color
- Use `optics_kit.wavelength_to_rgb(nm)` (returns **linear** for Blender emission `default_value`).
- **Visible (380–700 nm)**: perceptual swatch (true monochromatic colors are out of sRGB gamut → gamut-mapped).
- **≥700 nm (NIR/IR) is invisible** → drawn **false-color red**. *Always caption "shown in false-color."*
- Canonical lab lines (linear emission): 532 nm `(0.033,1,0)`; 633 nm `(1,0.05,0.02)`; 1550 nm false-color `(1,0.01,0.005)`.

## 3. Material optical constants (→ Blender Principled)
| Material | n (band) | Principled |
|---|---|---|
| N-BK7 crown glass | 1.5195 @532 | Metallic 0, Rough 0, Transmission 1, IOR 1.52, Coat 0.25 (AR) |
| Fused silica | 1.4607 | as above, IOR 1.46 |
| Silicon (Si) | **3.47 @1550** (≈3.88 visible) | Metallic 0, IOR 3.47, dark base (0.07,0.07,0.08), low rough |
| SiO₂ cladding | 1.44 | Metallic 0, IOR 1.44, pale; opacity for contrast is a stylization |
| Gold (Au) | complex | Metallic 1, Base (1.0,0.766,0.336) linear, Rough ~0.12 |
| Protected silver mirror | — | Metallic 1, Base (0.97,0.96,0.91), Rough 0.02 (~98%) |
| Protected aluminum | — | Metallic 1, Base (0.91,0.91,0.92), Rough 0.03 (~90%) |
| Anodized-Al housing | — | Metallic 1, Base (0.05–0.08), Rough 0.35, Coat 0.1 |
| Laser beam | — | pure Emission, **linear** color, Standard view transform; halo = transparent emission, lower strength |

Emission strengths (Standard view transform, EEVEE): visible beam core ~12–18 reads vivid; under AgX use ~6 and add bloom. Tune per scene.

## 4. Standard layouts / templates
- **Pump–probe (this project)**: Laser → chopper → delay τ → (collimate) lens → SLM → relay/Fourier lens → dichroic(short-pass, transmit pump) → objective → sample; probe laser → fiber → chip input GC → waveguide → output GC radiates up → objective collects → dichroic reflects → LP filter → detector → lock-in (+ chopper reference).
- **Epi-fluorescence / confocal**: excitation → dichroic(reflect) → objective → sample; emission collected back through objective → transmitted by dichroic → emission filter → detector/PMT.
- **Mach–Zehnder**: BS → two arms (one with phase/sample) → BS → two detectors.
- **Michelson**: BS → reference mirror arm + sample/delay arm → recombine → detector.
- **4f relay**: lens(f) – 2f – lens(f); object plane → Fourier plane (at f) → image plane.
- **ARPL (angle-resolved micro-PL, from `EXAMPLE_MAPPINGS.md`)**: excitation(short-λ, e.g. blue) → excitation
  lens → **beam splitter (reflect ↓)** → **microscope objective** → **layered DBR/perovskite micro-cavity sample**
  → emission(long-λ, e.g. green) collected back through the objective → **BS (transmit →)** → **long-pass filter**
  (passes the longer-λ emission, blocks the excitation) → **relay lenses (4f)** → **entrance slit** → **spectrometer**.
  Physics that must read correctly: the objective collects within its NA (half-angle `asin(NA/n)`); the **4f
  relay images the objective's back focal plane (= Fourier / angle space) onto the slit**, which is *why* it is
  "angle-resolved"; the same axis carries excitation down and emission up (separated only by the filter/BS, not
  by geometry). The filter's transmit/block direction is fixed by which beam is longer-λ (long-pass = pass emission).
- **Coherence / real-space imaging (from `EXAMPLE_MAPPINGS.md`)**: take the ARPL collection arm to a **second
  beam splitter (BS2)**; BS2 feeds an interferometer — a **mirror** reference arm and a **prism** redirect/delay
  arm — recombining into a **vertical imaging relay (two lenses) onto a CCD**. The CCD plane is a *real-space*
  (image) conjugate, not the Fourier plane; folds happen on the BS2 coating, the mirror surface, and the prism
  faces. Co-axial recombined beams overlap (offset only to avoid z-fighting), never drawn as separate paths.
- **SHG + interferometric imaging (from `EXAMPLE_MAPPINGS.md`, 小红书 884951191)**: laser (fundamental, e.g.
  red) → **nonlinear crystal** (SHG / frequency-doubling — pump in, doubled green out) → lens → **beam-splitter
  cube**; the BS-cube transmits one arm through a **prism + colour filter → camera**, and reflects another arm
  up to a **plate beam-splitter (BS)** that feeds a **mirror → polarizer → detector** arm and a **filter →
  camera** arm. Physics: the colour **changes AT the crystal** (output = halved wavelength — draw the pump beam
  INTO the crystal and the converted beam OUT the far face, both end-caps hidden inside; `rh.nonlinear_crystal()`
  glows the converted colour). Filters / polarizers / waveplates **stand ACROSS the beam** — `rh.filter_disc(beam_axis=…)`.

### Beams emerge FROM the source; transmissive optics stand ACROSS the beam
- **A beam must come OUT of its source's aperture — no floating gap.** Start the beam slightly INSIDE the
  laser/source body (hide the end-cap inside it); query the source's world bbox front face — never eyeball a
  start point in front of it. (User flag "光线不合理" = the red beam floated in front of the laser.)
- **Filter / polarizer / waveplate = a thin disc STANDING UPRIGHT facing the beam**, so light passes through
  its FACE (normal ALONG the beam axis). It does NOT lie flat on the table. Use `rh.filter_disc`.

## 5. Common mistakes checklist (verify before finalizing)
1. **Dichroic transmit/reflect** consistent with where the ports are? (straight = transmit, 90° = reflect)
2. Every beam **starts and ends on a real surface** (no beam folding in mid-air; a 45° fold at X=x₀ on a plate centered x_c happens at Z = z_c−(x_c−x₀), not at z_c).
3. **No modality contradiction**: don't both fiber-couple a guided probe *and* collect it as free-space epi unless justified (output coupler radiates up). No dangling fibers/ports.
4. **Objective cone angle = asin(NA/n)**; spot scales with λ (IR spot ~1.6× a green spot).
5. **SLM**: collimated illumination + a Fourier/relay lens; 0th-order ghost → dump; structured (multi-spot) focus, not a dot.
6. **Si IOR = 3.47 @1550** (not the visible 3.88). Si is dielectric (Metallic 0), not metal.
7. **IR is false-color** and captioned; visible colors are perceptual swatches.
8. If titled **"pump-probe"**: include delay τ + chopper/lock-in (+ LP filter), or retitle honestly.
9. **Caption honesty**: disclose size exaggeration (which quantities are to-scale vs enlarged).
10. **Collinear beams**: offset only to avoid z-fight; note they're physically collinear.
11. **Straight-line propagation**: every free-space beam segment has a *straight* axis (constant height
    between folds). No sloping/zigzag axis caused by part-origin height jitter — only the WIDTH varies.
12. **Combined beams CONVERGE**: two beams sharing an axis after a dichroic are superposed (overlay them,
    tiny Y offset) and then **focus**, not fan out, through the objective.
13. **Natural focus**: smooth fade-to-zero converging cone + soft radial glow spot — never a hard-edged
    triangle topped by a hard bright dot.
14. **Coupling**: every beam segment runs anchor→anchor on real surfaces; folds only on a surface; run the
    full **device↔beam coupling checklist in `COUPLING.md` §2** (laser exit, lens centre, SLM active face,
    dichroic coating plane, objective pupils, sample plane, detector port). Floating beams = FAIL.

## 6. Using the kit
```python
import sys, importlib
sys.path.insert(0, r"<this-skill>/assets")
import optics_kit as ok; importlib.reload(ok)
ok.reset_scene(); ok.studio()
ok.laser_head((-5.6,0,8.3), label_text="Pump Laser")
ok.dichroic((5,-0.25,5.5), transmit='short')
info = ok.objective_focus_cone((5,-0.25,2.2),(5,-0.25,2.0), NA=0.75, wavelength=532)  # angle exact
ok.legend([(532,"Pump 532 nm"),(1550,"Probe 1550 nm (false-color)")],(2.4,-0.5,1.0))
ok.render(r"...\out.png")
```
See `optics_kit.py` for the full function list (laser_head, lens, mirror, dichroic, objective,
objective_focus_cone, slm, beam_dump, detector, chopper, delay_line, lockin, fiber, cable,
grating_coupler, photonic_chip_inset, beam, legend, label, na_to_half_angle, wavelength_to_rgb).

## 7. Pre-modelled asset pack (high-quality components)
`Optical_components_pack_V1.blend` (in the project root) is a curated library of **photoreal**
optical components — prefer these over the procedural builders when you want detailed parts.
- **Contents** (each a separate appendable object, with its own materials):
  Biconvex / Plano-convex / Plano-concave / Planar lens, Mirror, Prism, Spatial light modulator,
  Optical fibre, Beam, Laser source, Objective lens, Photodetector, CCD Camera, Connector, Detector.
  (The file groups them as "PROCEDURAL" parametric shapes vs "NON-PROCEDURAL" detailed models.)
- **Native scale is small (~0.4 BU per part)**; the procedural studio scene is ~8× larger — pass
  `scale≈6–8` when appending. Lens IOR≈1.5, Prism 1.53, mirrors Metallic 1 / Rough 0, beam Emission≈15,
  glowing text Emission≈10. The pack file itself renders in **Cycles + Filmic** (our procedural scenes
  use EEVEE + Standard — both fine; appended Principled materials work in either).
- **Use it via the kit:**
  ```python
  ok.list_pack()                                   # print available components + dims
  ok.append_component("Objective lens", (5,0,3.5), scale=6, rotation_deg=(180,0,0))
  ok.append_component("Biconvex spherical lens", (-1,0,8), scale=6)
  ```
  `append_component` brings the mesh **and its materials** into the current scene.
- **Workflow tip:** mix freely — append photoreal hardware (laser, objective, detector, lenses) from the
  pack, and draw the wavelength-correct **beams / focus cones / chip inset / labels** with the procedural
  builders (`beam`, `objective_focus_cone`, `photonic_chip_inset`, `legend`). Beams stay wavelength-accurate;
  hardware looks real.
