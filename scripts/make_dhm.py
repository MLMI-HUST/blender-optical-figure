"""Build a JSON scene spec for the digital-holographic / interference microscope (the labelled reference)
and offline-validate it.

Sample arm (RED 660): laser diode -> BS1(transmit) -> mirror2 -> mirror1 -> 2-axis galvo -> lens1 ->
   condenser_in -> sample(grid) -> condenser_out -> BS2 -> lens3 -> camera.
Reference arm (BLUE 470): BS1(reflect down) -> mirror3 -> grating(disperse) -> lens2 -> spatial filter ->
   BS2 -> lens3 -> camera. Both arms recombine at BS2 and image onto the camera (red+blue).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from validate_optical_scene import check, report

def C(id, role, loc, anchors): return {"id": id, "role": role, "transform": {"loc": loc}, "anchors": anchors}
def A(id, cid, role, pos, **kw): d = {"id": id, "component_id": cid, "role": role, "position": pos}; d.update(kw); return d
def B(id, wl, fr, to, beh): return {"id": id, "wavelength": wl, "from_anchor": fr, "to_anchor": to, "behavior": beh}
R, U = 660, 470   # red sample arm, blue reference arm

DHM = {
 "components": [
   C("laser", "laser", [-22, 4, 2], ["laser.exit"]),
   C("bs1", "beam_splitter", [-14, 4, 2], ["bs1.in", "bs1.coat", "bs1.out"]),
   C("mirror2", "mirror", [-6, 4, 2], ["mirror2.surf"]),
   C("mirror1", "mirror", [-6, 16, 2], ["mirror1.surf"]),
   C("galvo", "mirror", [10, 16, 2], ["galvo.surf"]),
   C("lens1", "lens", [10, 11, 2], ["lens1.in", "lens1.out"]),
   C("cond_in", "lens", [10, 7, 2], ["cond_in.in", "cond_in.out"]),
   C("sample", "sample", [10, 4, 2], ["sample.surf"]),
   C("cond_out", "lens", [10, 1, 2], ["cond_out.in", "cond_out.out"]),
   C("bs2", "beam_splitter", [10, -6, 2], ["bs2.top", "bs2.coat", "bs2.left", "bs2.out"]),
   C("lens3", "lens", [16, -6, 2], ["lens3.in", "lens3.out"]),
   C("camera", "camera", [21, -6, 2], ["camera.in"]),
   C("mirror3", "mirror", [-14, -6, 2], ["mirror3.surf"]),
   C("grating", "prism", [-8, -6, 2], ["grating.entry", "grating.exit"]),
   C("lens2", "lens", [-2, -6, 2], ["lens2.in", "lens2.out"]),
   C("sf2", "filter", [3, -6, 2], ["sf2.in", "sf2.out"]),
 ],
 "anchors": [
   A("laser.exit", "laser", "exit_port", [-19, 4, 2]),
   A("bs1.in", "bs1", "input_port", [-15.5, 4, 2]),
   A("bs1.coat", "bs1", "coating_plane", [-14, 4, 2], normal=[-0.707, -0.707, 0]),
   A("bs1.out", "bs1", "output_port", [-12.5, 4, 2]),
   A("mirror2.surf", "mirror2", "mirror_surface", [-6, 4, 2], normal=[-0.707, 0.707, 0]),
   A("mirror1.surf", "mirror1", "mirror_surface", [-6, 16, 2], normal=[0.707, -0.707, 0]),
   A("galvo.surf", "galvo", "mirror_surface", [10, 16, 2], normal=[-0.707, -0.707, 0]),
   A("lens1.in", "lens1", "entry_surface", [10, 11.6, 2]), A("lens1.out", "lens1", "exit_surface", [10, 10.4, 2]),
   A("cond_in.in", "cond_in", "entry_surface", [10, 7.8, 2]), A("cond_in.out", "cond_in", "exit_surface", [10, 6.2, 2]),
   A("sample.surf", "sample", "sample_surface", [10, 4, 2]),
   A("cond_out.in", "cond_out", "entry_surface", [10, 1.8, 2]), A("cond_out.out", "cond_out", "exit_surface", [10, 0.2, 2]),
   A("bs2.top", "bs2", "input_port", [10, -4.5, 2]),
   A("bs2.coat", "bs2", "coating_plane", [10, -6, 2], normal=[0.707, 0.707, 0]),
   A("bs2.left", "bs2", "input_port", [8.5, -6, 2]), A("bs2.out", "bs2", "output_port", [11.5, -6, 2]),
   A("lens3.in", "lens3", "entry_surface", [15.4, -6, 2]), A("lens3.out", "lens3", "exit_surface", [16.6, -6, 2]),
   A("camera.in", "camera", "sensor_plane", [19.5, -6, 2]),
   A("mirror3.surf", "mirror3", "mirror_surface", [-14, -6, 2], normal=[0.707, 0.707, 0]),
   A("grating.entry", "grating", "entry_face", [-8.6, -6, 2]), A("grating.exit", "grating", "exit_face", [-7.4, -6, 2]),
   A("lens2.in", "lens2", "entry_surface", [-2.6, -6, 2]), A("lens2.out", "lens2", "exit_surface", [-1.4, -6, 2]),
   A("sf2.in", "sf2", "input_port", [2.4, -6, 2]), A("sf2.out", "sf2", "output_port", [3.6, -6, 2]),
 ],
 "beams": [
   # --- sample arm (red 660) ---
   B("b_in", R, "laser.exit", "bs1.in", "transmit"),
   B("b_s1", R, "bs1.out", "mirror2.surf", "transmit"),
   B("b_s2", R, "mirror2.surf", "mirror1.surf", "reflect"),
   B("b_s3", R, "mirror1.surf", "galvo.surf", "reflect"),
   B("b_s4", R, "galvo.surf", "lens1.in", "reflect"),
   B("b_s5", R, "lens1.out", "cond_in.in", "relay"),
   B("b_s6", R, "cond_in.out", "sample.surf", "focus"),
   B("b_s7", R, "sample.surf", "cond_out.in", "collect"),
   B("b_s8", R, "cond_out.out", "bs2.top", "relay"),
   B("b_s9", R, "bs2.coat", "lens3.in", "reflect"),
   B("b_s10", R, "lens3.out", "camera.in", "relay"),
   # --- reference arm (blue 470) ---
   B("b_r1", U, "bs1.coat", "mirror3.surf", "reflect"),
   B("b_r2", U, "mirror3.surf", "grating.entry", "reflect"),
   B("b_r3", U, "grating.exit", "lens2.in", "relay"),
   B("b_r4", U, "lens2.out", "sf2.in", "relay"),
   B("b_r5", U, "sf2.out", "bs2.left", "transmit"),
   B("b_r6", U, "bs2.out", "lens3.in", "transmit"),
   B("b_r7", U, "lens3.out", "camera.in", "relay"),
 ],
 "paths": [
   {"id": "sample_arm", "segments": ["b_in", "b_s1", "b_s2", "b_s3", "b_s4", "b_s5", "b_s6", "b_s7", "b_s8", "b_s9", "b_s10"],
    "physical_notes": "660 nm sample arm: BS1 transmits to a fold train (mirror2->mirror1->2-axis galvo) then down a microscope column lens1->condenser_in->sample(grid)->condenser_out->BS2(reflect)->lens3->camera."},
   {"id": "reference_arm", "segments": ["b_r1", "b_r2", "b_r3", "b_r4", "b_r5", "b_r6", "b_r7"],
    "physical_notes": "470 nm reference arm: BS1 reflects down to mirror3->grating(dispersion)->lens2->spatial filter->BS2(transmit)->lens3->camera. Recombines with the sample arm at BS2; camera records the red+blue interferogram."},
 ],
}

OUT = os.path.join(os.path.dirname(HERE), "references", "scene_specs", "dhm.json")
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(DHM, f, ensure_ascii=False, indent=1)
print("wrote", OUT)
report(check(DHM), "dhm.json")
