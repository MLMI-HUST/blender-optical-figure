# IMAGE_TO_FIGURE — the optical-diagram image → Blender figure methodology

The canonical procedure for turning an **optical-path image** (or a textual setup description) into an
optically-correct, faithful Blender figure. It is a **6-stage gated loop**: never advance past a gate until it
passes. The semantic spine is the JSON scene spec (`SCENE_SCHEMA.md`); the validators are the gates.

> Why a spec, not free-hand modelling: a layer of Blender-decoupled semantics (`components / anchors / beams /
> paths`) lets a script check the physics **before** any geometry exists, and again **after** the build. The
> image becomes a spec; the spec becomes a figure; both validators must read green.

---

## The 6 stages and 4 gates

```
(0) OBSERVE  →  Observation Sheet   ───────────────[ HUMAN CHECKPOINT #1: topology-confirm ]
(1) SPEC     →  author JSON spec    ──── GATE 1: offline validate (validate_optical_scene.py, ERROR==0)
(2) BUILD    →  build_from_spec.py  ──── GATE 2: in-Blender validate (rh.validate_optical_scene())
(3) COMPARE  →  preview render      ──── GATE 3: render vs reference image (list deltas, fix, re-render)
(4) STYLE    →  style/variant sweep ──[ HUMAN CHECKPOINT #2: style-lock ]── GATE 4: style render clean
(5) DELIVER  →  final + regression  ──[ HUMAN CHECKPOINT #3: deliverable-accept ]── run_all.py all PASS
```

Each gate is a hard stop. A failed gate sends you back one stage, never forward.

---

## Stage 0 — OBSERVE → Observation Sheet

Read the reference image carefully and write a **read-only, pre-spec** Observation Sheet (Markdown, UTF-8) per
`OBSERVATION_SHEET_TEMPLATE.md`. Measure proportions; do not guess. The sheet records, by section:

- **Provenance & global read** — source, inferred setup type, view type (flat 2-D schematic vs 3/4 render),
  topology family, and the distinct "radiations" (e.g. 800 nm vs THz).
- **Component inventory** — one row per element: `tag | what I see | role (SCENE_SCHEMA enum) | source
  (v1:/custom:/procedural:) | confidence (H/M/L)`. Mark explicitly which devices are **reused V1** vs **must
  self-draw** (consult `ASSET_REGISTRY.md`).
- **Beam trace** — the ordered light path, colour-coded per wavelength.
- **Wavelength / colour** — visible → perceptual colour; invisible NIR/IR/THz → false-color (declare it now).
- **Anchor / normal pre-list** — which anchor roles each device needs; mirrors get `normal = bisector(in,out)`.
- **Geometry / perspective** — plane(s), fold angles, retroreflectors, where beams must overlap.
- **Ambiguity ledger** — every uncertainty (routing, split assignment, plate placement, build style) with a
  stated default. **This ledger is the agenda for Checkpoint #1.**

### → HUMAN CHECKPOINT #1 (topology-confirm)
Present the inferred topology and the ambiguity ledger to the user. Resolve every L/M-confidence row and every
ledger item (which arm is pump vs probe, fold order, sample-vs-crystal order, build convention) **before**
writing any spec. Do not author JSON against unconfirmed topology.

---

## Stage 1 — SPEC → author the JSON spec → GATE 1

Translate the confirmed Observation Sheet into a JSON spec per `SCENE_SCHEMA.md`:
`{"components":[…], "anchors":[…], "beams":[…], "paths":[…]}` (UTF-8).

- **Components** carry `id`, `role`, `source`, `transform.loc`, and their owned `anchors`.
- **Anchors** are the real optical surfaces/ports on each device — `position`, optional `normal`,
  `aperture_or_size`. Place thin-device ports (filters, waveplates) **on the device face**, not offset by a
  fake radius (otherwise the in-Blender validator reports FLOAT-BEAM — see `GOTCHAS.md`).
- **Beams** must each have `from_anchor` **and** `to_anchor`, a `wavelength` (number, or `"false-color:…"`),
  and a `behavior` (`transmit/reflect/focus/collect/relay/emit`).
- **Paths** are ordered beam-id lists with `physical_notes` (mechanism, wavelengths, false-color declaration).

