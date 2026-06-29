"""build_from_spec.py — turn a JSON scene spec (references/SCENE_SCHEMA.md) into a Blender scene.

For each component: append the V1 asset (role-mapped) or self-draw the custom part, at its transform.loc,
oriented from the beams that touch it. Then draw every beam anchor->anchor with its wavelength colour.
Finally run the in-Blender validator and render a preview. Closes the loop: semantic spec -> 3D figure.

Run headless:
    blender -b -P build_from_spec.py -- <spec.json> [out.png] [scale]
Component orientation/placement is roughed in from the spec; polish in Blender afterwards. The BEAMS
(anchor->anchor) are exact — they carry the light-path information.
"""
import bpy, sys, json, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SPEC = argv[0] if argv else None
OUT = argv[1] if len(argv) > 1 else (SPEC.rsplit(".", 1)[0] + "_built.png" if SPEC else "built.png")

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_ROOT, "assets"))
import optics_kit as ok, replica_helpers as rh
rh.AUX = 1.0

with open(SPEC, encoding="utf-8") as f:
    spec = json.load(f)
comps = {c["id"]: c for c in spec.get("components", [])}
anchors = {a["id"]: a for a in spec.get("anchors", [])}
beams = spec.get("beams", [])

# ---- reset + rig (auto-framed 3/4 studio from the anchor bounding box) ----
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for c in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
    for b in list(c):
        c.remove(b)
scn = bpy.context.scene
scn.render.engine = 'BLENDER_EEVEE'
try: scn.eevee.use_raytracing = True; scn.eevee.taa_render_samples = 64
except Exception: pass
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'

pts = [Vector(a["position"]) for a in anchors.values()] or [Vector((0, 0, 0))]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ctr = (mn + mx) / 2
span = max((mx - mn).x, (mx - mn).y, 6.0)

w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); scn.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Color'].default_value = (0.62, 0.62, 0.66, 1); bg.inputs['Strength'].default_value = 0.9
nt.links.new(bg.outputs['Background'], nt.nodes.new('ShaderNodeOutputWorld').inputs['Surface'])
bpy.ops.mesh.primitive_plane_add(size=span * 6, location=(ctr.x, ctr.y, mn.z - 2))
F = bpy.context.active_object; F.name = "Floor"; F.data.materials.append(ok._flat("Floor", (0.5, 0.5, 0.54), 0.7))
def area(nm, off, en, sz):
    loc = ctr + Vector(off) * span
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.active_object
    L.name = nm; L.data.energy = en * span; L.data.size = sz
    L.rotation_euler = (ctr - loc).to_track_quat('-Z', 'Y').to_euler()
area("Key", (-0.4, -1.0, 1.4), 300, span); area("Fill", (0.8, -0.4, 0.9), 150, span)
bpy.ops.object.camera_add(location=(ctr.x + 0.1 * span, ctr.y - 1.7 * span, ctr.z + 1.5 * span))
cam = bpy.context.active_object; cam.name = "MainCam"; cam.data.lens = 32
cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
scn.camera = cam
scn.render.resolution_x, scn.render.resolution_y = 1700, 1000

# ---- orientation from beams ----
def beam_dirs(cid):
    """incoming dir(s) (toward the component) and outgoing dir(s) (away), as unit vectors."""
    ins, outs = [], []
    for b in beams:
        fa, ta = b.get("from_anchor"), b.get("to_anchor")
        pa, pb = anchors.get(fa, {}).get("position"), anchors.get(ta, {}).get("position")
        if not pa or not pb:
            continue
        d = Vector(pb) - Vector(pa)
        if d.length < 1e-6:
            continue
        d = d.normalized()
        if anchors.get(ta, {}).get("component_id") == cid:
            ins.append(d)
        if anchors.get(fa, {}).get("component_id") == cid:
            outs.append(d)
    return ins, outs

def axis_quat(direction):
    return Vector((0, 1, 0)).rotation_difference(Vector(direction).normalized())

# ---- place components ----
V1 = {"laser": "Laser source", "lens": "Biconvex spherical lens", "objective": "Objective lens",
      "mirror": "Mirror", "prism": "Prism", "camera": "CCD Camera", "detector": "Photodetector"}
DEFSCALE = {"laser": 5.5, "lens": 8, "objective": 4.5, "mirror": 9, "prism": 8, "camera": 6, "detector": 5}
GREEN, BLUE, RED = (0.06, 1.0, 0.10), (0.0, 0.16, 1.0), (1.0, 0.06, 0.02)

placed = []
for cid, c in comps.items():
    role = c.get("role"); loc = c["transform"]["loc"]
    scale = c["transform"].get("scale", DEFSCALE.get(role, 4))
    params = c.get("params", {})
    ins, outs = beam_dirs(cid)
    through = (outs or ins or [Vector((1, 0, 0))])[0]
    try:
        if role in V1:
            o = ok.append_component(V1[role], loc, scale=scale, rotation_deg=(0, 0, 0)); o.name = cid
            if role == "mirror" and ins and outs:
                o.rotation_euler = axis_quat((outs[0] - ins[0])).to_euler()      # normal bisects in/out
            else:
                o.rotation_euler = axis_quat(through).to_euler()                  # axis along the beam
        elif role == "beam_splitter":
            rh.beam_splitter_cube(cid, loc, size=params.get("size", 3.0))
        elif role in ("filter", "waveplate"):
            a = max("XYZ", key=lambda k: abs(getattr(through, k.lower())))
            rh.filter_disc(cid, loc, beam_axis=a, tint=tuple(params.get("tint", (0.2, 1.0, 0.3))))
        elif role == "sample":
            if params.get("kind") == "crystal" or "crystal" in cid.lower():
                rh.nonlinear_crystal(cid, loc, out_rgb=tuple(params.get("rgb", GREEN)))
            else:
                rh.layered_sample_stack(cid, loc, cavity_axis=params.get("cavity_axis", "Y"))
        elif role == "spectrometer":
            rh.spectrometer_body(cid, loc, size=tuple(params.get("size", (9, 16, 4.4))))
        else:
            ok._box(cid, (1, 1, 1), loc, ok._flat(cid + "_m", (0.5, 0.5, 0.55), 0.4))
        placed.append(cid)
    except Exception as e:
        print(f"[warn] component '{cid}' ({role}) failed: {e}")

# ---- draw beams (anchor -> anchor, wavelength colour) ----
for b in beams:
    pa = anchors.get(b.get("from_anchor"), {}).get("position")
    pb = anchors.get(b.get("to_anchor"), {}).get("position")
    if not pa or not pb:
        print(f"[warn] beam '{b.get('id')}' missing anchor position; skipped")
        continue
    wl = b.get("wavelength", 532)
    if isinstance(wl, (int, float)):
        colarg = wl
    else:                                              # false-color string -> a sensible linear colour
        s = str(wl).lower()
        colarg = ((1.0, 0.45, 0.12) if ("800" in s or "ir" in s or "nir" in s)
                  else (0.3, 0.55, 1.0) if "thz" in s
                  else (0.85, 0.2, 0.9))                # generic false-color
    r = 0.07 if b.get("behavior") == "focus" else 0.11
    ok.beam(tuple(pa), tuple(pb), colarg, r=r, r2=r, strength=6, name="B_" + str(b.get("id")))

print(f"[built] {len(placed)}/{len(comps)} components, {len(beams)} beams from {SPEC}")
issues = rh.validate_optical_scene()
scn.render.image_settings.file_format = 'PNG'; scn.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print(f"[rendered] {OUT}  ({len(issues)} validator issue(s))")
