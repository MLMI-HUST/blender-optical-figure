"""replica_helpers.py — shared helpers + scene rig for the 1:1 pump-probe replica.
Conventions: X right, Z up, Y depth away from camera. Panel x[-5,5], z[-2.95,2.95], front face y=+0.55.
Components around y=0, beams at y=-0.28. 1 BU = 1/10 panel width.
Import inside Blender:  import sys; sys.path.insert(0, r"...\\optics_toolkit"); from replica_helpers import *
"""
import bpy, math
from mathutils import Vector

M = bpy.data.materials

def mat(name, base=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, emit=None, estr=0.0, alpha=1.0, transmission=0.0):
    m = M.get(name) or M.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*base, 1.0)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if transmission > 0 and 'Transmission Weight' in b.inputs:
        b.inputs['Transmission Weight'].default_value = transmission
        try: m.use_screen_refraction = True
        except Exception: pass
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1.0)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m

def emis(name, rgb, strength, alpha=1.0):
    m = M.get(name) or M.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*rgb, 1.0)
    e.inputs['Strength'].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader')
        mx.inputs['Fac'].default_value = alpha
        nt.links.new(tr.outputs['BSDF'], mx.inputs[1])
        nt.links.new(e.outputs['Emission'], mx.inputs[2])
        nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    else:
        nt.links.new(e.outputs['Emission'], out.inputs['Surface'])
    return m

def _rot(deg):
    return tuple(math.radians(a) for a in deg)

def box(name, dims, loc, material, rot=(0, 0, 0)):
    # size=2 cube has half-extent 1, so scale = dims/2 yields FULL dims exactly
    bpy.ops.mesh.primitive_cube_add(size=2, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = (dims[0] / 2, dims[1] / 2, dims[2] / 2)
    o.rotation_euler = _rot(rot)
    o.data.materials.append(material)
    return o

def cyl(name, r, depth, loc, material, rot=(0, 0, 0), v=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=v)
    o = bpy.context.active_object; o.name = name
    o.rotation_euler = _rot(rot)
    o.data.materials.append(material)
    return o

def cone(name, r1, r2, depth, loc, material, rot=(0, 0, 0), v=48):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, vertices=v)
    o = bpy.context.active_object; o.name = name
    o.rotation_euler = _rot(rot)
    o.data.materials.append(material)
    return o

def curve_poly(name, pts, bevel_depth, material):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel_depth; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, xyz in zip(sp.points, pts):
        p.co = (*xyz, 1.0)
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    return o

def beam_cone(name, p1, p2, r1, r2, material, yflat=0.45, v=48):
    """Open-ended (capless) luminous beam cone from p1 (radius r1) to p2 (radius r2).
    Caps bulge into bright 'balloons' under facing-fade materials — NOFILL avoids that.
    yflat squashes the tube toward the view axis for the flat light-fan look."""
    p1 = Vector(p1); p2 = Vector(p2)
    d = p2 - p1; L = d.length; mid = (p1 + p2) / 2
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=L, location=mid,
                                    vertices=v, end_fill_type='NOTHING')
    o = bpy.context.active_object; o.name = name
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.scale[1] = yflat
    smooth(o)
    o.data.materials.append(material)
    return o

# ---------------------------------------------------------------------------
# FLAT-ILLUSTRATION BEAM TECHNIQUE (the proven V5/V6 "airbrushed light" look).
# 3D cones read as plastic; the reference look is flat camera-facing gradient
# RIBBONS whose brightness fades to ZERO before the geometric edge (no outline).
# Per beam draw TWO ribbons: a wide soft GLOW (edge~0.95, low strength) then a
# tight bright CORE (edge~0.55, higher strength). Add radial SPOTs at every
# beam<->component interface (port / lens / SLM / dichroic / sample) — they sell
# the coupling far more than raw beam brightness. See references/GOTCHAS.md.
# ---------------------------------------------------------------------------

def ribbon_mat(name, rgb, strength, edge=0.55):
    """Material for a flat ribbon: bright spine along UV.V=0.5, fading to transparent
    at the edges. edge = ColorRamp black-stop (~0.55 tight core, ~0.95 wide glow).
    Keep secondary_channel x strength <= ~0.7 or the hue clips (green -> yellow)."""
    m = M.get(name) or M.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.5
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2.0
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'EASE'
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (1, 1, 1, 1)
    cr.color_ramp.elements[1].position = edge; cr.color_ramp.elements[1].color = (0, 0, 0, 1)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rgb, 1.0)
    em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    L(tc.outputs['UV'], sep.inputs['Vector']); L(sep.outputs['Y'], sub.inputs[0])
    L(sub.outputs['Value'], ab.inputs[0]); L(ab.outputs['Value'], mul.inputs[0])
    L(mul.outputs['Value'], cr.inputs['Fac']); L(cr.outputs['Color'], mx.inputs['Fac'])
    L(tr.outputs['BSDF'], mx.inputs[1]); L(em.outputs['Emission'], mx.inputs[2])
    L(mx.outputs['Shader'], out.inputs['Surface'])   # NEVER forget this link or it renders BLACK
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m

def spot_mat(name, rgb, strength, edge=0.95):
    """Radial glow material (bright center -> transparent rim) for coupling spots."""
    m = M.get(name) or M.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vs = nt.nodes.new('ShaderNodeVectorMath'); vs.operation = 'SUBTRACT'; vs.inputs[1].default_value = (0.5, 0.5, 0.0)
    vl = nt.nodes.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2.0
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'EASE'
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (1, 1, 1, 1)
    cr.color_ramp.elements[1].position = edge; cr.color_ramp.elements[1].color = (0, 0, 0, 1)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rgb, 1.0)
    em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    L(tc.outputs['UV'], vs.inputs[0]); L(vs.outputs['Vector'], vl.inputs[0])
    L(vl.outputs['Value'], mul.inputs[0]); L(mul.outputs['Value'], cr.inputs['Fac'])
    L(cr.outputs['Color'], mx.inputs['Fac'])
    L(tr.outputs['BSDF'], mx.inputs[1]); L(em.outputs['Emission'], mx.inputs[2])
    L(mx.outputs['Shader'], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m

def ribbon(name, p1, p2, w1, w2, material, y=-0.04):
    """Flat camera-facing wedge quad in the X-Z plane at depth y (the proven beam primitive).
    p1, p2 = (x, z) beam-AXIS endpoints; w1, w2 = HALF-widths at each end (make geometric
    width ~2x the visible width so brightness hits zero before the edge). The axis is
    whatever line p1->p2 you give it — to honour straight-line propagation, hold the axis
    perfectly collinear and vary ONLY w1->w2 to show a lens converging/diverging the beam."""
    a = Vector((p1[0], p1[1])); b = Vector((p2[0], p2[1]))
    d = b - a
    d = d.normalized() if d.length else Vector((1.0, 0.0))
    perp = Vector((-d.y, d.x))                       # in-plane normal to the beam axis
    v = [(a.x - w1 * perp.x, y, a.y - w1 * perp.y),
         (a.x + w1 * perp.x, y, a.y + w1 * perp.y),
         (b.x + w2 * perp.x, y, b.y + w2 * perp.y),
         (b.x - w2 * perp.x, y, b.y - w2 * perp.y)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(0, 1, 2, 3)]); me.update()
    uvl = me.uv_layers.new()
    for i, uv in zip(range(4), [(0, 0), (0, 1), (1, 1), (1, 0)]):
        uvl.data[i].uv = uv                          # V across width: 0/1 at edges, 0.5 at spine
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.data.materials.append(material); return o

