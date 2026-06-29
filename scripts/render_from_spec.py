"""render_from_spec.py — ONE generic publication renderer for any scene spec.

Replaces the per-figure render_<name>.py copy-paste: the shared rig (reset / world+floor / lights / camera
framed to the anchor+label union / role-mapped placement / beam palette / flat floor labels / validate /
render) lives here once; each figure supplies only a DATA file `<name>.style.json` (palette, labels, loff,
per-id overrides, frames, floor/world/camera). Geometry + physics stay in the spec + validators.

    blender -b -P render_from_spec.py -- <spec.json> [out.png] [style.json]

If style.json is omitted it defaults to "<spec without .json>.style.json", then "<dir>/default.style.json",
else built-in publication defaults.
"""
import bpy, sys, json, os
from mathutils import Vector
try:
    from bpy_extras.object_utils import world_to_camera_view
except Exception:
    world_to_camera_view = None

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SPEC = argv[0]
OUT = argv[1] if len(argv) > 1 else SPEC.rsplit(".", 1)[0] + ".png"
STYLE = argv[2] if len(argv) > 2 else None
if STYLE is None:
    cand = SPEC.rsplit(".", 1)[0] + ".style.json"
    STYLE = cand if os.path.exists(cand) else os.path.join(os.path.dirname(SPEC), "default.style.json")

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_ROOT, "assets"))
import optics_kit as ok, replica_helpers as rh
rh.AUX = 1.0

with open(SPEC, encoding="utf-8") as f:
    spec = json.load(f)
style = {}
if STYLE and os.path.exists(STYLE):
    with open(STYLE, encoding="utf-8") as f:
        style = json.load(f)

comps = {c["id"]: c for c in spec["components"]}
anchors = {a["id"]: a for a in spec["anchors"]}
beams = spec["beams"]

# ---- style config with publication defaults ----
PUB_FLOOR = style.get("floor", [0.46, 0.47, 0.52])
PUB_WORLD = style.get("world", [0.55, 0.56, 0.62])
WORLD_STR = style.get("world_strength", 0.95)
PALETTE = style.get("palette", {})
LABELS = style.get("labels", {})
LOFF = style.get("loff", {})
OVER = style.get("overrides", {})
FRAMES = style.get("frames", [])
EXTRA = style.get("extra_labels", [])
CAMD = style.get("camera", {})
RES = style.get("res", [1700, 1040])
LABEL_SIZE = style.get("label_size", 1.3)

# ---- reset ----
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.fonts):
    for b in list(coll):
        try: coll.remove(b)
        except Exception: pass
scn = bpy.context.scene
scn.render.engine = 'BLENDER_EEVEE'
try: scn.eevee.use_raytracing = True; scn.eevee.taa_render_samples = 96
except Exception: pass
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'

pts = [Vector(a["position"]) for a in anchors.values()]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ctr = (mn + mx) / 2; sx, sy = (mx - mn).x, (mx - mn).y

# ---- world + floor ----
w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); scn.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (*PUB_WORLD, 1); bg.inputs['Strength'].default_value = WORLD_STR
nt.links.new(bg.outputs['Background'], nt.nodes.new('ShaderNodeOutputWorld').inputs['Surface'])
bpy.ops.mesh.primitive_plane_add(size=max(sx, sy) * 8, location=(ctr.x, ctr.y, mn.z - 2))
F = bpy.context.active_object; F.name = "Floor"; F.data.materials.append(ok._flat("Floor", tuple(PUB_FLOOR), 0.5))

def area(nm, off, en, sz):
    loc = ctr + Vector(off)
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.active_object
    L.name = nm; L.data.energy = en; L.data.size = sz
    L.rotation_euler = (ctr - loc).to_track_quat('-Z', 'Y').to_euler()
diag = max(sx, sy)
area("Key", (-diag * 0.25, -diag * 0.95, diag * 1.1), 600 * diag, diag * 1.1)
area("Fill", (diag * 0.6, -diag * 0.35, diag * 0.7), 260 * diag, diag * 1.3)

# ---- helpers ----
_AX = {'X': 0, 'Y': 1, 'Z': 2}
def beam_dirs(cid):
    ins, outs = [], []
    for b in beams:
        pa = anchors.get(b["from_anchor"], {}).get("position"); pb = anchors.get(b["to_anchor"], {}).get("position")
        if not pa or not pb: continue
        d = Vector(pb) - Vector(pa)
        if d.length < 1e-6: continue
        d = d.normalized()
        if anchors[b["to_anchor"]]["component_id"] == cid: ins.append(d)
        if anchors[b["from_anchor"]]["component_id"] == cid: outs.append(d)
    return ins, outs
def axis_quat(d): return Vector((0, 1, 0)).rotation_difference(Vector(d).normalized())
def dom(d): a = {'X': abs(d.x), 'Y': abs(d.y), 'Z': abs(d.z)}; return max(a, key=a.get)

# ---- placement: default by role, per-id overrides ----
V1_ROLE = {"laser": ("Laser source", 6), "lens": ("Biconvex spherical lens", 7), "objective": ("Objective lens", 5.5),
           "mirror": ("Mirror", 7), "prism": ("Prism", 6), "camera": ("CCD Camera", 6), "detector": ("Photodetector", 5)}
NEED_NORMAL = {"parabolic_mirror"}
NEED_AXIS = {"eo_slab", "grid_sample", "aperture_stop", "filter_disc"}
NEED_FACE = {"rainbow_grating", "camera_body"}

def place_v1(cid, asset, scale, role, ins, outs, through):
    o = ok.append_component(asset, comps[cid]["transform"]["loc"], scale=scale); o.name = cid
    if role == "mirror" and ins and outs:
        o.rotation_euler = axis_quat(outs[0] - ins[0]).to_euler()
    else:
        o.rotation_euler = axis_quat(through).to_euler()

