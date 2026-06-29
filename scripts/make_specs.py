"""Build JSON scene specs (per SCENE_SCHEMA.md) for the three reference setups and validate them as a
regression baseline. Writes references/scene_specs/{arpl,coherence,shg}.json and runs the offline validator."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from validate_optical_scene import check, report

OUT = os.path.join(os.path.dirname(HERE), "references", "scene_specs")
os.makedirs(OUT, exist_ok=True)

def C(id, role, loc, anchors): return {"id": id, "role": role, "transform": {"loc": loc}, "anchors": anchors}
def A(id, cid, role, pos, **kw): d = {"id": id, "component_id": cid, "role": role, "position": pos}; d.update(kw); return d
def B(id, wl, fr, to, beh): return {"id": id, "wavelength": wl, "from_anchor": fr, "to_anchor": to, "behavior": beh}

# ---------------- ARPL ----------------
ARPL = {
 "components": [
   C("src", "laser", [-23, 13, 2], ["src.exit"]),
   C("lensE", "lens", [-6.3, 13, 2], ["lensE.in", "lensE.out", "lensE.axis"]),
   C("bs", "beam_splitter", [0, 13, 2], ["bs.negX", "bs.coat", "bs.negY", "bs.posX"]),
   C("obj", "objective", [0, 6, 2], ["obj.pupil", "obj.nose", "obj.focus"]),
   C("sample", "sample", [0, 0, 2], ["sample.surf"]),
   C("filter", "filter", [7, 13, 2], ["filter.in", "filter.out"]),
   C("lens2", "lens", [13.2, 13, 2], ["lens2.in", "lens2.out"]),
   C("lens3", "lens", [19.2, 13, 2], ["lens3.in", "lens3.out"]),
   C("spectro", "spectrometer", [29, 18, 2], ["spectro.slit"]),
 ],
 "anchors": [
   A("src.exit", "src", "exit_port", [-21, 13, 2]),
   A("lensE.in", "lensE", "entry_surface", [-7, 13, 2]), A("lensE.out", "lensE", "exit_surface", [-5.6, 13, 2]), A("lensE.axis", "lensE", "optical_axis", [-6.3, 13, 2]),
   A("bs.negX", "bs", "input_port", [-1.95, 13, 2]), A("bs.coat", "bs", "coating_plane", [0, 13, 2], normal=[0.707, 0.707, 0]),
   A("bs.negY", "bs", "output_port", [0, 11, 2]), A("bs.posX", "bs", "output_port", [1.95, 13, 2]),
   A("obj.pupil", "obj", "entrance_pupil", [0, 7.5, 2]), A("obj.nose", "obj", "objective_nose", [0, 4.5, 2]), A("obj.focus", "obj", "sample_focus", [0, 0, 2]),
   A("sample.surf", "sample", "sample_surface", [0, 0, 2]),
   A("filter.in", "filter", "input_port", [6.9, 13, 2]), A("filter.out", "filter", "output_port", [7.1, 13, 2]),
   A("lens2.in", "lens2", "entry_surface", [12.6, 13, 2]), A("lens2.out", "lens2", "exit_surface", [13.8, 13, 2]),
   A("lens3.in", "lens3", "entry_surface", [18.6, 13, 2]), A("lens3.out", "lens3", "exit_surface", [19.8, 13, 2]),
   A("spectro.slit", "spectro", "slit_plane", [24, 13, 2]),
 ],
 "beams": [
   B("exc1", 532, "src.exit", "lensE.in", "transmit"),
   B("exc2", 532, "lensE.out", "bs.negX", "transmit"),
   B("inc", 532, "bs.coat", "obj.pupil", "reflect"),
   B("inc_focus", 532, "obj.nose", "obj.focus", "focus"),
   B("emit", 532, "obj.focus", "obj.nose", "collect"),
   B("em_up", 532, "obj.pupil", "bs.negY", "collect"),
   B("em_x", 532, "bs.posX", "filter.in", "transmit"),
   B("em_f2", 532, "filter.out", "lens2.in", "relay"),
   B("em_focus", 532, "lens2.out", "lens3.in", "relay"),
   B("em_slit", 532, "lens3.out", "spectro.slit", "relay"),
 ],
 "paths": [{"id": "arpl", "segments": ["exc1", "exc2", "inc", "inc_focus", "emit", "em_up", "em_x", "em_f2", "em_focus", "em_slit"],
            "physical_notes": "532 nm; reflect on bs coating_plane; 4f relay images the objective back focal plane (angle) onto the slit."}],
}

# ---------------- coherence (ARPL front end, no spectrometer; BS2 -> mirror/prism -> vertical relay -> CCD) ----------------
COH = {
 "components": [
   C("src", "laser", [-23, 13, 2], ["src.exit"]),
   C("lensE", "lens", [-6.3, 13, 2], ["lensE.in", "lensE.out"]),
   C("bs", "beam_splitter", [0, 13, 2], ["bs.negX", "bs.coat", "bs.negY", "bs.posX"]),
   C("obj", "objective", [0, 6, 2], ["obj.pupil", "obj.nose", "obj.focus"]),
   C("sample", "sample", [0, 0, 2], ["sample.surf"]),
   C("filter", "filter", [7, 13, 2], ["filter.in", "filter.out"]),
   C("lens2", "lens", [13.2, 13, 2], ["lens2.in", "lens2.out"]),
   C("lens3", "lens", [19.2, 13, 2], ["lens3.in", "lens3.out"]),
   C("bs2", "beam_splitter", [26, 13, 2], ["bs2.negX", "bs2.coat", "bs2.posX"]),
   C("mirror", "mirror", [34, 13, 2], ["mirror.surf"]),
   C("prism", "prism", [26, 5, 2], ["prism.entry", "prism.reflect", "prism.exit"]),
   C("lens4", "lens", [26, 20, 2], ["lens4.in", "lens4.out"]),
   C("lens5", "lens", [26, 25, 2], ["lens5.in", "lens5.out"]),
   C("ccd", "camera", [26, 28, 2], ["ccd.sensor"]),
 ],
 "anchors": [
   A("src.exit", "src", "exit_port", [-21, 13, 2]),
   A("lensE.in", "lensE", "entry_surface", [-7, 13, 2]), A("lensE.out", "lensE", "exit_surface", [-5.6, 13, 2]),
   A("bs.negX", "bs", "input_port", [-1.95, 13, 2]), A("bs.coat", "bs", "coating_plane", [0, 13, 2], normal=[0.707, 0.707, 0]),
   A("bs.negY", "bs", "output_port", [0, 11, 2]), A("bs.posX", "bs", "output_port", [1.95, 13, 2]),
   A("obj.pupil", "obj", "entrance_pupil", [0, 7.5, 2]), A("obj.nose", "obj", "objective_nose", [0, 4.5, 2]), A("obj.focus", "obj", "sample_focus", [0, 0, 2]),
   A("sample.surf", "sample", "sample_surface", [0, 0, 2]),
   A("filter.in", "filter", "input_port", [6.9, 13, 2]), A("filter.out", "filter", "output_port", [7.1, 13, 2]),
   A("lens2.in", "lens2", "entry_surface", [12.6, 13, 2]), A("lens2.out", "lens2", "exit_surface", [13.8, 13, 2]),
   A("lens3.in", "lens3", "entry_surface", [18.6, 13, 2]), A("lens3.out", "lens3", "exit_surface", [19.8, 13, 2]),
   A("bs2.negX", "bs2", "input_port", [24, 13, 2]), A("bs2.coat", "bs2", "coating_plane", [26, 13, 2], normal=[0.707, 0.707, 0]), A("bs2.posX", "bs2", "output_port", [28, 13, 2]),
   A("mirror.surf", "mirror", "mirror_surface", [33.8, 13, 2], normal=[-1, 0, 0]),
   A("prism.entry", "prism", "entry_face", [26, 6.5, 2]), A("prism.reflect", "prism", "reflective_face", [26, 5, 2]), A("prism.exit", "prism", "exit_face", [26, 4, 2]),
   A("lens4.in", "lens4", "entry_surface", [26, 19.4, 2]), A("lens4.out", "lens4", "exit_surface", [26, 20.6, 2]),
   A("lens5.in", "lens5", "entry_surface", [26, 24.4, 2]), A("lens5.out", "lens5", "exit_surface", [26, 25.6, 2]),
   A("ccd.sensor", "ccd", "sensor_plane", [26, 26.4, 2]),
 ],
 "beams": [
   B("exc1", 532, "src.exit", "lensE.in", "transmit"), B("exc2", 532, "lensE.out", "bs.negX", "transmit"),
   B("inc", 532, "bs.coat", "obj.pupil", "reflect"), B("inc_focus", 532, "obj.nose", "obj.focus", "focus"),
   B("emit", 532, "obj.focus", "obj.nose", "collect"), B("em_up", 532, "obj.pupil", "bs.negY", "collect"),
   B("em_x", 532, "bs.posX", "filter.in", "transmit"), B("em_f2", 532, "filter.out", "lens2.in", "relay"),
   B("em_focus", 532, "lens2.out", "lens3.in", "relay"), B("em_bs2", 532, "lens3.out", "bs2.negX", "relay"),
   B("ref_out", 532, "bs2.posX", "mirror.surf", "transmit"), B("ref_back", 532, "mirror.surf", "bs2.posX", "reflect"),
   B("prism_arm", 532, "bs2.coat", "prism.entry", "reflect"),
   B("vert1", 532, "bs2.coat", "lens4.in", "relay"), B("vert_focus", 532, "lens4.out", "lens5.in", "relay"),
   B("vert_ccd", 532, "lens5.out", "ccd.sensor", "relay"),
 ],
 "paths": [{"id": "coherence", "segments": ["exc1", "exc2", "inc", "emit", "em_up", "em_x", "em_f2", "em_focus", "em_bs2", "ref_out", "ref_back", "prism_arm", "vert1", "vert_focus", "vert_ccd"],
            "physical_notes": "532 nm; BS2 interferometer (mirror reference + prism arm) recombined into a vertical imaging relay onto the CCD sensor plane."}],
}

# ---------------- SHG + interferometer ----------------
SHG = {
 "components": [
   C("laser", "laser", [-24, 0, 2], ["laser.exit"]),
   C("crystal", "sample", [-15, 0, 2], ["crystal.in", "crystal.out"]),
   C("lens", "lens", [-11, 0, 2], ["lens.in", "lens.out"]),
   C("bluecube", "beam_splitter", [-4, 0, 2], ["blue.negX", "blue.coat", "blue.posX"]),
   C("prism", "prism", [3, 0, 2], ["prism.entry", "prism.exit"]),
   C("magenta", "filter", [10, 0, 2], ["mag.in", "mag.out"]),
   C("greencam", "camera", [16, 0, 2], ["greencam.sensor"]),
   C("bsplate", "beam_splitter", [-4, 10, 2], ["bsp.coat"]),
   C("mirror", "mirror", [-4, 16, 2], ["mirror.surf"]),
   C("waveplate", "waveplate", [-11, 16, 2], ["wp.in", "wp.out"]),
   C("detector", "detector", [-18, 16, 2], ["det.in"]),
   C("yellow", "filter", [4, 10, 2], ["yel.in", "yel.out"]),
   C("topcam", "camera", [11, 10, 2], ["topcam.sensor"]),
 ],
 "anchors": [
   A("laser.exit", "laser", "exit_port", [-21, 0, 2]),
   A("crystal.in", "crystal", "input_port", [-15.6, 0, 2]), A("crystal.out", "crystal", "output_port", [-14.4, 0, 2]),
   A("lens.in", "lens", "entry_surface", [-11.6, 0, 2]), A("lens.out", "lens", "exit_surface", [-10.4, 0, 2]),
   A("blue.negX", "bluecube", "input_port", [-5.5, 0, 2]), A("blue.coat", "bluecube", "coating_plane", [-4, 0, 2], normal=[0.707, 0.707, 0]), A("blue.posX", "bluecube", "output_port", [-2.5, 0, 2]),
   A("prism.entry", "prism", "entry_face", [1.5, 0, 2]), A("prism.exit", "prism", "exit_face", [4.5, 0, 2]),
   A("mag.in", "magenta", "input_port", [9.9, 0, 2]), A("mag.out", "magenta", "output_port", [10.1, 0, 2]),
   A("greencam.sensor", "greencam", "sensor_plane", [14.5, 0, 2]),
   A("bsp.coat", "bsplate", "coating_plane", [-4, 10, 2], normal=[0.707, -0.707, 0]),
   A("mirror.surf", "mirror", "mirror_surface", [-4, 16, 2], normal=[-0.707, -0.707, 0]),
   A("wp.in", "waveplate", "input_port", [-10.7, 16, 2]), A("wp.out", "waveplate", "output_port", [-11.3, 16, 2]),
   A("det.in", "detector", "input_port", [-17.8, 16, 2]),
   A("yel.in", "yellow", "input_port", [3.5, 10, 2]), A("yel.out", "yellow", "output_port", [4.5, 10, 2]),
   A("topcam.sensor", "topcam", "sensor_plane", [9.5, 10, 2]),
 ],
 "beams": [
   B("red", 633, "laser.exit", "crystal.in", "transmit"),
   B("g1", 532, "crystal.out", "lens.in", "transmit"), B("g2", 532, "lens.out", "blue.negX", "transmit"),
   B("g_prism", 532, "blue.posX", "prism.entry", "transmit"), B("g_mag", 532, "prism.exit", "mag.in", "relay"),
   B("g_cam", 532, "mag.out", "greencam.sensor", "relay"),
   B("g_up", 532, "blue.coat", "bsp.coat", "reflect"),
   B("a_mir", 532, "bsp.coat", "mirror.surf", "relay"), B("a_det1", 532, "mirror.surf", "wp.in", "reflect"), B("a_det2", 532, "wp.out", "det.in", "relay"),
   B("a_cam", 532, "bsp.coat", "yel.in", "reflect"), B("a_cam2", 532, "yel.out", "topcam.sensor", "relay"),
 ],
 "paths": [{"id": "shg", "segments": ["red", "g1", "g2", "g_prism", "g_mag", "g_cam", "g_up", "a_mir", "a_det1", "a_det2", "a_cam", "a_cam2"],
            "physical_notes": "Red 633 fundamental -> SHG green 532 at crystal; blue cube + plate BS network to two cameras + detector. All visible (no IR)."}],
}

for name, spec in [("arpl", ARPL), ("coherence", COH), ("shg", SHG)]:
    p = os.path.join(OUT, name + ".json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    print("\n=====", name, "=====")
    report(check(spec), name + ".json")