def beam(name, p1, p2, w1, w2, rgb, y=-0.06, core_str=3.0, glow_str=1.3, glow_scale=2.4):
    """Convenience: a full beam = wide soft GLOW ribbon + tight bright CORE ribbon.
    Returns (glow_obj, core_obj). Glow sits slightly behind the core in view depth."""
    gm = ribbon_mat(name + "_gm", [min(1.0, c * 0.6) for c in rgb], glow_str, edge=0.95)
    cm = ribbon_mat(name + "_cm", rgb, core_str, edge=0.55)
    g = ribbon(name + "_g", p1, p2, w1 * glow_scale, w2 * glow_scale, gm, y - 0.03)
    c = ribbon(name + "_c", p1, p2, w1, w2, cm, y)
    return g, c

def combined_beam(name, p1, p2, w1, w2, colors, y=-0.05, core_rgb=None, glow_scale=2.6):
    """Co-axial SUPERPOSED beams (e.g. red+green sharing one axis after a dichroic).
    Two separate colored beams at different view-depths make the FRONT color occlude
    the rear one (Y is the view axis) — so a red+green down-leg just looks green. This
    instead draws each color's wide soft GLOW (they overlap and blend) + ONE bright
    core in the MIXED colour, so it reads as a single combined beam (orange for
    red+green). colors = list of rgb tuples; core_rgb auto = normalised sum if omitted."""
    if core_rgb is None:
        s = (len(colors) ** 0.5) or 1.0
        core_rgb = tuple(min(1.0, sum(c[i] for c in colors) / s) for i in range(3))
    for k, rgb in enumerate(colors):
        gm = ribbon_mat(f"{name}_g{k}", [min(1.0, c * 0.7) for c in rgb], 1.2, edge=0.95)
        ribbon(f"{name}_g{k}", p1, p2, w1 * glow_scale, w2 * glow_scale, gm, y - 0.03 - 0.02 * k)
    cm = ribbon_mat(name + "_cm", core_rgb, 3.0, edge=0.55)
    return ribbon(name + "_c", p1, p2, w1, w2, cm, y)

def spot(name, center, r, material, y=-0.05):
    """Small quad with a radial-gradient (spot_mat) at a beam<->component interface.
    center = (x, z); r = scalar half-size, or (rx, rz) for a slightly squashed spot."""
    rx, rz = (r, r) if not isinstance(r, (tuple, list)) else r
    cx, cz = center
    v = [(cx - rx, y, cz - rz), (cx - rx, y, cz + rz), (cx + rx, y, cz + rz), (cx + rx, y, cz - rz)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(0, 1, 2, 3)]); me.update()
    uvl = me.uv_layers.new()
    for i, uv in zip(range(4), [(0, 0), (0, 1), (1, 1), (1, 0)]):
        uvl.data[i].uv = uv
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.data.materials.append(material); return o

def focus_cone(name, nose, sample, w_back, rgb, y=-0.04, glow_scale=2.2):
    """Natural objective focus: a SMOOTH converging beam from the objective nose
    (half-width w_back, wide) to a near-point at the sample (w~0.012), PLUS a soft
    radial glow spot at the focus. nose/sample are (x, z). Returns the focus spot obj.
    (Replaces the hard-edged triangle + hard bright dot that read as 'unnatural'.)"""
    beam(name + "_cone", nose, sample, w_back, 0.012, rgb, y=y, core_str=3.2, glow_str=1.2, glow_scale=glow_scale)
    sm = spot_mat(name + "_sm", [min(1.0, c + 0.4) for c in rgb], 5.0, edge=0.95)
    return spot(name + "_spot", sample, 0.10, sm, y=y - 0.06)

def _color_offsets(colors, step=0.012):
    """Small view-depth offsets for physically collinear overlaid beams."""
    n = len(colors)
    mid = (n - 1) / 2
    return [(i - mid) * step for i in range(n)]

def combined_beam(name, p1, p2, w1, w2, colors, y=-0.06,
                  core_str=3.0, glow_str=1.3, glow_scale=2.4, y_step=0.012):
    """Draw multiple wavelength colors on the same physical beam axis.

    Use after a dichroic or other combiner: the colored ribbons are overlaid with
    tiny Y offsets only to avoid z-fighting, not to imply separate physical paths.
    Returns a flat list of created ribbon objects.
    """
    made = []
    for i, (rgb, dy) in enumerate(zip(colors, _color_offsets(colors, y_step))):
        made.extend(beam(f"{name}_{i}", p1, p2, w1, w2, rgb, y=y + dy,
                         core_str=core_str, glow_str=glow_str, glow_scale=glow_scale))
    return made

def combined_focus_cone(name, nose, sample, w_back, colors, y=-0.04,
                        glow_scale=2.2, y_step=0.012):
    """Draw coaxial combined colors converging naturally through the objective.

    This is the strict-library default for red/green beams after a dichroic:
    draw the same centerline, converge width to the focus, then place soft focal
    spots. Do not draw a fan that spreads after the objective.
    """
    made = []
    for i, (rgb, dy) in enumerate(zip(colors, _color_offsets(colors, y_step))):
        beam(f"{name}_{i}_cone", nose, sample, w_back, 0.012, rgb,
             y=y + dy, core_str=3.2, glow_str=1.2, glow_scale=glow_scale)
        sm = spot_mat(f"{name}_{i}_sm", [min(1.0, c + 0.4) for c in rgb], 5.0, edge=0.95)
        made.append(spot(f"{name}_{i}_spot", sample, 0.10, sm, y=y - 0.06 + dy))
    return made

