# PIPELINE — spec → validate → build

The semantic-layer pipeline turns a Blender-agnostic JSON description of a figure into a rendered 3D
scene, with a structural physics check in between. Write the spec once; validate it offline; then build.

## The three stages

1. **Spec** — author a JSON scene per `references/SCENE_SCHEMA.md`:
   `{components, anchors, beams, paths}`. Components carry `role` + `transform`; anchors are the real
   optical surfaces/ports on each component; beams connect `from_anchor` → `to_anchor`; paths order the
   beams and hold `physical_notes`. Map each component's `role`/`source` against
   `references/ASSET_REGISTRY.md` (library-first: reuse a V1 asset, self-draw only what V1 lacks).

2. **Validate (offline, no Blender)** — `validate_optical_scene.py` reads the spec and runs the eleven
   structural checks from SCENE_SCHEMA.md ("硬规则"): beams must connect defined anchors; reflects must
   touch a surface anchor; lens centre axis stays continuous; objectives need the full pupil chain;
   detector/camera/spectrometer beams must end on a terminal port; lasers must emit from `exit_port`;
   IR/NIR beams must be labelled false-color; reflections with a surface `normal` must obey the law of
   reflection; every beam must start at a source or a component some beam reaches (no orphan/mis-typed
   segment); thin filter/waveplate ports must sit on the plate face; a declared `source` must be
   well-formed. ERRORs fail the run; WARNs flag suspect geometry. This catches structure and reflection
   geometry *before* you spend a Blender build. It does NOT do ray tracing, diffraction, throughput, or
   material physics.

3. **Build (in Blender)** — `build_from_spec.py` (run headless under Blender) appends the role-mapped V1
   asset or self-draws the custom part for each component, orients it from the beams that touch it, draws
   every beam anchor→anchor in its wavelength colour, auto-frames a 3/4 studio rig from the anchor
   bounding box, then runs the in-Blender validator (`replica_helpers.validate_optical_scene()`) and
   renders a preview PNG. Component placement is roughed in; the beams (anchor→anchor) are exact.

The two validators are complementary: the offline one checks the semantic spec (beam endpoints = anchor
positions, so never floating); the in-Blender one checks the built geometry (whether each component's
actual size/orientation reaches its anchors).

## Commands

```
# 2. validate the spec offline (exit 1 if any ERROR)
python scripts/validate_optical_scene.py my_scene.json

# run the built-in self-test (good spec = 0 issues; bad spec = several issues)
python scripts/validate_optical_scene.py

# 3. build + render in Blender (headless)
blender -b -P scripts/build_from_spec.py -- my_scene.json [out.png] [scale]
```

`build_from_spec.py` adds the skill's `assets/` directory to `sys.path`, so `optics_kit` and
`replica_helpers` import without extra setup. Author and validate the spec first; only build once it
validates clean.

## Worked examples + regression

`references/scene_specs/` holds six worked specs (`arpl`, `coherence`, `mz`, `dhm`, `shg`, `thz_tds`) — see
its `README.md`, and `thz_tds.observation.md` for a filled Stage-0 Observation Sheet. The `make_*.py` scripts
are how those specs were AUTHORED from an image (e.g. `make_thz_tds.py` builds `thz_tds.json` and computes
every mirror normal as `normalize(out−in)`); run one to regenerate its spec and validate it in one step.

```
python scripts/make_thz_tds.py          # author a spec from code + offline-validate it
python scripts/run_all.py --no-build     # offline regression over all specs (fast)
python scripts/run_all.py                # full: offline + headless Blender build per spec
python scripts/run_all.py --save-baseline# record current counts as references/scene_specs/baseline.json
```

`run_all.py` compares each spec's counts to `baseline.json` (a spec PASSES when it MATCHES known-good, so an
intentional issue can be a green baseline rather than a perpetual FAIL); set `BLENDER_EXE` to point at your
`blender.exe`.

## Publication render — one generic renderer, data per figure

Stage 4 (the styled publication render) uses ONE generic renderer, `scripts/render_from_spec.py`, instead of a
hand-written render script per figure. The shared rig (reset / world+floor / lights / camera auto-framed to the
anchor+label union / role-mapped placement with per-id overrides / beam palette / flat floor labels / validate /
render) lives in that one file; each figure supplies only a DATA file `references/scene_specs/<name>.style.json`
(palette, labels, label offsets, per-id builder/asset overrides, grouping frames, floor/world/camera). Custom
shapes come from the promoted `replica_helpers` builders (`parabolic_mirror`, `rainbow_grating`, `grid_sample`,
`aperture_stop`, `camera_body`, `eo_slab`, `antenna_emitter`, `balanced_detector`, `group_frame`).

```
blender -b -P scripts/render_from_spec.py -- <spec.json> [out.png] [style.json]
# e.g. references/scene_specs/thz_tds.json + thz_tds.style.json (the worked example)
```

The full image→figure procedure that wraps all of this is `references/IMAGE_TO_FIGURE.md`.
