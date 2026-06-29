# TEMPLATES — ready-to-build recipes for common optical setups

Paste-and-run starting points. Every recipe is **anchor-first** (define points on the placed parts, then draw
beams between them) and **ends with `rh.validate_optical_scene()`** — a template is "done" only when that
reports **0 issues** (it auto-catches flat filters, white-clipped glows, and beams that don't reach a part).

Common preamble (scene rig + imports) — reuse `scene_rig()`-style setup or a 3/4 table rig like the examples.
All recipes assume `import optics_kit as ok, replica_helpers as rh; rh.AUX = 1.0; ZH = 2.0` and a 3/4 camera.

---

## Michelson interferometer ✓ (verified clean by validate_optical_scene)
Laser → BS → {transmit arm → mirror, reflect arm → mirror} → recombine at BS → detector.
```python
ok.append_component("Laser source",  (-12,0,ZH), scale=4, rotation_deg=(0,0,-90)).name="Laser"
ok.append_component("Photodetector", (0,-10,ZH), scale=4, rotation_deg=(0,0,0)).name="Detector"   # faces +Y
ok.append_component("Mirror", (9,0,ZH), scale=7, rotation_deg=(0,0,90)).name="Mirror_t"   # normal ‖ X
ok.append_component("Mirror", (0,9,ZH), scale=7, rotation_deg=(0,0,0)).name="Mirror_r"    # normal ‖ Y (V1 default)
BS = rh.beam_splitter_cube("BS", (0,0,ZH), size=3.0, coat_deg=45)
def bm(p1,p2,r=0.13): ok.beam((*p1,ZH),(*p2,ZH),532,r=r,r2=r,strength=6,name="B")
bm((-9.5,0), BS['port_negX'][:2])    # laser -> BS
bm(BS['port_posX'][:2], (8.6,0))     # transmit arm -> Mirror_t  (reach the mirror FACE ≈9, not short)
bm(BS['port_posY'][:2], (0,8.6))     # reflect arm  -> Mirror_r
bm(BS['port_negY'][:2], (0,-8.5))    # recombined   -> Detector
rh.validate_optical_scene()
```
**Lessons baked in:** end-mirror normal ‖ its beam (Mirror_t needs `(0,0,90)`, Mirror_r the V1 default `(0,0,0)`);
beams must REACH the part face (a `FLOAT-BEAM` warning at ~1.2 means the beam stopped short — extend it).

## Mach–Zehnder interferometer
Laser → BS1 → two arms folded by mirrors → BS2 recombines → two output ports (detector + camera). Both fold
mirrors are 45° "/" plates (`rotation_deg=(0,0,45)`); each arm is two beams meeting ON the mirror.
```python
ok.append_component("Laser source",(-14,0,ZH),scale=4,rotation_deg=(0,0,-90)).name="Laser"
BS1=rh.beam_splitter_cube("BS1",(-6,0,ZH),size=3,coat_deg=45)
BS2=rh.beam_splitter_cube("BS2",( 6,8,ZH),size=3,coat_deg=45)
ok.append_component("Mirror",(6,0,ZH),scale=7,rotation_deg=(0,0,45)).name="MA"   # folds +X -> +Y
ok.append_component("Mirror",(-6,8,ZH),scale=7,rotation_deg=(0,0,45)).name="MB"   # folds +Y -> +X
ok.append_component("Photodetector",(14,8,ZH),scale=4,rotation_deg=(0,0,90)).name="Detector"
ok.append_component("CCD Camera",(6,16,ZH),scale=5,rotation_deg=(0,0,180)).name="Camera"
def bm(p1,p2,r=0.13): ok.beam((*p1,ZH),(*p2,ZH),633,r=r,r2=r,strength=6,name="B")
bm((-11.5,0),BS1['port_negX'][:2])              # laser -> BS1
bm(BS1['port_posX'][:2],(5.6,0)); bm((6,1.6),(6,6.5))   # arm A: BS1 -> MA -> BS2 (up)
bm(BS1['port_posY'][:2],(-6,7.6)); bm((-5.6,8),(4.5,8)) # arm B: BS1 -> MB -> BS2 (right)
bm(BS2['port_posX'][:2],(12.6,8))               # output 1 -> Detector
bm(BS2['port_posY'][:2],(6,14.5))               # output 2 -> Camera
rh.validate_optical_scene()      # then nudge any FLOAT-BEAM ends to the part faces
```

## 4f relay (Fourier / imaging relay)
Object plane → Lens1(f) — 2f — Lens2(f) → image plane. The beam fans wide at the lenses, crosses at the shared
Fourier plane between them. Straight axis; only the width varies (see OPTICS_REFERENCE on lens width profile).
```python
ok.append_component("Biconvex spherical lens",(-6,0,ZH),scale=9,rotation_deg=(0,0,90)).name="Lens1"
ok.append_component("Biconvex spherical lens",( 6,0,ZH),scale=9,rotation_deg=(0,0,90)).name="Lens2"
ok.append_component("Photodetector",(13,0,ZH),scale=4,rotation_deg=(0,0,90)).name="ImagePlane"  # or CCD Camera
def bm(p1,p2,r,r2): ok.beam((*p1,ZH),(*p2,ZH),532,r=r,r2=r2,strength=6,name="B")
bm((-12,0),(-6.3,0),0.05,0.55)   # object -> Lens1 (diverging, widening into the lens)
bm((-5.7,0),(0,0),0.55,0.06)     # Lens1 -> Fourier plane (converging to a waist)
bm((0,0),(5.7,0),0.06,0.55)      # Fourier plane -> Lens2 (diverging)
bm((6.3,0),(12,0),0.55,0.05)     # Lens2 -> image plane (converging)
rh.validate_optical_scene()
```

---

## Complex setups — start from the delivered .blend (don't rebuild from scratch)
These are already built end-to-end; open the file and tweak. Chains/anchors are in `EXAMPLE_MAPPINGS.md` and
the layout sections of `OPTICS_REFERENCE.md`.
- **Pump–probe** (dichroic, SLM, objective, photonic-chip inset) → `deliverables/pump_probe/optical_setup_v6_strict.blend`
- **Scattering-media interferometer** (PBS×2 + BS, phase-delay rhomboid blocks, fiber) → `deliverables/scattering_interferometer_v2.blend`
- **ARPL** (DBR/perovskite micro-cavity → objective → 4f → slit → spectrometer) → `deliverables/arpl_rebuild_validation.blend`
- **Coherence** (ARPL front end → BS2 → mirror/prism → vertical relay → CCD) → `deliverables/coherence_rebuild_validation.blend`
- **SHG + interferometer** (nonlinear crystal red→green → BS cube → prism/filters → cameras + detector) → `deliverables/shg_interferometer.blend`

**Rule for every template:** after building, run `rh.validate_optical_scene()` and fix what it reports before rendering.