# ---------------------------------------------------------------------------
# OPTICAL ANCHORS & DEVICE<->BEAM COUPLING HELPERS
# These build ONLY small auxiliary geometry that makes the coupling between a
# beam and a REAL device surface explicit (ports / surface ticks / SLM active
# face / dichroic coating plate / objective pupils / sample slide). They NEVER
# replace V1 library hardware: append the real part first, add these markers ON
# its surfaces, then anchor every beam segment to them (see references/COUPLING.md).
# All sizes scale with AUX so self-drawn helpers stay proportional to the
# appended library parts — set `rh.AUX = <factor>` ONCE per scene, never per-part.
# ---------------------------------------------------------------------------

AUX = 1.0   # unified local scale for ALL self-drawn coupling helpers

def beam_anchor(name, center, y=-0.03, r=0.018, rgb=(1.0, 1.0, 1.0)):
    """Tiny registration dot at an optical anchor (x,z). Build/debug aid so you can
    SEE that a beam endpoint lands on a real surface, not floating in mid-air."""
    sm = spot_mat(name + "_m", rgb, 2.0, edge=0.9)
    return spot(name, center, r * AUX, sm, y=y)

def coupling_port(name, center, color, kind='spot', y=-0.05, r=0.06, strength=4.0):
    """Soft coupling glow at a beam<->surface interface — one of the named anchors:
    laser_port, lens flare, SLM_active_face hit, dichroic transmit/reflect dot,
    sample focus, detector_input_port. kind='spot' (radial glow) | 'ring' (annulus).
    Marks WHERE coupling happens; it does NOT replace the device surface itself."""
    cx, cz = center
    if kind == 'ring':
        em = emis(name + "_m", color, strength, alpha=0.9)
        bpy.ops.mesh.primitive_torus_add(location=(cx, y, cz),
                                         major_radius=r * AUX, minor_radius=0.012 * AUX)
        o = bpy.context.active_object; o.name = name
        o.rotation_euler = _rot((90, 0, 0)); o.data.materials.append(em); smooth(o)
        return o
    sm = spot_mat(name + "_m", color, strength, edge=0.95)
    return spot(name, center, r * AUX, sm, y=y)

def lens_surface_ticks(name, center, half_h, y=0.04, rgb=(0.85, 0.9, 1.0)):
    """Two short chrome ticks at a lens's clear-aperture TOP & BOTTOM edges so the
    beam is visibly entering the aperture CENTRE (lens_entry/exit_surface anchors),
    not clipping the rim. center=(x,z); half_h = aperture half-height."""
    cx, cz = center
    m = mat(name + "_m", rgb, metal=1.0, rough=0.2)
    return [box(f"{name}_{i}", (0.10 * AUX, 0.02, 0.03 * AUX),
                (cx, y, cz + sgn * half_h * AUX), m) for i, sgn in enumerate((1, -1))]

def slm_active_face(name, center, w=0.5, h=0.7, tilt_deg=0.0, y=-0.02,
                    rgb=(0.10, 1.0, 0.30), strength=2.2):
    """Thin glowing rectangle = the SLM's reflective LCOS ACTIVE FACE. The V1
    'Spatial light modulator' is a dark slab with NO active face, so the beam must
    terminate/fold on THIS plane (collimated in -> steered out), not on the housing.
    center=(x,z); tilt_deg about Y to match the SLM's pose. Returns the face object."""
    em = emis(name + "_m", rgb, strength, alpha=0.85)
    return box(name, (w * AUX, 0.015, h * AUX), (center[0], y, center[1]), em,
               rot=(0, tilt_deg, 0))

def dichroic_plate(name, center, diameter=0.7, tilt_deg=45.0, y=0.0,
                   tint=(0.85, 0.55, 0.55), alpha=0.35):
    """Thin TILTED coating disc = the dichroic COATING PLANE (reads as an ellipse
    head-on). Red+green MUST meet ON this plane — the dichroic is never just a
    glowing dot. center=(x,z); rot (90,tilt,0) makes it camera-facing & 45°-tilted."""
    gm = mat(name + "_m", tint, metal=0.0, rough=0.08, transmission=0.6, alpha=alpha)
    return cyl(name, r=diameter * 0.5 * AUX, depth=0.02,
               loc=(center[0], y, center[1]), material=gm, rot=(90, tilt_deg, 0))

def objective_pupil_markers(name, entrance, nose, r=0.16, y=-0.02, rgb=(0.8, 0.85, 0.95)):
    """Two thin camera-facing rings: the objective ENTRANCE PUPIL (back aperture)
    and the EXIT pupil / NOSE. The focus cone must ENTER the entrance ring and EMERGE
    from the nose ring before converging to the sample — light must not glow from the
    barrel centre or side. entrance/nose = (x,z). Returns [entrance_ring, nose_ring]."""
    m = mat(name + "_m", rgb, metal=1.0, rough=0.25)
    rings = []
    for tag, (cx, cz) in (("ent", entrance), ("nose", nose)):
        bpy.ops.mesh.primitive_torus_add(location=(cx, y, cz),
                                         major_radius=r * AUX, minor_radius=0.012 * AUX)
        o = bpy.context.active_object; o.name = f"{name}_{tag}"
        o.rotation_euler = _rot((90, 0, 0)); o.data.materials.append(m); smooth(o)
        rings.append(o)
    return rings

def sample_slide(name, center, w=0.9, h=0.12, y=0.06, rgb=(0.70, 0.80, 0.95), alpha=0.5):
    """A small translucent SAMPLE slide at the focus (the sample_plane anchor) so the
    objective cone visibly TERMINATES on a surface instead of in empty space."""
    gm = mat(name + "_m", rgb, metal=0.0, rough=0.1, transmission=0.7, alpha=alpha)
    return box(name, (w * AUX, 0.12, h * AUX), (center[0], y, center[1]), gm)

# ---------------------------------------------------------------------------
# EXAMPLE-DERIVED 3D-TABLE HELPERS (learned from the ARPL / coherence .blend scenes).
# Convention of those scenes: X right, Y forward (into the table), Z up; the optical
# plane sits at z=ZH (~2 in the examples), sample/cavity axis along Y at the origin,
# the relay arm runs along +X. These build ONLY the structures the V1 pack LACKS
# (layered sample, BS cube, filter, slit, spectrometer, CCD, anchor markers) and must
# be used ALONGSIDE V1 appends (Objective/Biconvex lens/Mirror/Prism/CCD), never
# instead of them. All sizes scale with AUX. See references/EXAMPLE_MAPPINGS.md.
# ---------------------------------------------------------------------------

