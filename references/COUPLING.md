# COUPLING — device↔beam anchoring (HARD RULES, not advice)

The single most common failure of an optical-path figure is **beams drawn as decorative lines floating in
front of the components** instead of light that physically enters and leaves real device surfaces. This file
turns "respect the coupling" into **executable constraints**. Read it before drawing any beam; run the
checklist before delivering.

---

## 1. Optical anchors — every beam endpoint MUST be one of these

An **optical anchor** is a named point that lies **on a real device surface** (a library part's surface, or a
self-drawn coupling helper sitting on it). **A beam segment is illegal unless BOTH its endpoints are anchors.**
There are no free-floating beam endpoints.

| Anchor | What it is | Sits on | If the library lacks it |
|---|---|---|---|
| `laser_exit` / `laser_port` | the emitting aperture face of the laser head | `Laser source` front aperture | `coupling_port(...,kind='spot')` on the aperture |
| `lens_entry_surface` | front clear-aperture surface of a lens | `Biconvex spherical lens` front | `lens_surface_ticks(...)` mark the aperture edges |
| `lens_exit_surface` | rear clear-aperture surface of a lens | same lens, rear | `lens_surface_ticks(...)` |
| `SLM_active_face` | the reflective LCOS pixel plane (NOT the housing) | `Spatial light modulator` front face | `slm_active_face(...)` (V1 SLM has none) |
| `dichroic_coating_plane` | the 45°-tilted thin-film coating PLANE | — (no dichroic in V1) | `dichroic_plate(...)` (always custom) |
| `objective_entrance_pupil` | back aperture where the converging cone enters | `Objective lens` back | `objective_pupil_markers(entrance=…)` |
| `objective_exit_pupil` / `objective_nose` | the nose tip where light exits toward the sample | `Objective lens` nose | `objective_pupil_markers(nose=…)` |
| `sample_plane` | the surface the focus lands on | — | `sample_slide(...)` |
| `detector_input_port` | the active window/aperture of the detector | `Photodetector` window | `coupling_port(...)` on the window |

**Declaration rule:** for every beam segment you create, write a one-line comment naming its two anchors, e.g.
`# BEAM pump_1: laser_exit(PumpLaser) -> lens_entry_surface(FocusLens)`. If you cannot name both anchors, the
beam is wrong — fix the geometry, don't draw the line.

---

## 2. Device↔beam coupling checklist (verify EVERY figure, replica or original)

Run this top-to-bottom before any "done". Each item is pass/fail, not a vibe.

1. **Laser emission** — the beam starts at `laser_exit` (the aperture face), **not** the housing centre or a
   point in front of the laser.
2. **Lens entry** — the beam crosses the lens at its **aperture centre** (on the optical axis), not the rim or
   off to one side.
3. **Through the lens** — past the lens the beam only changes **width / convergence**; its **axis stays a
   straight line** (no kink, no slope). See OPTICS_REFERENCE §1 "straight-line propagation".
4. **SLM** — the SLM has an explicit `SLM_active_face`; the beam **hits that face** and only **then**
   reflects/folds. No beam folding on the housing or in mid-air beside the SLM.
5. **Dichroic** — the dichroic is a **tilted coating plane** (`dichroic_plate`), never just a glowing dot. The
   fold/transmit happens **on that plane**.
6. **Red↔green meeting point** — the red and green beams **meet exactly on the `dichroic_coating_plane`**
   (same (x,z) as the plate centre), not somewhere in free space nearby.
7. **Objective in** — the combined beam **enters `objective_entrance_pupil`** (the back aperture).
8. **Objective out** — light **exits from `objective_nose`/`objective_exit_pupil`** and converges to the
   sample. It must **not** glow from the barrel centre or side.
9. **Sample** — the focus **terminates on `sample_plane`** (a `sample_slide` if the library has none), not in
   empty space.
10. **Detector** — the return/probe beam **ends at `detector_input_port`** (the active window), not the
    detector body.
11. **Coupling spots** — there is a soft `coupling_port` at every interface above — **but** every spot sits on
    a real surface/anchor; a spot **never replaces** the device surface it marks.
12. **Collinear beams** — beams sharing an axis (e.g. combined red+green) are offset **only** by a hair in
    view-depth Y to avoid z-fighting; they are **not** drawn as physically separate paths.

If any item fails, the figure is not coupled correctly regardless of how good it looks.

---

## 3. Build order is anchors-FIRST (see SKILL.md "Correct generation order")

Anchors are defined from the **appended/scaled library parts' real surfaces** BEFORE any beam is drawn. Never
draw a beam and then nudge parts to meet it — define the anchor coordinates from the parts, then connect them.

---

## 4. Minimal worked example — pump-probe anchors & beam segments

