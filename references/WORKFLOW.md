# WORKFLOW — building an optical-path figure

The discipline that makes this work: **detect the library first, reuse its parts, and render-and-compare at
every step.** Do not advance a step until its render matches intent.

## Step 0 — Connect & load
- `get_scene_info` to confirm the `blender` MCP is live. If not, ask the user to open Blender and connect.
- `sys.path.append(<skill>/assets)`, `import optics_kit as ok`, `importlib.reload(ok)`.
- `ok.detect_asset_library()` → confirms the bundled `.blend` (or a user-supplied one) and prints components.
- `ok.reset_scene()` (clears scene; you override engine/style next).

## Step 1 — Intent & style (AskUserQuestion)
Lock these before building (prevents wrong-direction rework):
- **Mode**: A = replicate a reference image · B = design from a textual spec · A+B = replicate then physics-complete.
- **Style**: S1 flat-schematic · S2 bright-chrome-illustration · S3 realistic-3/4-product (see STYLES.md).
- **Fidelity priority** (mode A): layout/position first, or shape detail first (decides custom-fallback effort).
- **Output**: resolution, want a saved `.blend`?, want an animation?

## Step 2 — Detect & map the library (asset-library-FIRST)
- `ok.list_pack()` → the components you MUST reuse.
- Build an element→source map from `COMPONENT_MAP.md`. For each element the figure needs:
  - library asset exists → reuse (append, scale=1). 
  - no asset → mark `CUSTOM` and plan minimal procedural geometry; **log every custom part**.
- If the user supplied their own `.blend` library, pass it: `ok.detect_asset_library(path=...)`.

## Step 3 — Parse the reference (mode A)
Produce a structured table BEFORE touching Blender. For each element record:
`name | normalized (x,y) in the image | relative size | orientation/tilt | material style`.
For each beam: `color/wavelength | start → fold(s) → end`. Also: labels (text + position), background
(white field? lavender border? dark studio?), and overall render style.
Re-open the reference image and read it carefully — measure proportions, don't guess.

## Step 4 — Scale & placement table
- **One physical scale**: 1 BU = 62.5 mm ⇒ a 0.40 BU optic = 1". **`scale=1` for every library part.**
  NEVER apply per-part scale factors — that is the #1 cause of "proportions are wrong".
- Map image px → BU with a single ratio derived from one known optic size, so spacing tracks part sizes.
- Output a placement table: `element | source(lib/custom) | (x,y,z) origin BU | orientation`.
- Keep all collimated beams at one height; only deliberate optical folds change direction.

## Step 5 — Scene setup
`ok.style_preset("S1"|"S2"|"S3")` sets engine + view-transform + world + lights + camera. Then tweak camera
to frame the placement table with ~8–10% margin. (S1/S2 frontal slight-elevation; S3 70 mm 3/4.)

## Step 6 — Build hardware (reuse library)
For each element in the placement table:
- library → `ok.append_component(name, (x,y,z), scale=1.0, rotation_deg=...)` (origin auto-recentered).
  Orientation: pack optical-axis = +Y, up = +Z → horizontal-beam optics rotate +90° about Z;
  objective points −Z via −90° about X; tilted folds per COMPONENT_MAP.
- custom (only if no asset) → minimal primitives, matching the reference; **print a ⚠ log line**.

## Step 7 — Build beams & optics (physics)
- `ok.beam(p1, p2, wavelength, r=…, r2=…)` — translucent emissive (core + halo). Color auto from λ
  (IR ≥700 nm → false-color red; caption it).
- Lens: show collimated→waist→diverging (hourglass) when focusing; constant width when collimating.
- Objective: `ok.objective_focus_cone(nose, sample, NA=…, wavelength=…)` — half-angle `asin(NA/n)` EXACT,
  cone fills the back aperture.
- Dichroic: pick transmit/reflect from geometry (straight = transmit, 90° fold = reflect). `ok.dichroic(...)`.
- Photonic chip: `ok.photonic_chip_inset(...)` (couplers, guided mode, pump pattern; add red wave packets if the reference shows them).
- Beam widths: choose so each beam clearly enters every aperture (≈10–20% of clear aperture).

## Step 8 — Labels, legend, background
- `ok.label(...)` (dark, camera-facing, low emission so glow doesn't catch them); `ok.legend([...])`.
- Mandatory captions: false-color note for IR; for quantitative figures, the size-exaggeration/NA note.

## Step 9 — Iterate (mandatory)
Render a low-sample preview (`ok.render(..., samples≤96)`), **Read it and compare to the reference
side-by-side**, list concrete deltas (position/size/orientation/color/beam path/style), fix, re-render.
Repeat until it converges. Never skip the visual comparison.

## Step 10 — Self-check & deliver
- Proportion checklist: all parts scale=1; relative sizes match reference; no oversized part.
- Optics checklist: `OPTICS_REFERENCE.md` §5 (beam-aperture, dichroic logic, NA cone, collimation, false-color, …).
- Custom-parts log: list every element NOT from the library (so the user can supply assets later).
- Final render: high-res via `scripts/headless_render.py` (MCP times out on heavy Cycles). Save `.blend`.
