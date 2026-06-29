"""Build the JSON spec for the THz-TDS / EO-sampling pump-probe system (see thz_tds.observation.md) and
offline-validate it. Layout is tidied to a rectilinear grid (topology exact, positions on shared rails so
folds are clean 90deg). Mirror normals are computed automatically as normalize(out_dir - in_dir).

800 nm (NIR, false-color ORANGE) splits at PBS -> pump arm (-> antenna -> THz) + probe arm (-> delay -> EO).
THz (far-IR, false-color BLUE) is generated at the antenna, relayed (PM1, polarizers, QWP prism, mirrors,
PM2) onto the sample/EO crystal where it overlaps the probe; the probe reflects back -> Wollaston ->
balanced detector (EO sampling)."""
import json, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from validate_optical_scene import check, report

R = "false-color:800"    # Ti:Sapph 800 nm NIR, drawn orange
T = "false-color:THz"    # far-IR THz, drawn blue
Z = 2

# ---- components: id -> (role, (x,y)) ----
COMP = {
 "ti_sapph": ("laser", (-34, 8)),  "M1": ("mirror", (-34, 20)), "HWP": ("waveplate", (-29, 20)),
 "PBS": ("beam_splitter", (-23, 20)), "M8": ("mirror", (6, 20)), "conv_lens": ("lens", (6, 16)),
 "antenna": ("sample", (6, 13)), "PM1": ("mirror", (6, 8)), "thz_pol1": ("filter", (12, 8)),
 "M9": ("mirror", (18, 8)), "thz_qwp": ("waveplate", (18, 13)), "M10": ("mirror", (18, 18)),
 "M11": ("mirror", (30, 18)), "thz_pol2": ("filter", (30, 8)), "PM2": ("mirror", (30, 3)),
 "sample": ("sample", (24, 3)), "eo_crystal": ("sample", (20, 3)),
 "delay_M2": ("mirror", (-23, 8)), "delay_M3": ("mirror", (-17, 8)), "M4": ("mirror", (-17, 16)),
 "M5": ("mirror", (-8, 16)), "shutter": ("filter", (-8, 12)), "polarizer": ("filter", (-8, 9)),
 "probe_hwp": ("waveplate", (-8, 6)), "BS": ("beam_splitter", (-8, 3)), "objective": ("lens", (8, 3)),
 "qwp4": ("waveplate", (-12, 3)), "wollaston": ("prism", (-18, 3)), "M6": ("mirror", (-24.5, 4.5)),
 "M7": ("mirror", (-29.5, 1.5)), "bal_det": ("detector", (-27, 10)),
}