Prefer building the spec from a small generator script (like `make_thz_tds.py`): lay components on a
rectilinear grid so folds are clean 90°, and **compute mirror normals automatically** as
`normalize(out_dir − in_dir)` (bisector of incoming and outgoing beam directions); only beam-splitter coating
normals are set manually. The script ends by calling the validator's `check`/`report` on the spec it wrote.

### GATE 1 — offline structural validation
```
python scripts/validate_optical_scene.py <spec.json>     # exit 1 if any ERROR
```
`validate_optical_scene.py` runs **8 structural rules** (no Blender, no ray tracing). The pass condition is
**ERROR == 0** (warnings are advisory, but resolve them too for a clean baseline):

1. **BEAM-ANCHOR** — every beam has a `from_anchor` and `to_anchor`, both referencing a defined anchor (no
   floating endpoints).
2. **REFLECT-SURFACE** — a `reflect` segment touches a `mirror_surface` / `coating_plane` / `prism_face` /
   `reflective_face` / `SLM_active_face` anchor.
3. **LENS-AXIS** — beams in/out of a `lens` keep a continuous centre axis (a lens changes width, not the axis;
   >~10° kink warns).
4. **OBJECTIVE-CHAIN** — an `objective` has `entrance_pupil → (objective_nose|exit_pupil) → sample_focus`.
5. **DETECTOR-PORT** — a beam into a `detector`/`camera`/`spectrometer` ends at `input_port` / `sensor_plane`
   / `slit_plane`.
6. **LASER-EXIT** — a beam leaving a `laser` starts at its `exit_port` (not the housing centre).
7. **IR-FALSECOLOR** — a beam with `wavelength ≥ 700 nm` (or an invisible/IR/THz string) is labelled
   false-color, in the `wavelength` field or the path's `physical_notes`.
8. **REFLECT-ANGLE** — for a `reflect` segment whose surface anchor has a `normal` and an incoming beam, the
   outgoing direction must satisfy `out ≈ reflect(in, normal)` (>~20° off warns). Writing `normal` on a
   mirror/coating anchor enables this geometric check; omit it (or end at a port) to skip.