def optical_anchor_marker(name, loc, r=0.08, rgb=(1.0, 1.0, 1.0)):
    """Tiny emissive sphere at a NAMED optical anchor (input_port / output_port /
    coating_plane / objective_pupil / sample_surface / slit_plane / CCD_sensor_plane).
    Build/registration aid so every beam endpoint is visibly pinned to a real surface."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * AUX, location=loc)
    o = bpy.context.active_object; o.name = name; smooth(o)
    o.data.materials.append(emis(name + "_m", rgb, 2.0)); return o

def layered_sample_stack(name, center, cavity_axis='Y', span=5.0, active_span=2.4,
                         active_rgb=(0.02, 1.0, 0.0)):
    """DBR microcavity sample (ARPL/coherence 样品 = substrate+DBR / 钙钛矿+薄膜 / DBR-top+substrate-top).
    Layers are stacked along cavity_axis; the active (perovskite/film) layer centre is the
    `sample_surface` anchor that the excitation hits and the emission leaves. V1 has NO such
    layered sample -> always custom. Returns {'sample_surface', 'cavity_axis', 'parts'}."""
    cx, cy, cz = center
    ax = {'X': 0, 'Y': 1, 'Z': 2}[cavity_axis]
    def at(off):
        p = [cx, cy, cz]; p[ax] += off; return tuple(p)
    def plate(nm, off, s, t, m):
        dims = [s * AUX, s * AUX, s * AUX]; dims[ax] = t * AUX
        return box(nm, dims, at(off * AUX), m)
    gl = mat(name + "_sub", (0.85, 0.90, 0.95), 0.0, 0.05, transmission=0.85)
    hi = mat(name + "_dbr", (0.52, 0.54, 0.60), 0.0, 0.12)           # TiO2/SiO2 DBR stack (high/low n)
    act = emis(name + "_active", active_rgb, 4.0, alpha=0.9)         # 钙钛矿/薄膜 active emitter
    parts = [plate(name + "_substrate", -0.30, span, 0.20, gl),
             plate(name + "_DBR", -0.16, span, 0.04, hi),
             plate(name + "_active", 0.0, active_span, 0.06, act),
             plate(name + "_DBRtop", 0.16, span * 0.6, 0.04, hi),
             plate(name + "_subtop", 0.30, span * 0.6, 0.20, gl)]
    return {"sample_surface": at(0.0), "cavity_axis": cavity_axis, "parts": parts}

def beam_splitter_cube(name, center, size=4.0, coat_deg=45.0,
                       glass_tint=(0.85, 0.90, 0.95), coat_tint=(0.6, 0.7, 0.95)):
    """Glass beam-splitter CUBE + internal 45° coating plane (BS/BS2 + 平面.001/.004).
    V1 has no cube -> custom; the coating plane alone can be a scaled V1 'Planar lens'.
    The fold/transmit happens ON the coating plane. Returns face-port + coating anchors."""
    cx, cy, cz = center; h = size / 2 * AUX
    cube = box(name, (size * AUX, size * AUX, size * AUX), center,
               mat(name + "_g", glass_tint, 0.0, 0.0, transmission=0.92))
    cube.modifiers.new("b", "BEVEL").width = 0.03
    bpy.ops.mesh.primitive_plane_add(size=1, location=center)
    pl = bpy.context.active_object; pl.name = name + "_coat"
    pl.scale = (size * 1.41 * AUX, size * AUX, 1)
    pl.rotation_euler = _rot((90, 0, coat_deg))      # vertical diagonal across the cube
    pl.data.materials.append(emis(name + "_coatm", coat_tint, 0.4, alpha=0.25))
    return {"coating_plane": center,
            "port_negX": (cx - h, cy, cz), "port_posX": (cx + h, cy, cz),
            "port_negY": (cx, cy - h, cz), "port_posY": (cx, cy + h, cz)}

def filter_plate(name, center, normal='X', diameter=4.0, tint=(0.15, 1.0, 0.35), alpha=0.5):
    """Thin tinted glass long-pass FILTER (滤波片): passes the longer-λ emission, blocks the
    excitation. `normal` = the beam axis it sits across. V1: a scaled 'Planar lens' also works.
    Returns {'input_port','output_port'} on the two faces."""
    ax = {'X': 0, 'Y': 1, 'Z': 2}[normal]
    dims = [diameter * AUX, diameter * AUX, diameter * AUX]; dims[ax] = 0.2 * AUX
    box(name, dims, center, mat(name + "_m", tint, 0.0, 0.05, transmission=0.7, alpha=alpha))
    cx, cy, cz = center; p1 = [cx, cy, cz]; p2 = [cx, cy, cz]
    p1[ax] -= 0.1 * AUX; p2[ax] += 0.1 * AUX
    return {"input_port": tuple(p1), "output_port": tuple(p2)}

def spectrometer_slit(name, center, beam_axis='X', gap=0.5, blade=2.3, height=3.2):
    """Spectrometer ENTRANCE SLIT (狭缝): two dark blades with a `gap` between them; the slit
    opening runs vertical (Z). Beam travels along beam_axis and focuses INTO the gap.
    V1 has none -> always custom. Returns {'slit_plane'}."""
    cx, cy, cz = center
    baxis = {'X': 0, 'Y': 1, 'Z': 2}[beam_axis]
    lat = 1 if beam_axis == 'X' else 0          # blades separated lateral to the beam, in-plane
    m = mat(name + "_m", (0.04, 0.04, 0.05), 0.2, 0.4)
    for s in (1, -1):
        p = [cx, cy, cz]; p[lat] += s * (gap / 2 + blade / 2) * AUX
        d = [blade * AUX, blade * AUX, height * AUX]; d[baxis] = 0.18 * AUX
        box(f"{name}_blade{'P' if s > 0 else 'M'}", d, tuple(p), m)
    return {"slit_plane": center}

def spectrometer_body(name, center, size=(9.0, 16.0, 4.4), input_face='-X'):
    """Spectrometer housing (光谱仪): dark instrument box. Returns {'input_port'} on input_face."""
    o = box(name, [s * AUX for s in size], center, mat(name + "_m", (0.05, 0.05, 0.06), 0.17, 0.3))
    o.modifiers.new("b", "BEVEL").width = 0.05
    ax = {'X': 0, 'Y': 1, 'Z': 2}[input_face[-1]]; sgn = -1 if input_face[0] == '-' else 1
    port = list(center); port[ax] += sgn * size[ax] / 2 * AUX
    return {"input_port": tuple(port)}

def ccd_camera_body(name, center, sensor_face='-Y', size=5.4):
    """CCD / camera module (CCD + 立方体 stack): dark body + a lighter sensor window plate.
    V1 'CCD Camera' can replace the body; keep this for the sensor_plane anchor. Returns {'sensor_plane'}."""
    body = box(name, (size * AUX, size * 0.8 * AUX, size * AUX), center,
               mat(name + "_body", (0.05, 0.05, 0.06), 0.17, 0.3))
    body.modifiers.new("b", "BEVEL").width = 0.05
    ax = {'X': 0, 'Y': 1, 'Z': 2}[sensor_face[-1]]; sgn = -1 if sensor_face[0] == '-' else 1
    sp = list(center); sp[ax] += sgn * size * 0.4 * AUX
    sd = [size * 0.9 * AUX, size * 0.9 * AUX, size * 0.9 * AUX]; sd[ax] = 0.1 * AUX
    box(name + "_sensor", sd, tuple(sp), mat(name + "_sensorm", (0.10, 0.10, 0.14), 0.0, 0.1))
    return {"sensor_plane": tuple(sp)}

# ---------------------------------------------------------------------------
# SHG / FILTER / PRISM helpers (from the nonlinear-optics + interferometer build).
# Rotation here is in DEGREES — rh.cyl/box convert internally via _rot(); NEVER pass
# math.radians(...) to these (double-conversion makes 90° -> ~1.5° and the part lies flat).
# ---------------------------------------------------------------------------

def filter_disc(name, center, beam_axis='X', diameter=3.0, thickness=0.14, tilt_deg=12,
                tint=(0.9, 0.9, 0.3), alpha=0.55, metal=0.0, rough=0.1):
    """Thin tinted DISC that STANDS UPRIGHT across the beam so light passes THROUGH its face
    (polarizer / waveplate / colour filter). `beam_axis` = the axis the light travels along;
    the disc normal is set ALONG it (NOT lying flat on the table). A small tilt_deg gives the
    realistic slight-AOI look. For a mirror use metal=1.0, alpha=1.0. Returns the disc."""
    rot = {'X': (0, 90, tilt_deg), 'Y': (90, 0, tilt_deg), 'Z': (0, 0, 0)}[beam_axis]  # DEGREES
    m = mat(name + "_m", tint, metal, rough, alpha=alpha)
    return cyl(name, diameter / 2 * AUX, thickness * AUX, center, m, rot=rot)

def nonlinear_crystal(name, center, size=(1.6, 1.6, 2.4), out_rgb=(0.06, 1.0, 0.10), glow=2.6):
    """SHG / nonlinear crystal: a small translucent block that GLOWS the CONVERTED colour
    (pump in -> frequency-doubled out, e.g. red->green). Draw the pump beam INTO one face and
    the converted beam OUT the far face (both end-caps hidden inside). Keep `glow` LOW
    (~2-3): high strength clips every channel to white — `secondary_channel x glow <= ~0.7`."""
    o = box(name, [s * AUX for s in size], center, emis(name + "_m", out_rgb, glow, alpha=0.9))
    o.modifiers.new("b", "BEVEL").width = 0.08
    return o

def glass_cube(name, center, size=3.0, tint=(0.88, 0.93, 0.97)):
    """Clear glass cube — a dispersing prism / generic transmissive cube the beam passes through."""
    o = box(name, (size * AUX, size * AUX, size * AUX), center, mat(name + "_m", tint, 0.0, 0.02, transmission=0.92))
    o.modifiers.new("b", "BEVEL").width = 0.06
    return o

# ---------------------------------------------------------------------------
# SCENE SELF-CHECK — catch the recurring physics/placement bugs BEFORE rendering.
# Heuristic (needs no metadata): emission-clip (colour washes to white), flat
# transmissive plates (filter/waveplate lying on the table), floating beam
# endpoints (not on any device). Run validate_optical_scene() after building.
# ---------------------------------------------------------------------------

def _emission_of(m):
    """Return (rgb, strength) if material m REALLY emits (non-black colour × strength>0), else None.
    NB: Principled 'Emission Strength' defaults to 1.0 with a BLACK colour in Blender 4+/5 — that is
    NOT emission, so we require a non-black emission colour."""
    if not m or not m.use_nodes:
        return None
    e = next((n for n in m.node_tree.nodes if n.type == 'EMISSION'), None)
    if e:
        col = tuple(e.inputs['Color'].default_value)[:3]; st = e.inputs['Strength'].default_value
        return (col, st) if (st > 0 and max(col) > 0.01) else None
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b and 'Emission Strength' in b.inputs:
        es = b.inputs['Emission Strength'].default_value
        col = tuple(b.inputs['Emission Color'].default_value)[:3]
        if es > 0 and max(col) > 0.01:
            return (col, es)
    return None

def _world_aabb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
    mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
    return mn, mx

def _pt_aabb_dist(p, mn, mx):
    dx = max(mn.x - p.x, 0, p.x - mx.x); dy = max(mn.y - p.y, 0, p.y - mx.y); dz = max(mn.z - p.z, 0, p.z - mx.z)
    return (dx * dx + dy * dy + dz * dz) ** 0.5

def validate_optical_scene(float_thresh=1.0, ignore=('Floor', 'Panel', 'Table'), report=True):
    """Scan the scene and flag the recurring optical-figure bugs. Returns a list of issue
    strings (also prints a report). Run it BEFORE the final render.
      - EMISSION-CLIP : a coloured emission whose secondary channel × strength > 1 (washes to white).
      - FLAT-FILTER   : a thin transmissive plate whose normal points up (‖Z) = lying flat, not across the beam.
      - FLOAT-BEAM    : a beam end that is not within `float_thresh` of any device (no surface to couple to)."""
    issues = []
    try: bpy.context.view_layer.update()      # refresh matrices (rotations set just before are stale otherwise)
    except Exception: pass
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and not any(k in o.name for k in ignore)]

    def is_beam(o):
        # a beam is PURE emission (every material emits, no glass/metal surface) AND elongated;
        # this keeps glass cubes ("BS"/"BlueCube") and detectors (emissive windows + dark body) OUT.
        mats = [s.material for s in o.material_slots if s.material]
        if not mats or not all(_emission_of(m) for m in mats):
            return False
        d = [x for x in o.dimensions if x > 1e-4] or [1]
        return max(d) > 2.5 * min(d)

    beams = [o for o in objs if is_beam(o)]
    devices = [o for o in objs if o not in beams]

    # 1) emission clipping (hue wash to white)
    seen = set()
    for o in objs:
        for s in o.material_slots:
            m = s.material
            if not m or m.name in seen:
                continue
            seen.add(m.name)
            em = _emission_of(m)
            if not em:
                continue
            rgb, st = em; mx = max(rgb)
            if mx <= 0 or st <= 1:
                continue
            secs = [c for c in rgb if c < 0.6 * mx]          # secondary (should stay dim for a saturated hue)
            if secs and max(secs) * st > 1.0:
                issues.append(f"EMISSION-CLIP: '{m.name}' colour may wash to WHITE "
                              f"(secondary {max(secs):.2f}×{st:.1f}={max(secs)*st:.1f}>1) — lower strength.")

    # 2) flat transmissive plates (filter / waveplate / polarizer lying on the table)
    for o in devices:
        d = list(o.dimensions)
        if min(d) < 1e-4 or min(d) / max(d) > 0.22:
            continue                                          # not a thin plate
        transmissive = False
        for s in o.material_slots:
            m = s.material
            if m and m.use_nodes:
                b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if b:
                    a = b.inputs['Alpha'].default_value if 'Alpha' in b.inputs else 1.0
                    tr = b.inputs['Transmission Weight'].default_value if 'Transmission Weight' in b.inputs else 0.0
                    metal = b.inputs['Metallic'].default_value if 'Metallic' in b.inputs else 0.0
                    if (a < 0.95 or tr > 0.1) and metal < 0.5:   # a transmissive FILTER, not a (metal) mirror
                        transmissive = True
        if not transmissive:
            continue
        thin = d.index(min(d))
        n_local = Vector([(1.0 if i == thin else 0.0) for i in range(3)])
        n_world = (o.matrix_world.to_3x3() @ n_local).normalized()
        if abs(n_world.z) > 0.8:
            issues.append(f"FLAT-FILTER: '{o.name}' thin transmissive plate lies FLAT (normal ‖ Z) — "
                          f"stand it upright across the beam (rh.filter_disc).")

    # 3) floating beam endpoints (not near any device)
    dev_aabb = [_world_aabb(o) for o in devices]
    for b in beams:
        mn, mx = _world_aabb(b); ext = mx - mn; ctr = (mn + mx) / 2
        ax = max(range(3), key=lambda i: ext[i])
        axis = Vector([(1.0 if i == ax else 0.0) for i in range(3)])
        for sgn, lbl in ((-1, 'start'), (1, 'end')):
            ep = ctr + axis * (ext[ax] / 2 * sgn)
            nearest = min((_pt_aabb_dist(ep, a, b2) for (a, b2) in dev_aabb), default=1e9)
            if nearest > float_thresh:
                issues.append(f"FLOAT-BEAM: '{b.name}' {lbl} is {nearest:.1f} from the nearest device "
                              f"(> {float_thresh}) — anchor it to a surface / hide it inside the source.")

    if report:
        print(f"validate_optical_scene: {len(beams)} beams, {len(devices)} devices, {len(issues)} issue(s)")
        for s in issues:
            print("  ⚠", s)
        if not issues:
            print("  ✓ no issues found")
    return issues

# ---------------------------------------------------------------------------
# COUPLING-FACE / ANCHOR helpers (registry-aligned: see references/ASSET_REGISTRY.md +
# SCENE_SCHEMA.md). These add ONLY the coupling surface / anchor a V1 part lacks — never
# the main device. Rotation in DEGREES. All scale with AUX.
# ---------------------------------------------------------------------------

def beam_splitter_coating(name, center, angle=45.0, size=3.0, tint=(0.6, 0.7, 0.95)):
    """Just the internal 45° BS COATING PLANE (the surface where transmit/reflect happens) — not the glass
    cube. Drop it on a V1 'Planar lens' substrate or inside a glass_cube. Defines a `coating_plane` anchor."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=center)
    o = bpy.context.active_object; o.name = name
    o.scale = (size * 1.41 * AUX, size * AUX, 1)
    o.rotation_euler = _rot((90, 0, angle))      # vertical diagonal across the cube
    o.data.materials.append(emis(name + "_m", tint, 0.4, alpha=0.25))
    return o

