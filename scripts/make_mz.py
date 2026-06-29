"""Build a JSON scene spec for the Mach-Zehnder interferometer (小红书 5970584162) and offline-validate it.
Pump Laser -> Spliter(BS1) -> {bottom arm: Lens+Prism ; upper loop arm: Lens + mirrors} -> cube(BS2)
recombine -> Detector I (right) + Detector (down). Blue beam (~450 nm)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from validate_optical_scene import check, report

def C(id, role, loc, anchors): return {"id": id, "role": role, "transform": {"loc": loc}, "anchors": anchors}
def A(id, cid, role, pos, **kw): d = {"id": id, "component_id": cid, "role": role, "position": pos}; d.update(kw); return d
def B(id, wl, fr, to, beh): return {"id": id, "wavelength": wl, "from_anchor": fr, "to_anchor": to, "behavior": beh}
WL = 450

MZ = {
 "components": [
   C("laser", "laser", [-22, 0, 2], ["laser.exit"]),
   C("bs1", "beam_splitter", [-10, 0, 2], ["bs1.negX", "bs1.coat", "bs1.posX", "bs1.posY"]),
   C("lens_b", "lens", [-3, 0, 2], ["lens_b.in", "lens_b.out"]),
   C("prism", "prism", [5, 0, 2], ["prism.entry", "prism.exit"]),
   C("bs2", "beam_splitter", [14, 0, 2], ["bs2.negX", "bs2.coat", "bs2.posX", "bs2.posY"]),
   C("detI", "detector", [22, 0, 2], ["detI.in"]),
   C("lens_u1", "lens", [-10, 6, 2], ["lens_u1.in", "lens_u1.out"]),
   C("m_tl", "mirror", [-10, 12, 2], ["m_tl.surf"]),
   C("lens_u2", "lens", [2, 12, 2], ["lens_u2.in", "lens_u2.out"]),
   C("m_tr", "mirror", [14, 12, 2], ["m_tr.surf"]),
   C("m_br", "mirror", [14, -7, 2], ["m_br.surf"]),
   C("det2", "detector", [21, -7, 2], ["det2.in"]),
 ],
 "anchors": [
   A("laser.exit", "laser", "exit_port", [-19, 0, 2]),
   A("bs1.negX", "bs1", "input_port", [-11.5, 0, 2]), A("bs1.coat", "bs1", "coating_plane", [-10, 0, 2], normal=[0.707, 0.707, 0]),
   A("bs1.posX", "bs1", "output_port", [-8.5, 0, 2]), A("bs1.posY", "bs1", "output_port", [-10, 1.5, 2]),
   A("lens_b.in", "lens_b", "entry_surface", [-3.6, 0, 2]), A("lens_b.out", "lens_b", "exit_surface", [-2.4, 0, 2]),
   A("prism.entry", "prism", "entry_face", [4, 0, 2]), A("prism.exit", "prism", "exit_face", [6, 0, 2]),
   A("bs2.negX", "bs2", "input_port", [12.5, 0, 2]), A("bs2.coat", "bs2", "coating_plane", [14, 0, 2], normal=[0.707, 0.707, 0]),
   A("bs2.posX", "bs2", "output_port", [15.5, 0, 2]), A("bs2.posY", "bs2", "input_port", [14, 1.5, 2]),
   A("detI.in", "detI", "input_port", [20.5, 0, 2]),
   A("lens_u1.in", "lens_u1", "entry_surface", [-10, 5.4, 2]), A("lens_u1.out", "lens_u1", "exit_surface", [-10, 6.6, 2]),
   A("m_tl.surf", "m_tl", "mirror_surface", [-10, 12, 2], normal=[0.707, -0.707, 0]),
   A("lens_u2.in", "lens_u2", "entry_surface", [1.4, 12, 2]), A("lens_u2.out", "lens_u2", "exit_surface", [2.6, 12, 2]),
   A("m_tr.surf", "m_tr", "mirror_surface", [14, 12, 2], normal=[-0.707, -0.707, 0]),
   A("m_br.surf", "m_br", "mirror_surface", [14, -7, 2], normal=[0.707, 0.707, 0]),
   A("det2.in", "det2", "input_port", [19.5, -7, 2]),
 ],
 "beams": [
   B("b_in", WL, "laser.exit", "bs1.negX", "transmit"),
   # bottom arm
   B("b_b1", WL, "bs1.posX", "lens_b.in", "transmit"),
   B("b_b2", WL, "lens_b.out", "prism.entry", "relay"),
   B("b_b3", WL, "prism.exit", "bs2.negX", "transmit"),
   # upper loop arm
   B("b_u1", WL, "bs1.coat", "lens_u1.in", "reflect"),
   B("b_u2", WL, "lens_u1.out", "m_tl.surf", "relay"),
   B("b_u3", WL, "m_tl.surf", "lens_u2.in", "reflect"),
   B("b_u4", WL, "lens_u2.out", "m_tr.surf", "relay"),
   B("b_u5", WL, "m_tr.surf", "bs2.posY", "reflect"),
   # recombine -> two detectors
   B("b_detI", WL, "bs2.posX", "detI.in", "transmit"),
   B("b_d2a", WL, "bs2.coat", "m_br.surf", "reflect"),
   B("b_d2b", WL, "m_br.surf", "det2.in", "reflect"),
 ],
 "paths": [{"id": "mz", "segments": ["b_in", "b_b1", "b_b2", "b_b3", "b_u1", "b_u2", "b_u3", "b_u4", "b_u5", "b_detI", "b_d2a", "b_d2b"],
            "physical_notes": "450 nm Mach-Zehnder: BS1 splits to a bottom arm (lens+prism) and an upper loop (lens + 2 fold mirrors); recombined at BS2 to Detector I (transmit) and Detector (reflected down via a mirror)."}],
}

OUT = os.path.join(os.path.dirname(HERE), "references", "scene_specs", "mz.json")
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(MZ, f, ensure_ascii=False, indent=1)
print("wrote", OUT)
report(check(MZ), "mz.json")