If a rule fails, fix the spec (or the topology, looping back through Checkpoint #1 if the fault is conceptual)
and re-validate. Do not build until ERROR == 0.

---

## Stage 2 — BUILD → build_from_spec.py → GATE 2

```
blender -b -P scripts/build_from_spec.py -- <spec.json> [out.png]
```
`build_from_spec.py` reads the spec and, for each component, **appends the role-mapped V1 asset** (laser, lens,
objective, mirror, prism, camera, detector) or **self-draws the custom part** via `replica_helpers`
(beam-splitter cube, filter/waveplate disc, sample/crystal slab, spectrometer body). Component **orientation is
inferred from the beams that touch it** — a mirror's normal bisects its in/out beams; an inline optic's axis
follows the beam. It then draws **every beam anchor→anchor** with its wavelength colour. Component scale/pose is
a rough placement; the **beams (anchor→anchor) are exact** — they carry the light-path information.

### GATE 2 — in-Blender structural validation
The build script calls `rh.validate_optical_scene()` (the **live-scene** heuristic check, distinct from the
offline one). It scans the built geometry for the recurring physical bugs — **EMISSION-CLIP** (a coloured glow
clipped to white), **FLAT-FILTER** (a filter/waveplate lying flat instead of standing across the beam), and
**FLOAT-BEAM** (a beam end not on any device surface — usually a thin-device anchor placed off the face). The
two validators are complementary: offline checks structure + reflection geometry on anchor positions; in-Blender
checks whether the device's actual size/orientation reaches its anchors. Fix everything reported, then proceed.

---

## Stage 3 — COMPARE → preview render → GATE 3

Render a low-sample preview and **Read it next to the reference image**. List concrete deltas — position, size,
orientation, colour, beam path, fold direction, missing/extra parts — fix them in the spec or the build, and
re-render. **Never skip the side-by-side visual comparison**; geometry passing both validators can still look
wrong. The gate passes when the render reproduces the reference's layout, proportions, and beam path.

---

## Stage 4 — STYLE → style/variant sweep → GATE 4

Promote the verified spec to a **publication render script** (like `render_thz_tds.py`): a dark studio look,
true-to-wavelength false-color beams (orange for 800 nm NIR, blue for THz — keep beam `strength` low so colours
stay true, not washed to white), per-device custom builders for parts V1 lacks (parabolic mirror, antenna,
EO/sample slab, balanced detector, delay-stage body, grouping frames for the reference's dashed boxes), and flat
on-floor labels. Sweep style variants (flat-schematic / chrome / realistic-3/4) as needed.

### → HUMAN CHECKPOINT #2 (style-lock)
Show the style candidates; let the user pick the look, beam palette, label placement, and camera framing before
committing to the final high-res pass.

### GATE 4 — style render clean
The render script also ends with `rh.validate_optical_scene()` — the styled scene must still read clean (custom
builders and grouping frames must not be emissive, or they get mis-classified as beams). Re-run after styling.

---

## Stage 5 — DELIVER → final + regression

Produce the final high-res render (PNG) and the editable `.blend` into `deliverables/`. Then **lock the spec
into the regression baseline**.

### → HUMAN CHECKPOINT #3 (deliverable-accept)
Present the final figure for sign-off before archiving and committing it as a baseline.

### Regression
```
python scripts/run_all.py            # every spec: offline validate + Blender build + in-Blender validate → PASS/FAIL
python scripts/run_all.py --no-build # offline only (fast)
```
The new spec joins the others; all must report **PASS** (offline 0 error / build 0 issues). Re-run `run_all.py`
after any rule or spec change — if a previously-green spec starts failing, you introduced a regression.

---

## Key principles (carry through every stage)

- **Asset-library-first.** Reuse a V1 component whenever one exists; self-draw only what V1 genuinely lacks,
  and log each custom part. Role→asset and the must-self-draw list are in `ASSET_REGISTRY.md`.
- **Every beam on a named anchor.** A beam connects two real surfaces/ports — never floats in front of a
  device. Folds happen *on* a surface (mirror, coating plane, prism face), never in mid-air.
- **Mirror normal = normalize(out − in), computed automatically.** Let the spec generator derive each mirror's
  normal from its incoming/outgoing beam directions; set only beam-splitter/PBS coating normals by hand. This
  is what makes the offline reflection-law check (rule 8) meaningful.
- **The 8 offline rules are the contract.** Author the spec to satisfy them by construction (reflect off
  surfaces, lens axis straight, objective pupil chain, detector at a port, laser from exit_port, IR labelled).
- **False-color for invisible light.** Any NIR/IR/THz (≥700 nm or invisible) beam is drawn in false-color and
  declared in the path notes — both because the physics demands it and because rule 7 enforces it.

---

## Worked example — THz-TDS / EO-sampling pump-probe

A full run of this loop (31 components, 13 folds) lives in the project:

1. **Stage 0** — `references/scene_specs/thz_tds.observation.md`: inferred THz-TDS topology, the 32-row
   component inventory, the 800 nm-vs-THz beam trace, and an 8-item ambiguity ledger resolved at Checkpoint #1.
2. **Stage 1** — `scripts/make_thz_tds.py`: authors `references/scene_specs/thz_tds.json` on a rectilinear
   grid, auto-computes mirror normals as `normalize(out − in)`, then offline-validates → 0 error (GATE 1).
3. **Stages 2–5** — `scripts/render_thz_tds.py`: publication render (orange 800 nm NIR + blue THz false-color,
   custom parabolic mirrors / antenna / EO slab / balanced detector / delay-stage body), ending in the
   in-Blender validator; delivered to `deliverables/thz_tds.png`.

See `references/scene_specs/README.md` for the spec/build/run-all commands and the current all-PASS baseline.

---

## Sibling references
- `OBSERVATION_SHEET_TEMPLATE.md` — the Stage-0 sheet structure (sections OS-0…OS-7).
- `SCENE_SCHEMA.md` — the component/anchor/beam/path semantics and the 8 hard rules (validator source of truth).
- `ASSET_REGISTRY.md` — V1 role→asset, recommended scale/orientation, and the must-self-draw list.
- `GOTCHAS.md` — Blender-5.1 + MCP traps (render timeout, emission clip, flat filters, off-face anchors → FLOAT-BEAM).