def ccd_sensor_plane(name, center, size=3.0, normal='-Y', rgb=(0.10, 0.10, 0.14)):
    """Just the CCD/camera SENSOR PLANE (the `sensor_plane` anchor) — pair with a V1 'CCD Camera' body.
    `normal` = the face the light enters. Thin plate facing that axis."""
    ax = {'X': 0, 'Y': 1, 'Z': 2}[normal[-1]]
    dims = [size * AUX, size * AUX, size * AUX]; dims[ax] = 0.08 * AUX
    return box(name, dims, center, mat(name + "_m", rgb, 0.0, 0.1))

def sample_stack(name, center, layers, cavity_axis='Y'):
    """Generic layered sample from a LIST of layer specs (vs the preset `layered_sample_stack`).
    Each layer dict: {id, span, thick, offset, color, emit(bool), strength}. The emissive (active) layer's
    centre becomes the `sample_surface` anchor. Returns {'sample_surface','parts','cavity_axis'}."""
    cx, cy, cz = center; ax = {'X': 0, 'Y': 1, 'Z': 2}[cavity_axis]
    parts = []; surf = tuple(center)
    for i, L in enumerate(layers):
        p = [cx, cy, cz]; p[ax] += L.get('offset', 0.0) * AUX
        dims = [L.get('span', 3.0) * AUX] * 3; dims[ax] = L.get('thick', 0.1) * AUX
        col = L.get('color', (0.8, 0.85, 0.9))
        if L.get('emit'):
            m = emis(f"{name}_{i}m", col, L.get('strength', 3.0), alpha=0.9); surf = tuple(p)
        else:
            m = mat(f"{name}_{i}m", col, 0.0, 0.08, transmission=0.6)
        parts.append(box(f"{name}_{L.get('id', i)}", dims, tuple(p), m))
    return {"sample_surface": surf, "parts": parts, "cavity_axis": cavity_axis}

