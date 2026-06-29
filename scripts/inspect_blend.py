"""
inspect_blend.py — dump objects / materials / lights / camera / render settings of a .blend.

Use it to learn an asset library's component names, sizes and orientation convention, or to
inspect a scene's art direction (lights/camera/world) so you can reuse it.

    & "$env:BLENDER_EXE" -b "<file>.blend" -P inspect_blend.py

Filter the stdout for the markers OBJ / MAT-* / LIGHT / CAMERA / COLL / RENDER.
"""
import bpy, math

scn = bpy.context.scene
print("RENDER", scn.render.engine, "view_transform=", scn.view_settings.view_transform,
      "look=", scn.view_settings.look, "res=", scn.render.resolution_x, "x", scn.render.resolution_y)

print("--- OBJECTS ---")
for o in bpy.data.objects:
    try:
        d = o.dimensions
        coll = ",".join(c.name for c in o.users_collection)
        mats = ""
        if o.data is not None and hasattr(o.data, "materials"):
            mats = ",".join(m.name for m in o.data.materials if m is not None)
        print(f"OBJ\t{o.name}\t{o.type}\tdim=({d.x:.3f},{d.y:.3f},{d.z:.3f})"
              f"\tloc=({o.location.x:.2f},{o.location.y:.2f},{o.location.z:.2f})\tcoll=[{coll}]\tmats=[{mats}]")
    except Exception as e:
        print(f"OBJ\t{o.name}\tERR\t{e}")

print("--- COLLECTIONS ---")
for c in bpy.data.collections:
    print(f"COLL\t{c.name}\tobjs={len(c.objects)}")

print("--- LIGHTS ---")
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        L = o.data
        extra = (f"size={getattr(L,'size',None)}" if L.type == 'AREA'
                 else f"angle={math.degrees(getattr(L,'angle',0)):.1f}" if L.type == 'SUN' else "")
        print(f"LIGHT\t{o.name}\t{L.type}\tenergy={L.energy}\tloc=({o.location.x:.2f},{o.location.y:.2f},{o.location.z:.2f})\t{extra}")

print("--- CAMERA ---")
cam = scn.camera
if cam:
    rot = tuple(round(math.degrees(a), 1) for a in cam.rotation_euler)
    print(f"CAMERA\t{cam.name}\tloc=({cam.location.x:.2f},{cam.location.y:.2f},{cam.location.z:.2f})"
          f"\trot={rot}\tlens={cam.data.lens}mm\tdof={cam.data.dof.use_dof}")

print("--- MATERIALS (Principled/Emission key inputs) ---")
for m in bpy.data.materials:
    if not getattr(m, "use_nodes", False):
        continue
    for n in m.node_tree.nodes:
        if n.type in ('BSDF_PRINCIPLED', 'EMISSION'):
            keys = ['Base Color', 'Metallic', 'Roughness', 'IOR', 'Transmission Weight',
                    'Emission Color', 'Emission Strength', 'Color', 'Strength']
            vals = {}
            for k in keys:
                if k in n.inputs:
                    try:
                        v = n.inputs[k].default_value
                        v = tuple(round(float(x), 3) for x in v) if hasattr(v, '__len__') else round(float(v), 3)
                        vals[k] = v
                    except Exception:
                        pass
            print(f"MAT\t{m.name}\t{n.type}\t{vals}")
            break
print("INSPECT_DONE")