# ---- anchors: id -> (component, role, (x,y)) ----
ANCH = {
 "ti_sapph.exit": ("ti_sapph", "exit_port", (-34, 11)),
 "M1.surf": ("M1", "mirror_surface", (-34, 20)),
 "HWP.c": ("HWP", "input_port", (-29, 20)),
 "PBS.coat": ("PBS", "coating_plane", (-23, 20)),
 "M8.surf": ("M8", "mirror_surface", (6, 20)),
 "conv_lens.c": ("conv_lens", "entry_surface", (6, 16)),
 "antenna.in": ("antenna", "input_port", (6, 13.7)), "antenna.thz": ("antenna", "exit_port", (6, 12.3)),
 "PM1.surf": ("PM1", "mirror_surface", (6, 8)),
 "thz_pol1.c": ("thz_pol1", "input_port", (12, 8)),
 "M9.surf": ("M9", "mirror_surface", (18, 8)),
 "thz_qwp.c": ("thz_qwp", "input_port", (18, 13)),
 "M10.surf": ("M10", "mirror_surface", (18, 18)),
 "M11.surf": ("M11", "mirror_surface", (30, 18)),
 "thz_pol2.c": ("thz_pol2", "input_port", (30, 8)),
 "PM2.surf": ("PM2", "mirror_surface", (30, 3)),
 "sample.surf": ("sample", "sample_surface", (24, 3)),
 "eo_crystal.surf": ("eo_crystal", "sample_surface", (20, 3)),
 "delay_M2.surf": ("delay_M2", "mirror_surface", (-23, 8)),
 "delay_M3.surf": ("delay_M3", "mirror_surface", (-17, 8)),
 "M4.surf": ("M4", "mirror_surface", (-17, 16)),
 "M5.surf": ("M5", "mirror_surface", (-8, 16)),
 "shutter.c": ("shutter", "input_port", (-8, 12)),
 "polarizer.c": ("polarizer", "input_port", (-8, 9)),
 "probe_hwp.c": ("probe_hwp", "input_port", (-8, 6)),
 "bs.in": ("BS", "input_port", (-8, 4.2)), "bs.coat": ("BS", "coating_plane", (-8, 3)),
 "bs.in2": ("BS", "input_port", (-6.8, 3)), "bs.out": ("BS", "output_port", (-9.2, 3)),
 "objective.c": ("objective", "entry_surface", (8, 3)),
 "qwp4.c": ("qwp4", "input_port", (-12, 3)),
 "wollaston.c": ("wollaston", "entry_face", (-18, 3)),
 "M6.surf": ("M6", "mirror_surface", (-24.5, 4.5)), "M7.surf": ("M7", "mirror_surface", (-29.5, 1.5)),
 "bal_det.p1": ("bal_det", "input_port", (-24.5, 9)), "bal_det.p2": ("bal_det", "input_port", (-29.5, 9)),
}

# ---- beams: (id, wl, from, to, behavior) ----
BEAMS = [
 # generation (800 nm orange)
 ("b1", R, "ti_sapph.exit", "M1.surf", "transmit"),
 ("b2", R, "M1.surf", "HWP.c", "reflect"),
 ("b3", R, "HWP.c", "PBS.coat", "transmit"),
 ("b4", R, "PBS.coat", "M8.surf", "transmit"),          # pump arm (PBS transmit)
 ("b5", R, "M8.surf", "conv_lens.c", "reflect"),
 ("b6", R, "conv_lens.c", "antenna.in", "focus"),
 # THz (false-color blue)
 ("b7", T, "antenna.thz", "PM1.surf", "emit"),
 ("b8", T, "PM1.surf", "thz_pol1.c", "reflect"),
 ("b9", T, "thz_pol1.c", "M9.surf", "transmit"),
 ("b10", T, "M9.surf", "thz_qwp.c", "reflect"),
 ("b11", T, "thz_qwp.c", "M10.surf", "transmit"),
 ("b12", T, "M10.surf", "M11.surf", "reflect"),
 ("b13", T, "M11.surf", "thz_pol2.c", "reflect"),
 ("b14", T, "thz_pol2.c", "PM2.surf", "transmit"),
 ("b15", T, "PM2.surf", "sample.surf", "reflect"),
 ("b16", T, "sample.surf", "eo_crystal.surf", "transmit"),
 # probe arm (800 nm orange): PBS reflect -> delay -> M4 -> M5 -> stack -> BS
 ("b17", R, "PBS.coat", "delay_M2.surf", "reflect"),
 ("b18", R, "delay_M2.surf", "delay_M3.surf", "reflect"),
 ("b19", R, "delay_M3.surf", "M4.surf", "reflect"),
 ("b20", R, "M4.surf", "M5.surf", "reflect"),
 ("b21", R, "M5.surf", "shutter.c", "reflect"),
 ("b22", R, "shutter.c", "polarizer.c", "transmit"),
 ("b23", R, "polarizer.c", "probe_hwp.c", "transmit"),
 ("b24", R, "probe_hwp.c", "bs.in", "transmit"),
 ("b25", R, "bs.coat", "objective.c", "reflect"),       # BS reflects probe into objective
 ("b26", R, "objective.c", "eo_crystal.surf", "focus"),
 # return (800 nm): EO crystal -> back through BS -> lambda/4 -> Wollaston -> balanced detector
 ("b27", R, "eo_crystal.surf", "bs.in2", "collect"),    # return overlaps the forward path
 ("b28", R, "bs.out", "qwp4.c", "transmit"),
 ("b29", R, "qwp4.c", "wollaston.c", "transmit"),
 ("b30", R, "wollaston.c", "M6.surf", "transmit"),      # Wollaston splits into two polarizations
 ("b31", R, "wollaston.c", "M7.surf", "transmit"),
 ("b32", R, "M6.surf", "bal_det.p1", "reflect"),
 ("b33", R, "M7.surf", "bal_det.p2", "reflect"),
]