def bevel(obj, width, segments=2):
    md = obj.modifiers.new("bev", "BEVEL")
    md.width = width; md.segments = segments
    return md

def bool_cut(target, cutter):
    md = target.modifiers.new("cut", "BOOLEAN")
    md.operation = 'DIFFERENCE'; md.object = cutter
    bpy.context.view_layer.objects.active = target
    try:
        bpy.ops.object.modifier_apply(modifier=md.name)
    except Exception as e:
        print("bool apply failed:", e)
    bpy.data.objects.remove(cutter, do_unlink=True)

def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True

def scene_rig():
    """Reset + panel + lavender world + soft studio lights + frontal slightly-tilted camera."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for blk in list(bpy.data.meshes): bpy.data.meshes.remove(blk)
    for blk in list(bpy.data.materials): bpy.data.materials.remove(blk)
    for blk in list(bpy.data.curves): bpy.data.curves.remove(blk)
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE'
    try:
        scn.eevee.use_raytracing = True
        scn.eevee.taa_render_samples = 64
    except Exception: pass
    scn.view_settings.view_transform = 'Standard'
    scn.view_settings.look = 'None'
    scn.view_settings.exposure = 0.0
    # world = lavender border
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    scn.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.79, 0.80, 0.93, 1)
    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs['Background'], nt.nodes.new('ShaderNodeOutputWorld').inputs['Surface'])
    # white panel (receives soft component shadows)
    pm = mat("PanelWhite", (0.93, 0.93, 0.95), 0.0, 0.65, emit=(0.93, 0.93, 0.95), estr=0.12)
    p = box("Panel", (10.0, 0.30, 5.9), (0, 0.70, 0), pm)
    bevel(p, 0.12, 4)
    # lights: soft top-front key + fills
    def area(nm, loc, en, sz, tgt=(0, 0, 0)):
        bpy.ops.object.light_add(type='AREA', location=loc)
        L = bpy.context.active_object; L.name = nm
        L.data.energy = en; L.data.size = sz
        L.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return L
    area("Key", (-2.5, -7.0, 6.5), 900, 9)
    area("Fill", (3.0, -8.0, 0.5), 350, 10)
    area("Front", (0.0, -9.0, 1.0), 250, 12)
    # camera ~12 deg down-tilt, frames panel + border
    bpy.ops.object.camera_add(location=(0.0, -11.8, 1.55))
    cam = bpy.context.active_object; cam.name = "Cam"
    cam.data.lens = 44
    cam.rotation_euler = (Vector((0, 0, -0.30)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = cam
    scn.render.resolution_x = 1680; scn.render.resolution_y = 1015
    return cam

def render(path, samples=64, res=(1680, 1015)):
    scn = bpy.context.scene
    try: scn.eevee.taa_render_samples = samples
    except Exception: pass
    scn.render.image_settings.file_format = 'PNG'
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path

# ---------------------------------------------------------------------------
# ---- promoted figure builders (DHM / THz-TDS) ----
# Generalised, AUX-scaled versions of the per-scene custom builders developed
# inline in render_thz_tds.py (parabolic mirror, photoconductive antenna, EO /
# sample slab, balanced detector, grouping frame) and render_dhm.py (rainbow
# dispersion grating, gridded spatial-filter sample, aperture stop, machine-
# vision camera body) — the parts the V1 library lacks. Each takes a `center`
# plus size/colour/orientation args; rotation is in DEGREES (box/cyl/cone apply
# _rot internally — never pass math.radians here). Set rh.AUX once per scene.
# `face_dir` / `beam_axis` are axis letters 'X' | 'Y' | 'Z' (the through axis).
# ---------------------------------------------------------------------------

_AXIS = {'X': 0, 'Y': 1, 'Z': 2}

def parabolic_mirror(name, center, normal, mouth=2.7, throat=0.7, depth=1.8,
                     tint=(0.86, 0.52, 0.22), metal=0.92, rough=0.15):
    """Off-axis-style parabolic horn mirror (THz-TDS PM1/PM2): a copper cone whose
    wide mouth opens toward `normal` and tapers to a throat. `center` = (x,y,z);
    `normal` = the direction the mouth faces (e.g. outs-ins of its beams, or the
    through direction). mouth/throat/depth are radii & length (× AUX). Returns the cone."""
    m = mat(name + "_m", tint, metal=metal, rough=rough)
    o = cone(name, mouth * AUX, throat * AUX, depth * AUX, center, m)
    nv = Vector(normal).normalized()
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(
        Vector((-nv.x, -nv.y, -nv.z))).to_euler()   # quat -> radians, set directly (not via _rot)
    smooth(o)
    return o

def group_frame(name, x0, y0, x1, y1, z=2.0, height=0.6, thick=0.16,
                tint=(0.62, 0.62, 0.68), metal=0.3, rough=0.6):
    """Thin rectangular grouping frame (the reference's dashed boxes around the
    Delay Stage / THz QWP region). Four matte bars on the rectangle (x0,y0)-(x1,y1)
    centred at table height `z`. Kept matte (NOT emissive) so the validator never
    mis-classifies it as a beam. Returns the four bar objects [N, S, E, W]."""
    m = mat(name + "_m", tint, metal=metal, rough=rough)
    t, h = thick * AUX, height * AUX
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = abs(x1 - x0), abs(y1 - y0)
    return [box(name + "_n", (w, t, h), (cx, y1, z), m),
            box(name + "_s", (w, t, h), (cx, y0, z), m),
            box(name + "_e", (t, d, h), (x1, cy, z), m),
            box(name + "_w", (t, d, h), (x0, cy, z), m)]

def antenna_emitter(name, center, chip=(2.4, 1.0, 2.4), dome_r=1.0, dome_y=-0.9,
                    chip_rgb=(0.12, 0.12, 0.16), dome_rgb=(0.75, 0.82, 0.95)):
    """Photoconductive THz antenna: a dark semiconductor chip box with a translucent
    silicon collimating dome in front of it. `center` = chip centre (x,y,z); the dome
    sits at center + (0, dome_y, 0) (× AUX). Returns (chip_obj, dome_obj)."""
    c = box(name + "_chip", tuple(s * AUX for s in chip), center,
            mat(name + "_c", chip_rgb, metal=0.4, rough=0.5))
    dm = mat(name + "_d", dome_rgb, metal=0.0, rough=0.1, transmission=0.5, alpha=0.5)
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=dome_r * AUX, location=(center[0], center[1] + dome_y * AUX, center[2]))
    d = bpy.context.active_object; d.name = name + "_dome"
    d.data.materials.append(dm); smooth(d)
    return c, d

def balanced_detector(name, center, size=(7.2, 2.6, 2.8), port_r=0.5, port_dx=2.5,
                      port_dy=-1.45, body_rgb=(0.28, 0.55, 0.28)):
    """Balanced photodetector (THz-TDS Bal. Det.): a green instrument box with two
    photodiode input ports on its lower face (beams arrive from below). `center` =
    body centre (x,y,z); ports at center ± port_dx in X, offset port_dy in Y (× AUX).
    Returns [body, portA, portB]."""
    body = box(name, tuple(s * AUX for s in size), center,
               mat(name + "_m", body_rgb, metal=0.3, rough=0.5))
    pm = mat(name + "_p", (0.05, 0.05, 0.07), metal=0.6, rough=0.35)
    parts = [body]
    for dx, tag in ((port_dx, "a"), (-port_dx, "b")):
        parts.append(cyl(name + "_port" + tag, port_r * AUX, 0.3 * AUX,
                         (center[0] + dx * AUX, center[1] + port_dy * AUX, center[2]),
                         pm, rot=(90, 0, 0)))
    return parts

def eo_slab(name, center, beam_axis, tint, size=2.8, thick=0.35, alpha=0.55,
            transmission=0.5, rough=0.12):
    """Electro-optic / sample slab the beam passes THROUGH (THz-TDS EO crystal &
    sample). A translucent square plate made thin along `beam_axis` ('X'|'Y'|'Z' =
    the through direction). `tint` colours it (e.g. green for the EO crystal). All
    sizes × AUX. Returns the slab object."""
    dims = [size * AUX, size * AUX, size * AUX]
    dims[_AXIS[beam_axis]] = thick * AUX
    return box(name, dims, center,
               mat(name + "_m", tint, metal=0.0, rough=rough,
                   transmission=transmission, alpha=alpha))

def rainbow_grating(name, center, face_dir='Y', height=3.6, width=2.6, thick=0.16,
                    strength=1.8, frame_rgb=(0.05, 0.05, 0.07),
                    cols=((1, 0.02, 0.02), (1, 0.45, 0.0), (1, 1, 0.0),
                          (0.05, 1, 0.1), (0.05, 0.55, 1.0), (0.45, 0.05, 1.0))):
    """Dispersion diffraction grating (DHM): a stack of emissive colour stripes
    showing the rainbow, with a dark surround frame. `face_dir` = the axis the
    rainbow face is thin along / faces toward the camera ('Y' = toward a -Y camera).
    Stripes are stacked vertically in Z. All sizes × AUX. Returns the list of
    objects (stripes + frame)."""
    ax = _AXIS[face_dir]
    H, W, T = height * AUX, width * AUX, thick * AUX
    sh = H / len(cols)
    made = []
    for i, c in enumerate(cols):
        z = center[2] - H / 2 + (i + 0.5) * sh
        dims = [W, W, W]; dims[ax] = T; dims[2] = sh * 0.94
        made.append(box(f"{name}_s{i}", tuple(dims), (center[0], center[1], z),
                        emis(f"{name}_m{i}", c, strength)))
    fr = mat(name + "_fr", frame_rgb, metal=0.4, rough=0.55)
    fdims = [W * 1.18, W * 1.18, H * 1.10]; fdims[ax] = T * 0.55
    foff = [center[0], center[1], center[2]]; foff[ax] += 0.07 * AUX
    made.append(box(name + "_frame", tuple(fdims), tuple(foff), fr))
    return made

def grid_sample(name, center, beam_axis='Y', n=4, plate=3.0, thick=0.14, pitch=0.70,
                plate_rgb=(0.82, 0.86, 0.95), dot_rgb=(0.07, 0.07, 0.10)):
    """Gridded spatial-filter / sample plate (DHM 'spatial filter'): a thin
    translucent square plate (thin along `beam_axis`) carrying an n×n grid of small
    dark dots on its face. `center` = plate centre (x,y,z); `pitch` = dot spacing;
    `n` = dots per side. All sizes × AUX. Returns the list of objects (plate + dots)."""
    ax = _AXIS[beam_axis]
    pdims = [plate * AUX, plate * AUX, plate * AUX]; pdims[ax] = thick * AUX
    gm = mat(name + "_plate", plate_rgb, metal=0.0, rough=0.08, transmission=0.7, alpha=0.4)
    made = [box(name + "_plate", tuple(pdims), center, gm)]
    dm = mat(name + "_dot", dot_rgb, metal=0.2, rough=0.5)
    ddims = [0.24 * AUX, 0.24 * AUX, 0.24 * AUX]; ddims[ax] = 0.17 * AUX
    # lay the n×n grid in the plate's two in-plane axes (everything except beam_axis)
    plane = [i for i in range(3) if i != ax]
    span = (n - 1) * pitch * AUX
    for a in range(n):
        for b in range(n):
            off = [0.0, 0.0, 0.0]
            off[plane[0]] = -span / 2 + a * pitch * AUX
            off[plane[1]] = -span / 2 + b * pitch * AUX
            loc = (center[0] + off[0], center[1] + off[1], center[2] + off[2])
            made.append(box(f"{name}_d{a}{b}", tuple(ddims), loc, dm))
    return made

def aperture_stop(name, center, beam_axis='X', plate=1.9, thick=0.16, hole_r=0.13,
                  plate_rgb=(0.06, 0.06, 0.08), hole_rgb=(1, 1, 1), hole_strength=1.3):
    """Aperture / pinhole spatial-filter stop (DHM sf2): a thin dark plate (thin
    along `beam_axis`) with a small bright on-axis hole the beam passes through.
    `center` = (x,y,z). All sizes × AUX. Returns (plate_obj, hole_obj)."""
    ax = _AXIS[beam_axis]
    pdims = [plate * AUX, plate * AUX, plate * AUX]; pdims[ax] = thick * AUX
    dm = mat(name + "_m", plate_rgb, metal=0.35, rough=0.6)
    p = box(name + "_plate", tuple(pdims), center, dm)
    # cylinder hole bored along beam_axis: cyl axis is local Z, so rotate it onto the axis
    rot = {'X': (0, 90, 0), 'Y': (90, 0, 0), 'Z': (0, 0, 0)}[beam_axis]   # DEGREES
    h = cyl(name + "_hole", hole_r * AUX, 0.22 * AUX, center,
            emis(name + "_h", hole_rgb, hole_strength), rot=rot)
    return p, h

def camera_body(name, center, face_dir='X', barrel_r=1.55, length=2.6,
                sensor_rgb=(0.12, 0.42, 1.0), sensor_strength=2.0,
                body_rgb=(0.07, 0.07, 0.09)):
    """Cylindrical machine-vision camera (DHM camera): a dark barrel with a front
    bezel and a bright glowing sensor face, matching a real camera better than the
    hexagonal V1 CCD. `face_dir` = the axis the barrel lies along; the sensor faces
    the -face_dir side (toward the incoming beam). `center` = barrel centre (x,y,z).
    All sizes × AUX. Returns [barrel, bezel, sensor_face]."""
    ax = _AXIS[face_dir]
    rot = {'X': (0, 90, 0), 'Y': (90, 0, 0), 'Z': (0, 0, 0)}[face_dir]   # DEGREES
    body = mat(name + "_body", body_rgb, metal=0.55, rough=0.4)
    rim = mat(name + "_rim", (0.04, 0.04, 0.05), metal=0.6, rough=0.35)
    barrel = cyl(name + "_body", barrel_r * AUX, length * AUX, center, body, rot=rot)
    smooth(barrel)
    # bezel + sensor sit on the -face_dir end of the barrel
    front = [center[0], center[1], center[2]]
    front[ax] -= (length / 2 + 0.225) * AUX
    bez = cyl(name + "_bez", (barrel_r + 0.07) * AUX, 0.45 * AUX, tuple(front), rim, rot=rot)
    smooth(bez)
    face = [center[0], center[1], center[2]]
    face[ax] -= (length / 2 + 0.35) * AUX
    sensor = cyl(name + "_face", (barrel_r - 0.15) * AUX, 0.12 * AUX, tuple(face),
                 emis(name + "_face_m", sensor_rgb, sensor_strength), rot=rot)
    smooth(sensor)
    return [barrel, bez, sensor]
