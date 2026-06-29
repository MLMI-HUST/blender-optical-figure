# Observation Sheet — TEMPLATE (Stage-0, read-only)

> Fill-in template for the Stage-0 Observation Sheet. Copy this file, rename it
> `<scene>.observation.md`, and fill every section from the (labelled) reference image **before** writing any
> spec or touching Blender. This is a read-only artifact: you only record what you SEE and what you'd ASSUME —
> you do not commit to geometry yet. The OS-7 ledger is the agenda for **human checkpoint #1**, which resolves
> the ambiguities before spec/Blender work begins. UTF-8.
>
> Each section maps 1:1 to later spec fields: OS-1→`components[].role/source`, OS-3→`beams[]`,
> OS-4→`beam.wavelength`/false-color, OS-5→`anchors[].role/normal` (see `references/SCENE_SCHEMA.md`).

---

## OS-0 Provenance & global read
- Source: <where the image came from; title as drawn, or "none — labelled component-by-component">
- **Setup type (inferred):** <one-sentence name of the architecture, e.g. "pump–probe THz-TDS with EO sampling">
- View type: <flat 2-D schematic | 3/4 render | top-down table | frontal-panel> → <what build convention it suggests; defer the decision to spec stage / checkpoint #2>
- Topology family: <pump-probe | interferometer | confocal | … ; list the distinct "radiations"/arms, one bullet each with their colour>

## OS-1 Component inventory  (role = SCENE_SCHEMA enum; conf H/M/L)
> role ∈ `laser` `lens` `objective` `mirror` `prism` `beam_splitter` `filter` `waveplate` `slm` `sample`
> `detector` `camera` `spectrometer`.  source = `v1:<asset>` (reused library) | `custom:<helper>` (self-draw) |
> `procedural:<ok.fn>`.  Mark every `custom:` row — those are the must-self-draw list.

| tag | what I see | role (enum) | conf | label (as drawn) | source (v1 / custom) | orient |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |

Coverage: **reused V1** = <list>.  **⚠ must self-draw (custom)** = <list>.

## OS-2 Recognition key  (per-role visual cues — why each tag got its role)
> One line per role you used: the visual cue that identifies it, so the call is auditable.

- laser: <cue, e.g. labelled box with λ; beam originates here>
- mirror: <cue, e.g. simple line/oval folding the beam at an angle>
- beam_splitter: <cue, e.g. cube with a diagonal, one-in / two-out>
- waveplate / filter: <cue, e.g. thin disc upright across the beam, often λ/2 or λ/4 label>
- lens / objective: <cue, e.g. biconvex symbol / barrel converging the beam>
- prism: <cue>
- sample / detector / camera / spectrometer: <cue>
- <other roles present>: <cue>

## OS-3 Beam trace  (one row per straight segment)
> behavior ∈ `transmit` `reflect` `focus` `collect` `relay` `emit`.  arm = which logical path (pump / probe /
> signal / …).  from-surface / to-surface name the surface the segment touches (becomes the anchor at spec time).
> Group rows under arm sub-headings if it helps; keep each row a single straight segment.

| id | colour | wavelength | arm | from-surface | behavior (enum) | to-surface |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |

## OS-4 Wavelength / colour inference
- <λ> nm → <colour to draw> — <which segments>.
- **IR/THz false-color:** <any invisible/≥700 nm beam> → mark `wavelength:"false-color:<λ or THz>"` (SCENE_SCHEMA RULE 7). Flag here: <yes/no, which beams>.
- Arms vs colour: <note which optics change polarization/physics but NOT beam colour, e.g. HWP/PBS/λ4/Wollaston>.

## OS-5 Anchor / normal pre-list
> Pre-name the anchors each component will own (role ∈ `exit_port` `entry_surface` `exit_surface`
> `optical_axis` `entrance_pupil` `exit_pupil` `objective_nose` `sample_focus` `sample_surface`
> `mirror_surface` `coating_plane` `entry_face` `exit_face` `reflective_face` `SLM_active_face` `input_port`
> `output_port` `slit_plane` `sensor_plane`).  Give `normal` for every folding/transmitting face.

- Mirrors: each → `mirror_surface` + normal = bisector(in, out).
- Beam-splitters: `coating_plane` + normal, plus in/out `input_port`/`output_port`.
- Thin plates (waveplate/filter/polarizer/shutter): `input_port`/`output_port` ON the plate face (very thin — do not offset by component radius, see SCENE_SCHEMA FLOAT-BEAM note).
- Objective: `entrance_pupil → objective_nose → sample_focus`.
- Laser: `exit_port` (beam leaves the port, not the housing centre).
- Detector/camera/spectrometer: terminal anchor ∈ `input_port` / `sensor_plane` / `slit_plane`.
- <component-specific notes for this scene>

## OS-6 Geometry / perspective notes
- Plane / layout: <e.g. flat 2-D — lay all parts in one plane (z=const), folds in XY>.
- Folds: <right-angle? off-axis? retroreflectors / delay stages?>.
- Curved/off-axis optics: <parabolic mirrors, focusing — orientation matters>.
- Required overlaps/coincidences: <e.g. THz and probe MUST overlap at the EO crystal>.
- Scale / proportion cues: <relative spacing, anything that constrains the build>.

## OS-7 AMBIGUITY LEDGER  (resolve at checkpoint #1)
> The human-checkpoint agenda. One row per uncertainty. "My default" is what you'll assume if unanswered;
> "what would change it" is the observation/answer that would overturn the default. Resolve all before spec.

| # | what's ambiguous | my default | what would change it |
|---|---|---|---|
|  |  |  |  |
