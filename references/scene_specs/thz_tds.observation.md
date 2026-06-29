# Observation Sheet — THz-TDS / EO-sampling pump-probe system

> Stage-0 artifact (read-only, pre-spec). Filled from the labelled reference image. Human checkpoint #1
> resolves the OS-7 ambiguities before any spec/Blender work. UTF-8.

## OS-0 Provenance & global read
- Source: user reference image (小红书). Title as drawn: none; labelled component-by-component.
- **Setup type (inferred): THz time-domain spectroscopy (THz-TDS) with a photoconductive-antenna THz emitter and
  electro-optic (EO) sampling detection — a pump–probe architecture with a mechanical delay stage.**
- View type: **flat 2-D schematic** (top-down optical layout, not a 3/4 render). → suggests either a clean
  3D-table build viewed 3/4, or a frontal-panel schematic. (Decision deferred to spec stage / checkpoint #2.)
- Topology family: pump-probe + THz-TDS + EO sampling. Two "radiations":
  - **800 nm (orange beams)** — the Ti:Sapph fundamental; split by the PBS into a PUMP arm (generates THz) and a
    PROBE arm (samples the THz field).
  - **THz (pale-blue beams)** — generated at the Antenna, far-IR, **invisible → false-color blue** (RULE 7).

## OS-1/OS-2 Component inventory  (role = SCENE_SCHEMA enum; conf H/M/L)
| tag | what I see | role (enum) | source | conf |
|---|---|---|---|---|
| ti_sapph | "Ti:Sapph Laser (λ=800nm)" blue box | laser | v1:Laser source | H |
| M1 | mirror, top-left | mirror | v1:Mirror | H |
| HWP | "HWP (λ/2)" wave plate | waveplate | custom:filter_disc (tinted, upright) | H |
| PBS | polarizing beam-splitter cube | beam_splitter | custom:beam_splitter_cube | H |
| M8 | mirror, top-right | mirror | v1:Mirror | H |
| conv_lens | "Convex Lens" | lens | v1:Biconvex spherical lens | H |
| antenna | "Antenna" photoconductive THz emitter (horn+chip) | sample (emitter) | custom (antenna shape) | M |
| PM1 | off-axis parabolic mirror (orange horn) collecting THz | mirror | custom (parabolic horn) | M |
| thz_pol1 | "THz Polarizer" wire-grid (1st) | filter | custom:filter_disc | H |
| thz_qwp | "THz Quarter Wave Plate" (prism, in dashed box) | waveplate | custom (prism) | M |
| M9 | mirror (in QWP box, left) | mirror | v1:Mirror | M |
| M10 | mirror (in QWP box, right) | mirror | v1:Mirror | M |
| M11 | mirror, right | mirror | v1:Mirror | H |
| thz_pol2 | "THz Polarizer" wire-grid (2nd), right | filter | custom:filter_disc | H |
| PM2 | off-axis parabolic (orange horn) focusing THz onto sample | mirror | custom (parabolic horn) | M |
| sample | "Sample" | sample | custom (thin slab) | M |
| eo_crystal | "EO Crystal" electro-optic crystal | sample | custom (thin slab) | H |
| M4 | mirror | mirror | v1:Mirror | H |
| M5 | mirror | mirror | v1:Mirror | H |
| delay_M2 | "M2" corner mirror in Delay Stage | mirror | v1:Mirror | H |
| delay_M3 | "M3" corner mirror in Delay Stage | mirror | v1:Mirror | H |
| delay_body | "Delay Stage" translation-stage body (dashed box) | (decoration) | custom (stage block) | H |
| shutter | "Shutter" | filter (shutter) | custom (flag/box) | M |
| polarizer | "Polarizer" (probe) | filter | custom:filter_disc | H |
| probe_hwp | "Probe λ/2" half-wave plate | waveplate | custom:filter_disc | H |
| BS | "BS" beam splitter cube (probe in/out) | beam_splitter | custom:beam_splitter_cube | H |
| objective | "Microscope Objective" | objective | v1:Objective lens | H |
| qwp4 | "λ/4" quarter-wave plate (return path) | waveplate | custom:filter_disc | H |
| wollaston | "Wollaston Prism" (splits 2 polarizations) | prism | custom (Wollaston) / v1:Prism | H |
| M6 | mirror | mirror | v1:Mirror | H |
| M7 | mirror | mirror | v1:Mirror | H |
| bal_det | "Bal. Det." balanced detector (2 photodiodes) | detector | v1:Photodetector ×2 | H |

Coverage: **reused V1** = laser, mirrors (M1,M4-M11,delay M2/M3), Biconvex lens, Objective, Photodetector,
(Prism?). **⚠ must self-draw** = PBS/BS cubes, HWP/QWP/λ/4/polarizer discs, antenna, PM1/PM2 parabolic horns,
THz QWP prism, EO crystal + sample slabs, Wollaston prism, delay-stage body, shutter, balanced-detector body.

## OS-3 Beam trace  (R = 800 nm orange; T = THz false-color blue)
**Generation (pump, 800 nm):**
1. ti_sapph.exit → M1            (up, R)
2. M1 → HWP → PBS                (right, R; through HWP)   [HWP between M1 and PBS]
3. PBS **transmit** → M8         (right, R) [pump arm]
4. M8 → conv_lens → antenna      (down, R; focused onto the emitter)
5. antenna → PM1                 (THz emitted, T)
**THz relay (T, blue):**
6. PM1 → thz_pol1                (collimated THz, right, T)
7. thz_pol1 → M9 → thz_qwp(prism) → M10   (fold up through the THz QWP, T)
8. M10 → M11 → thz_pol2          (T)
9. thz_pol2 → PM2                (T)
10. PM2 → sample → eo_crystal    (focused THz onto sample/EO crystal, T)
**Probe (800 nm):**
11. PBS **reflect** → down → Delay Stage (delay_M2 → delay_M3 retroreflector) → up out  (R)
12. delay-out → M4 → M5          (R; routing)
13. M5 → shutter → polarizer → probe_hwp → BS   (down, R)
14. BS **transmit** → objective → eo_crystal     (right, R; probe focused into EO crystal)
15. eo_crystal → objective → BS  (return, R; probe reflects back carrying the EO signal)
16. BS **reflect** → qwp4 → wollaston             (left, R)
17. wollaston → (2 orthogonal pol beams) → M7 & M6 → bal_det   (R; balanced detection)

## OS-4 Wavelength / colour
- 800 nm → orange (visible-ish, draw orange). All pump+probe segments.
- **THz → false-color blue** (invisible far-IR; RULE 7: mark `wavelength:"false-color:THz"` / note in path).
- Arms: pump(800)=generation; probe(800)=sampling; THz=signal carrier. Polarization optics (HWP/PBS/λ4/Wollaston)
  are the physics but don't change beam colour.

## OS-5 Anchor / normal pre-list
- Mirrors: each one `mirror_surface` + normal = bisector(in,out). PBS/BS: `coating_plane`+normal + in/out ports.
- HWP/polarizers/λ4/probe_hwp/shutter: thin `input_port`/`output_port` ON the plate face (upright across beam).
- Objective: `entrance_pupil → objective_nose → sample_focus` (focus at eo_crystal).
- PM1/PM2 parabolic: treat as `mirror_surface` (curved) folding/focusing THz.
- antenna: `exit`(THz emit) ; eo_crystal/sample: `sample_surface` ; bal_det: two `input_port`.

## OS-6 Geometry / perspective
- Flat 2-D schematic; if built on the 3D table, lay everything in one plane (z=const) with folds in XY.
- Many right-angle folds. The Delay Stage is a retroreflector (lateral in/out offset).
- PM1/PM2 are off-axis parabolae (collimate / focus the THz) — orientation matters.
- THz (blue) and probe (orange) MUST overlap at the EO crystal (the whole point of EO sampling).

## OS-7 AMBIGUITY LEDGER  (resolve at checkpoint #1)
1. **Probe routing PBS→delay→M4→M5**: is the probe PBS-**reflect**(down)→Delay Stage→up→M4→M5? Or PBS→M4→down→
   Delay→back→M5? (default: PBS reflects down into the delay retroreflector, exits up to M4→M5.)
2. **PBS split assignment**: which polarization is the PUMP (→M8→antenna, transmit) vs PROBE (→delay, reflect)?
   (default: transmit=pump, reflect=probe; the HWP before PBS sets the split ratio.)
3. **Pump focus**: M8 → conv_lens → antenna, beam goes straight down? (default yes; conv_lens focuses 800 nm onto
   the antenna gap.)
4. **THz QWP fold**: thz_pol1 → M9 → up to the QWP prism → M10 → M11? i.e. M9/M10 lift the THz up through the
   prism. (default yes.)
5. **Probe λ/2 vs λ/4 placement**: is λ/4 on the RETURN (BS→λ/4→Wollaston) and Probe λ/2 on the INPUT
   (…→probe_hwp→BS)? (default yes — standard EO sampling.)
6. **EO sampling geometry**: probe goes objective→EO crystal and **reflects back** (the ← → arrows), then BS picks
   the return to the Wollaston/balanced detector? (default yes, reflective EO sampling.)
7. **Sample vs EO crystal order on the THz path**: PM2 → Sample → EO crystal (THz through sample, then EO sampled)?
   (default yes.)
8. **Build convention / style**: 3D optical-table 3/4 render (like DHM, publication look) — confirm, since this is
   drawn as a flat schematic.
9. Minor: Shutter is in the probe arm (between M5 and polarizer)? Convex-lens count (one)? PM1/PM2 are parabolic
   (vs spherical)?