def call_builder(b, cid, loc, through, ins, outs, kw):
    kw = dict(kw)
    if b in NEED_NORMAL:
        n = list(outs[0] - ins[0]) if (ins and outs) else list(through)
        getattr(rh, b)(cid, loc, n, **kw)
    elif b == "eo_slab":
        tint = tuple(kw.pop("tint", (0.7, 0.78, 0.9))); getattr(rh, b)(cid, loc, dom(through), tint, **kw)
    elif b in NEED_AXIS:
        getattr(rh, b)(cid, loc, beam_axis=kw.pop("beam_axis", dom(through)), **kw)
    elif b in NEED_FACE:
        getattr(rh, b)(cid, loc, face_dir=kw.pop("face_dir", "Y"), **kw)
    else:
        getattr(rh, b)(cid, loc, **kw)

for cid, c in comps.items():
    role = c["role"]; loc = c["transform"]["loc"]
    ins, outs = beam_dirs(cid); through = (outs or ins or [Vector((1, 0, 0))])[0]
    ov = OVER.get(cid, {})
    try:
        if "v1" in ov:
            place_v1(cid, ov["v1"], ov.get("scale", V1_ROLE.get(role, ("", 6))[1]), role, ins, outs, through)
        elif "builder" in ov:
            call_builder(ov["builder"], cid, loc, through, ins, outs, {k: v for k, v in ov.items() if k != "builder"})
        elif role in V1_ROLE:
            place_v1(cid, *V1_ROLE[role], role, ins, outs, through)
        elif role == "beam_splitter":
            rh.beam_splitter_cube(cid, loc, size=3.0)
        elif role in ("filter", "waveplate"):
            rh.filter_disc(cid, loc, beam_axis=dom(through), tilt_deg=0, tint=(0.55, 0.62, 0.85), alpha=0.45)
        elif role == "sample":
            rh.layered_sample_stack(cid, loc)
        elif role == "spectrometer":
            rh.spectrometer_body(cid, loc)
        else:
            ok._box(cid, (1, 1, 1), loc, ok._flat(cid + "_m", (0.5, 0.5, 0.55), 0.4))
    except Exception as e:
        print(f"[warn] {cid} ({role}): {e}")

for i, fr in enumerate(FRAMES):
    rh.group_frame(f"frame{i}", fr[0], fr[1], fr[2], fr[3])

# ---- beams ----
def beam_style(wl):
    e = PALETTE.get(str(wl)) or PALETTE.get("default") or {}
    return tuple(e.get("rgb", ok.wavelength_to_rgb(wl) if isinstance(wl, (int, float)) else (0.2, 0.6, 1.0))), e.get("strength", 3.0), e.get("r", 0.16)
for b in beams:
    pa = anchors[b["from_anchor"]]["position"]; pb = anchors[b["to_anchor"]]["position"]
    col, st, r = beam_style(b["wavelength"])
    ok.beam(tuple(pa), tuple(pb), col, r=r, r2=r, strength=st, name="B_" + b["id"])

# ---- labels (flat on floor) ----
white = rh.emis("LabelW", (1, 1, 1), 2.4)
label_pts = []
def floor_label(txt, x, y, size):
    bpy.ops.object.text_add(location=(x, y, mn.z - 1.9))
    t = bpy.context.active_object; t.data.body = txt; t.data.size = size; t.data.extrude = 0.02
    t.rotation_euler = (0, 0, 0); t.data.materials.append(white)
    label_pts.append(Vector((x, y, mn.z - 1.9)))
for cid, txt in LABELS.items():
    if cid not in comps: continue
    loc = comps[cid]["transform"]["loc"]; dx, dy = LOFF.get(cid, [-1.0, -2.6])
    floor_label(txt, loc[0] + dx, loc[1] + dy, LABEL_SIZE)
for e in EXTRA:
    floor_label(e["text"], e["x"], e["y"], e.get("size", LABEL_SIZE))

# ---- camera framed to the anchor+label union (auto-fit so labels never clip) ----
dist = Vector(CAMD.get("dist", [ctr.x * 0 + 1, -max(sx, sy) * 1.2, max(sx, sy) * 0.78]))
cam_loc = Vector((ctr.x + dist.x, ctr.y + dist.y, ctr.z + dist.z))
bpy.ops.object.camera_add(location=cam_loc)
cam = bpy.context.active_object; cam.name = "MainCam"; cam.data.lens = CAMD.get("lens", 40)
cam.rotation_euler = (ctr - cam_loc).to_track_quat('-Z', 'Y').to_euler()
scn.camera = cam
scn.render.resolution_x, scn.render.resolution_y = RES[0], RES[1]
bpy.context.view_layer.update()

union = pts + label_pts
if world_to_camera_view and union:
    margin = style.get("margin", 0.07)
    for _ in range(4):
        bpy.context.view_layer.update()
        devs = []
        for p in union:
            co = world_to_camera_view(scn, cam, p)
            devs.append(max(abs(co.x - 0.5), abs(co.y - 0.5)))
        md = max(devs) if devs else 0.0
        target = 0.5 - margin
        if md <= target or md < 1e-6:
            break
        v = cam.location - ctr            # push camera out along its view direction
        cam.location = ctr + v * (md / target)
    bpy.context.view_layer.update()

print(f"[built] {len(comps)} components, {len(beams)} beams, {len(FRAMES)} frames  (style: {os.path.basename(STYLE) if STYLE else 'defaults'})")
issues = rh.validate_optical_scene()
scn.render.image_settings.file_format = 'PNG'; scn.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print(f"[rendered] {OUT}  ({len(issues)} validator issue(s))")