# ---- auto-compute mirror normals = normalize(out_dir - in_dir); manual for BS/PBS coatings ----
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vnorm(a):
    L = math.sqrt(sum(c * c for c in a)) or 1.0
    return (round(a[0] / L, 3), round(a[1] / L, 3), round(a[2] / L, 3))
P = {aid: (p[0], p[1], Z) for aid, (c, r, p) in ANCH.items()}
def bdir(fr, to): return vnorm(vsub(P[to], P[fr]))
MANUAL = {"PBS.coat": [-0.707, -0.707, 0], "bs.coat": [0.707, 0.707, 0]}
normals = {}
for aid, (cid, role, pos) in ANCH.items():
    if aid in MANUAL:
        normals[aid] = MANUAL[aid]; continue
    if role != "mirror_surface":
        continue
    ins = [bdir(f, t) for (i, wl, f, t, bh) in BEAMS if t == aid]
    outs = [bdir(f, t) for (i, wl, f, t, bh) in BEAMS if f == aid]
    if ins and outs:
        n = list(vnorm(vsub(outs[0], ins[0])))
        normals[aid] = n

# ---- assemble spec ----
def C(cid):
    role, (x, y) = COMP[cid]
    anchors = [aid for aid, (c, r, p) in ANCH.items() if c == cid]
    return {"id": cid, "role": role, "transform": {"loc": [x, y, Z]}, "anchors": anchors}
def A(aid):
    cid, role, (x, y) = ANCH[aid]
    d = {"id": aid, "component_id": cid, "role": role, "position": [x, y, Z]}
    if aid in normals: d["normal"] = normals[aid]
    return d
def B(b):
    i, wl, f, t, bh = b
    return {"id": i, "wavelength": wl, "from_anchor": f, "to_anchor": t, "behavior": bh}

SPEC = {
 "components": [C(cid) for cid in COMP],
 "anchors": [A(aid) for aid in ANCH],
 "beams": [B(b) for b in BEAMS],
 "paths": [
   {"id": "generation", "segments": ["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "b9", "b10", "b11", "b12", "b13", "b14", "b15", "b16"],
    "physical_notes": "800 nm NIR (false-color ORANGE) pumps a photoconductive antenna via PBS-transmit + Convex Lens; emitted THz (false-color BLUE, far-IR invisible) is collimated by PM1, conditioned by THz polarizers + a THz quarter-wave prism (M9/M10 fold), relayed by M11 and focused by PM2 through the sample onto the EO crystal."},
   {"id": "probe", "segments": ["b17", "b18", "b19", "b20", "b21", "b22", "b23", "b24", "b25", "b26", "b27", "b28", "b29", "b30", "b31", "b32", "b33"],
    "physical_notes": "800 nm NIR (false-color ORANGE) probe: PBS-reflect -> Delay Stage retroreflector (M2/M3) -> M4/M5 -> shutter/polarizer/probe-HWP -> BS -> microscope objective -> EO crystal (overlaps THz). The reflected probe returns through BS -> lambda/4 -> Wollaston prism (splits two polarizations) -> M6/M7 -> balanced detector (electro-optic sampling of the THz field)."},
 ],
}

OUT = os.path.join(os.path.dirname(HERE), "references", "scene_specs", "thz_tds.json")
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(SPEC, f, ensure_ascii=False, indent=1)
print("wrote", OUT, "—", len(SPEC["components"]), "components,", len(SPEC["beams"]), "beams")
report(check(SPEC), "thz_tds.json")