Goal topology:
`Pump Laser → Focus Lens → SLM → Dichroic → Objective → Sample` and `Probe Laser → Dichroic → Detector`.

### 4a. Anchors (derive each from the appended part's real surface; (x,z) at component depth)
```
laser_exit(PumpLaser)            = (-0.95, 2.16)   # pump head aperture
lens_entry_surface(FocusLens)    = ( 0.85, 2.16)   # collimated rail height z=2.16
lens_exit_surface(FocusLens)     = ( 1.17, 2.16)
SLM_active_face(SLM)             = ( 3.07, 2.05)   # active face, slightly tilted
dichroic_coating_plane(Dichroic) = ( 3.07, 0.31)   # the tilted coating disc centre
objective_entrance_pupil(Obj)    = ( 3.07,-1.55)   # back aperture
objective_nose(Obj)              = ( 3.07,-2.42)   # nose tip
sample_plane(Sample)             = ( 3.07,-2.80)
laser_exit(ProbeLaser)           = (-1.40, 0.31)   # probe head aperture (red)
detector_input_port(Detector)    = (-1.40, 1.30)   # detector active window
```
Note all the **pump rail shares one height z=2.16** (straight axis); the **down-leg shares one vertical axis
x=3.07** (straight axis); red+green meet **exactly at the dichroic centre (3.07, 0.31)**.

### 4b. Beam segments — each names its two anchors, only width varies through the lens
```
# GREEN pump (532 nm), rgb≈(0.55,1.0,0.10)
# BEAM g1: laser_exit(PumpLaser) -> lens_entry_surface(FocusLens)   collimated, wide
beam("g1", (-0.95,2.16), (0.85,2.16), 0.18, 0.30, GREEN)            # widens INTO the lens
# BEAM g2: lens_exit_surface(FocusLens) -> SLM_active_face(SLM)      converges toward SLM
beam("g2", (1.17,2.16), (3.07,2.05), 0.30, 0.05, GREEN)            # narrows after the lens
# BEAM g3: SLM_active_face(SLM) -> dichroic_coating_plane(Dichroic)  folds DOWN at the SLM face
beam("g3", (3.07,2.05), (3.07,0.31), 0.05, 0.05, GREEN)            # straight vertical axis x=3.07

# RED probe (633 nm), rgb≈(1.0,0.06,0.03)
# BEAM r1: laser_exit(ProbeLaser) -> dichroic_coating_plane(Dichroic)
beam("r1", (-1.40,0.31), (3.07,0.31), 0.07, 0.07, RED)            # straight horizontal axis z=0.31
# BEAM r2 (reflected up to detector): dichroic_coating_plane -> detector_input_port(Detector)
beam("r2", (3.07,0.31), (-1.40,1.30), 0.07, 0.07, RED)           # 90° reflection ON the coating plane

# COMBINED down-leg (green transmitted + red reflected SUPERPOSED on x=3.07):
# Use combined_beam — two separate colored beams at different depths make the FRONT
# color OCCLUDE the rear (Y is the view axis) so it just looks green. combined_beam
# blends them to ORANGE. BEAM cmb: dichroic_coating_plane -> objective_entrance_pupil
combined_beam("cmb", (3.07,0.31), (3.07,-1.55), 0.06, 0.10, [GREEN, RED], y=-0.05)

# FOCUS: objective_nose -> sample_plane, converging cone + soft spot
focus_cone("focus", (3.07,-2.42), (3.07,-2.80), 0.16, (0.6,1.0,0.4))
```

### 4c. Coupling marks (one soft spot per interface; each ON its anchor)
```
coupling_port("p_laser",  (-0.95,2.16), GREEN)          # laser_exit flare
coupling_port("p_lens",   ( 1.01,2.16), (0.8,1,0.6))    # lens flare (aperture centre)
slm_active_face("slm_face",(3.07,2.05), tilt_deg=20)    # the SLM active face itself
coupling_port("p_slm",    ( 3.07,2.05), GREEN)          # SLM hit
dichroic_plate("dic",     ( 3.07,0.31), diameter=0.7, tilt_deg=45)   # the coating plane
coupling_port("p_dic",    ( 3.07,0.31), (1.0,0.6,0.3))  # transmit/reflect dot ON the plate
objective_pupil_markers("obj", (3.07,-1.55), (3.07,-2.42))           # entrance + nose rings
sample_slide("samp",      ( 3.07,-2.80))                # the sample surface
coupling_port("p_det",    (-1.40,1.30), RED)            # detector input port
```

This is the template: **parts → anchors → missing coupling helpers → beams (anchor-to-anchor) → spots →
checklist**. Every beam above names two anchors; every fold happens on a real surface; the down-leg is one
straight axis with red+green superposed; the focus terminates on the sample.
