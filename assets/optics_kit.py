"""
optics_kit.py  -- parametric optical-element library for drawing scientific
optical-path / lab-setup diagrams in Blender (tested on Blender 5.1.x, EEVEE Next).

USAGE (inside Blender, e.g. via the blender MCP execute_blender_code):
    import sys, importlib
    sys.path.insert(0, r"<this-skill>/assets")
    import optics_kit as ok
    importlib.reload(ok)              # pick up edits
    ok.reset_scene()
    ok.studio()                      # board + lights + front pseudo-3D camera
    ok.laser_head((-5,0,8), label="Pump Laser")
    ok.lens((-1,0,8), axis='X', label="Focus Lens")
    ok.beam((-3.6,-0.25,8), (5,-0.25,8), 532)
    ...
    ok.render(r"C:\\path\\out.png")

CONVENTIONS (frontal pseudo-3D, matches the reference style):
    X = left/right (+X right), Z = up/down (+Z up),
    Y = depth toward camera (camera sits at large -Y, looks +Y). Put beams a touch
    in front of components at Y=-0.25; draw collinear beams as small X- or Y-rails.

PHYSICS BAKED IN (the rules that are easy to get wrong -- see OPTICS_REFERENCE.md):
    * dichroic(): you state transmit='short'|'long'; transmit = undeviated straight
      beam, reflect = 90-deg fold. Geometry (where the other ports are) dictates which.
    * objective_focus_cone(): cone half-angle = asin(NA/n) held EXACT; spot scales with wavelength.
    * wavelength_to_rgb(): 532 etc. real colors; >=780 nm -> FALSE-COLOR red (caption it!).
    * beam(): emissive core cone + transparent halo cone; colors entered LINEAR.
"""

import bpy, math
from mathutils import Vector

# ----------------------------------------------------------------------------- units / color
def srgb_to_linear(c):
    return tuple((v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4) for v in c)

# hand-tuned LINEAR emission colors for common laser lines (gamut-mapped, read well)
LASER_LINES = {
    405: (0.30, 0.00, 1.00),   # violet
    445: (0.10, 0.02, 1.00),   # blue
    488: (0.00, 0.55, 1.00),   # cyan-blue (Ar+)
    515: (0.10, 1.00, 0.02),   # green (fiber 2x)
    532: (0.033, 1.00, 0.00),  # green (doubled Nd:YAG)  <-- canonical
    561: (0.45, 1.00, 0.00),   # yellow-green
    594: (1.00, 0.45, 0.00),   # orange
    633: (1.00, 0.05, 0.02),   # HeNe red
    660: (1.00, 0.02, 0.005),  # deep red diode
    780: (1.00, 0.010, 0.004), # NIR  (false-color)
    808: (1.00, 0.010, 0.004),
    980: (1.00, 0.010, 0.004),
    1064:(1.00, 0.010, 0.004), # Nd:YAG fundamental (false-color)
    1310:(1.00, 0.010, 0.005), # telecom O-band (false-color)
    1550:(1.00, 0.010, 0.005), # telecom C-band (false-color)  <-- canonical probe
}

def is_visible(nm):
    return 380 <= nm <= 700

def wavelength_to_rgb(nm, linear=True):
    """Return an emission color for a wavelength.
    Visible -> perceptual color; >=700 nm -> FALSE-COLOR red (remember to caption it).
    Returns LINEAR triplet by default (what Blender node default_value expects)."""
    nm = float(nm)
    # snap to a known laser line if very close
    for k, v in LASER_LINES.items():
        if abs(nm - k) <= 3:
            return v if linear else None
    if nm >= 700:   # invisible IR -> false-color red
        return (1.0, 0.012, 0.005)
    # Dan Bruton visible-spectrum approximation -> sRGB -> linear
    if nm < 380: nm = 380
    if 380 <= nm < 440: r,g,b = -(nm-440)/(440-380), 0.0, 1.0
    elif 440 <= nm < 490: r,g,b = 0.0, (nm-440)/(490-440), 1.0
    elif 490 <= nm < 510: r,g,b = 0.0, 1.0, -(nm-510)/(510-490)
    elif 510 <= nm < 580: r,g,b = (nm-510)/(580-510), 1.0, 0.0
    elif 580 <= nm < 645: r,g,b = 1.0, -(nm-645)/(645-580), 0.0
    else: r,g,b = 1.0, 0.0, 0.0
    srgb = (max(0,min(1,r)), max(0,min(1,g)), max(0,min(1,b)))
    return srgb_to_linear(srgb) if linear else srgb

def na_to_half_angle(NA, n=1.0):
    """Objective marginal-ray half-angle in degrees: theta = asin(NA/n)."""
    return math.degrees(math.asin(min(0.999, NA/n)))

# ----------------------------------------------------------------------------- material cache
_M = bpy.data.materials
def _emission(name, lin_rgb, strength, alpha=1.0, blended=False):
    m = _M.get(name) or _M.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*lin_rgb, 1.0); e.inputs['Strength'].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value = alpha
        nt.links.new(tr.outputs['BSDF'], mix.inputs[1]); nt.links.new(e.outputs['Emission'], mix.inputs[2])
        nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
        if blended:
            try: m.surface_render_method = 'BLENDED'
            except Exception: pass
    else:
        nt.links.new(e.outputs['Emission'], out.inputs['Surface'])
    return m

def _principled(name, **kw):
    m = _M.get(name) or _M.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items():
        if k in b.inputs:
            try: b.inputs[k].default_value = v
            except Exception: pass
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m

# canonical material presets (optical constants at visible/NIR; see OPTICS_REFERENCE.md)
GLASS = {
    'N-BK7':       dict(IOR=1.5195, Base=(0.86,0.94,0.97)),   # crown glass @532
    'fused_silica':dict(IOR=1.4607, Base=(0.90,0.95,0.98)),
    'Si':          dict(IOR=3.47,   Base=(0.07,0.07,0.08)),   # silicon @1550 (NOT 3.88)
    'SiO2':        dict(IOR=1.44,   Base=(0.80,0.86,0.88)),
}
METAL = {
    'aluminum':        dict(Base=(0.78,0.79,0.82), Rough=0.42),  # brushed Al housing
    'protected_silver':dict(Base=(0.97,0.96,0.91), Rough=0.02),  # ~98% mirror
    'protected_al':    dict(Base=(0.91,0.91,0.92), Rough=0.03),
    'gold':            dict(Base=(1.00,0.766,0.336), Rough=0.12),
    'anodized_black':  dict(Base=(0.05,0.05,0.06), Rough=0.5),
    'dark':            dict(Base=(0.18,0.19,0.22), Rough=0.45),
    'mid':             dict(Base=(0.55,0.57,0.60), Rough=0.40),
}
def glass_mat(kind):
    p = GLASS[kind]; name = f"glass_{kind}"
    m = _principled(name, **{'Base Color':(*p['Base'],1), 'Metallic':0.0, 'Roughness':0.0,
                             'Transmission Weight':1.0, 'IOR':p['IOR'], 'Coat Weight':0.25})
    for a in ("use_screen_refraction","use_raytrace_refraction"):
        try: setattr(m, a, True)
        except Exception: pass
    return m
def metal_mat(kind):
    p = METAL[kind]; name = f"metal_{kind}"
    return _principled(name, **{'Base Color':(*p['Base'],1), 'Metallic':1.0, 'Roughness':p['Rough'],
                                'Coat Weight':0.12})
def _flat(name, col, rough=0.6, emit=0.0):
    kw = {'Base Color':(*col,1), 'Metallic':0.0, 'Roughness':rough}
    if emit > 0: kw['Emission Color']=(*col,1); kw['Emission Strength']=emit
    return _principled(name, **kw)

# ----------------------------------------------------------------------------- low-level mesh
def _setmat(o, mat):
    o.data.materials.clear(); o.data.materials.append(mat); return o
def _smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def _box(name, size, loc, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object
    o.name = name; o.scale = (size[0]/2, size[1]/2, size[2]/2); o.rotation_euler = rot; _setmat(o, mat); return o
def _cyl(name, r, d, loc, mat, rot=(0,0,0), v=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, vertices=v); o = bpy.context.active_object
    o.name = name; o.rotation_euler = rot; _smooth(o); _setmat(o, mat); return o
def _cone(name, r1, r2, d, loc, mat, rot=(0,0,0), v=32):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=d, location=loc, vertices=v); o = bpy.context.active_object
    o.name = name; o.rotation_euler = rot; _smooth(o); _setmat(o, mat); return o
def _axis_rot(axis):
    return {'X':(0,math.radians(90),0), 'Y':(math.radians(90),0,0), 'Z':(0,0,0)}[axis]

# ----------------------------------------------------------------------------- scene setup
def reset_scene(keep_materials=False):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if not keep_materials:
        for blk in list(bpy.data.materials): bpy.data.materials.remove(blk)
        for blk in list(bpy.data.meshes): bpy.data.meshes.remove(blk)
        for blk in list(bpy.data.curves): bpy.data.curves.remove(blk)
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE'
    try: scn.eevee.use_raytracing = True; scn.eevee.taa_render_samples = 128
    except Exception: pass
    scn.view_settings.view_transform = 'Standard'   # vivid wavelength colors
    scn.view_settings.look = 'None'

def studio(board=True, board_size=(15.6,11.0), board_center=(0.5,4.7),
           world_color=(0.82,0.80,0.93), cam_lens=47):
    scn = bpy.context.scene
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); scn.world = w
    w.use_nodes = True; wnt = w.node_tree; wnt.nodes.clear()
    bg = wnt.nodes.new('ShaderNodeBackground'); bg.inputs['Color'].default_value=(*world_color,1)
    bg.inputs['Strength'].default_value = 0.55
    wnt.links.new(bg.outputs['Background'], wnt.nodes.new('ShaderNodeOutputWorld').inputs['Surface'])
    if board:
        bx, bz = board_center
        bd = _box("Board", (board_size[0],0.12,board_size[1]), (bx,3.3,bz), _flat("BasePlane",(0.88,0.88,0.90),0.7))
        b = [n for n in _M["BasePlane"].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
        b.inputs['Emission Color'].default_value=(0.9,0.9,0.92,1); b.inputs['Emission Strength'].default_value=0.34
        mb = bd.modifiers.new("bev","BEVEL"); mb.width=0.12; mb.segments=3; mb.limit_method='NONE'
    # lights
    for nm,(loc,en,sz) in {"KeyLight":((-2,-16,14),300,22),"FillLight":((8,-14,7),180,18),
                           "TopFill":((0.6,-6,16),150,20)}.items():
        bpy.ops.object.light_add(type='AREA', location=loc); L=bpy.context.active_object
        L.name=nm; L.data.energy=en; L.data.size=sz
        L.rotation_euler=(Vector((0.6,3,5))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    # camera (front, slight elevation)
    bpy.ops.object.camera_add(location=(0.5,-25,4.9)); cam=bpy.context.active_object; cam.name="MainCam"
    cam.data.lens=cam_lens
    cam.rotation_euler=(Vector((0.5,3,4.9))-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
    scn.camera=cam
    scn.render.resolution_x=1920; scn.render.resolution_y=1188
    return cam

def camera_to_view():
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            for sp in area.spaces:
                if sp.type=='VIEW_3D':
                    sp.region_3d.view_perspective='CAMERA'; sp.shading.type='RENDERED'; sp.overlay.show_overlays=False

def render(path, samples=160, res=(1920,1188)):
    scn=bpy.context.scene
    try: scn.eevee.taa_render_samples=samples
    except Exception: pass
    scn.render.image_settings.file_format='PNG'
    scn.render.resolution_x,scn.render.resolution_y=res
    scn.render.filepath=path; bpy.ops.render.render(write_still=True); return path

# ----------------------------------------------------------------------------- beams
def beam(p1, p2, wavelength, r=0.10, r2=None, halo=True, strength=None, name="beam", dim=1.0):
    """Emissive tapered beam (core cone + transparent halo). Color auto from wavelength (nm).
    dim<1 dims it (e.g. collected/return signal). Returns the core object."""
    lin = wavelength_to_rgb(wavelength) if isinstance(wavelength,(int,float)) else wavelength
    if strength is None: strength = (6.0 if (isinstance(wavelength,(int,float)) and is_visible(wavelength)) else 4.0)
    strength *= dim
    core_m = _emission(f"{name}_coreMat", lin, strength)
    halo_m = _emission(f"{name}_haloMat", tuple(min(1,c*1.6+0.05) for c in lin), strength*0.28, alpha=0.16, blended=True)
    p1=Vector(p1); p2=Vector(p2); d=p2-p1; L=d.length; mid=(p1+p2)/2
    q=d.to_track_quat('Z','Y').to_euler(); r2 = r if r2 is None else r2
    c=_cone(name+"_core", r, r2, L, mid, core_m, rot=q, v=28)
    if halo:
        _cone(name+"_halo", r*2.4, max(r2*2.4,0.004), L, mid, halo_m, rot=q, v=28)
    return c

# ----------------------------------------------------------------------------- components
def label(text, loc, size=0.5, align='CENTER'):
    bpy.ops.object.text_add(location=loc); o=bpy.context.active_object
    o.name="Lbl_"+text[:12].replace(" ","_"); o.data.body=text
    o.data.align_x=align; o.data.align_y='CENTER'; o.data.size=size; o.data.extrude=0.008
    o.rotation_euler=(math.radians(90),0,0)
    _setmat(o, _flat("TextDark",(0.05,0.05,0.07),0.5,emit=0.4)); return o

def laser_head(loc, size=(2.8,1.6,1.4), label_text=None, with_aperture='+X'):
    x,y,z=loc; m=metal_mat('aluminum')
    body=_box("Laser_body",size,(x,y,z),m); body.modifiers.new("b","BEVEL").width=0.05
    _box("Laser_topL",(0.5,size[1],0.6),(x-size[0]/2+0.45,y,z+size[2]/2+0.15),m)
    _box("Laser_topR",(0.5,size[1],0.6),(x+size[0]/2-0.45,y,z+size[2]/2+0.15),m)
    _box("Laser_chan",(size[0]*0.6,size[1]*0.55,0.3),(x,y,z+size[2]/2+0.02),_flat("DarkPanel",(0.10,0.10,0.12),0.6))
    if with_aperture=='+X':
        _cyl("Laser_ap",0.16,0.05,(x+size[0]/2+0.05,y,z),_flat("DarkPanel",(0.10,0.10,0.12),0.6),rot=(0,math.radians(90),0))
    if label_text: label(label_text,(x,y-0.5,z-size[2]/2-0.7),0.5)
    return body

def lens(loc, axis='X', radius=0.55, kind='N-BK7', label_text=None):
    rot=_axis_rot(axis)
    l=_cyl("Lens",radius,0.16,loc,glass_mat(kind),rot=rot)
    _cyl("Lens_ring",radius*1.12,0.10,loc,metal_mat('mid'),rot=rot)
    if label_text: label(label_text,(loc[0],loc[1]-0.5,loc[2]-radius-0.9),0.5)
    return l

def mirror(loc, tilt_deg=45, axis_about='Y', kind='protected_silver', size=(0.05,1.0,1.0), label_text=None):
    rot=[0,0,0]; rot[{'X':0,'Y':1,'Z':2}[axis_about]]=math.radians(tilt_deg)
    mm=_box("Mirror",size,loc,metal_mat(kind),rot=tuple(rot))
    if label_text: label(label_text,(loc[0],loc[1]-0.5,loc[2]-size[2]/2-0.4),0.4)
    return mm

def dichroic(loc, transmit='short', tilt_deg=45, radius=0.7, label_text="Dichroic Mirror"):
    """transmit='short' => passes shorter wavelength straight, reflects longer 90 deg.
    The straight (undeviated) port is the TRANSMITTED color; the 90-deg fold is REFLECTED.
    Coating tint: short-pass reflects long(red) so looks reddish; long-pass looks bluish."""
    tint = (0.55,0.10,0.12) if transmit=='short' else (0.12,0.18,0.45)
    coat = _principled("DichroicCoat", **{'Base Color':(*tint,1),'Metallic':0.0,'Roughness':0.0,
            'Transmission Weight':0.75,'IOR':1.55,'Coat Weight':0.5})
    for inp,val in [('Coat Tint',(0.9,0.3,0.3,1) if transmit=='short' else (0.4,0.5,0.95,1)),
                    ('Thin Film Thickness',450.0),('Thin Film IOR',1.4)]:
        if inp in [i.name for i in [n for n in coat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs]:
            try: [n for n in coat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs[inp].default_value=val
            except Exception: pass
    for a in ("use_screen_refraction","use_raytrace_refraction"):
        try: setattr(coat,a,True)
        except Exception: pass
    p=_box("DichroicMirror",(radius*1.5,radius*1.5,0.05),loc,coat,rot=(0,math.radians(tilt_deg),0))
    p.modifiers.new("b","BEVEL").width=0.02
    bpy.ops.mesh.primitive_torus_add(location=loc,major_radius=radius*0.85,minor_radius=0.06)
    ring=bpy.context.active_object; ring.name="Dichroic_ring"; ring.rotation_euler=(0,math.radians(tilt_deg),0)
    _setmat(ring,metal_mat('mid')); _smooth(ring)
    if label_text: label(label_text,(loc[0]+1.4,loc[1]-0.5,loc[2]-0.8),0.5)
    return p

def objective(loc, pointing='-Z', label_text="Objective"):
    """Microscope objective barrel pointing -Z (down). Use objective_focus_cone() for the NA cone."""
    x,y,z=loc
    _cyl("Obj_top",0.5,0.6,(x,y,z+0.3),metal_mat('mid'))
    _cyl("Obj_mid",0.42,0.6,(x,y,z-0.25),metal_mat('aluminum'))
    _cyl("Obj_nose",0.30,0.5,(x,y,z-0.7),metal_mat('mid'))
    _cone("Obj_tip",0.28,0.07,0.3,(x,y,z-1.0),metal_mat('dark'))
    if label_text: label(label_text,(x+1.4,y-0.5,z-1.0),0.5)
    return (x,y,z-0.95)  # returns the nose tip (cone entrance) location

def objective_focus_cone(nose, sample, NA=0.75, wavelength=532, n=1.0, r_spot=None, dim=1.0):
    """NA-correct converging cone from objective nose to the focal spot.
    Half-angle = asin(NA/n) held EXACT; entrance radius derived from it."""
    nose=Vector(nose); sample=Vector(sample); L=(nose-sample).length
    half=math.radians(na_to_half_angle(NA,n)); slope=math.tan(half)
    if r_spot is None:
        r_spot = 0.012 * (1.0 if is_visible(wavelength) else 1.6)  # IR focus ~1.6x bigger
    r1 = r_spot + slope*L
    beam(nose, sample, wavelength, r=r1, r2=r_spot, name="focuscone", dim=dim)
    # focal spot
    lin=wavelength_to_rgb(wavelength)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r_spot*1.1, location=sample); s=bpy.context.active_object
    s.name="FocusSpot"; _smooth(s); _setmat(s,_emission("FocusSpotMat",lin,6.0))
    return dict(half_angle_deg=na_to_half_angle(NA,n), r_entrance=r1)

def slm(loc, tilt_deg=46, label_text="SLM", ghost=True):
    """Reflective LCOS SLM: dark pixelated active area + cover glass. Optional 0th-order ghost->dump."""
    x,y,z=loc; ang=math.radians(tilt_deg)
    _box("SLM_body",(0.45,1.7,1.7),(x,y,z),metal_mat('dark'),rot=(0,ang,0)).modifiers.new("b","BEVEL").width=0.03
    # pixel-grid active area
    m=_M.get("LCOS_Active") or _M.new("LCOS_Active"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value=(0.02,0.02,0.02,1); b.inputs['Roughness'].default_value=0.12
    tex=nt.nodes.new('ShaderNodeTexChecker'); tex.inputs['Scale'].default_value=28.0
    tex.inputs['Color1'].default_value=(0.03,0.05,0.03,1); tex.inputs['Color2'].default_value=(0.01,0.02,0.01,1)
    co=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
    nt.links.new(co.outputs['Generated'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],tex.inputs['Vector'])
    em=nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(0.022,0.5,0.0,1); em.inputs['Strength'].default_value=1.2
    mix=nt.nodes.new('ShaderNodeMixShader'); nt.links.new(tex.outputs['Color'],mix.inputs['Fac'])
    nt.links.new(b.outputs['BSDF'],mix.inputs[1]); nt.links.new(em.outputs['Emission'],mix.inputs[2])
    nt.links.new(mix.outputs['Shader'],out.inputs['Surface'])
    act=bpy.ops.mesh.primitive_plane_add(size=1, location=(x-0.13,y,z))
    a=bpy.context.active_object; a.name="SLM_active"; a.scale=(0.7,0.55,1); a.rotation_euler=(math.radians(90),ang,0); _setmat(a,m)
    cov=bpy.ops.mesh.primitive_plane_add(size=1, location=(x-0.16,y,z))
    c=bpy.context.active_object; c.name="SLM_cover"; c.scale=(0.75,0.6,1); c.rotation_euler=(math.radians(90),ang,0)
    _setmat(c,glass_mat('N-BK7'))
    if ghost:
        beam((x-0.1,y,z),(x+1.1,y,z-1.6),532,r=0.025,r2=0.018,halo=False,strength=1.2,name="SLM_ghost")
        beam_dump((x+1.2,y,z-1.75))
    if label_text: label(label_text,(x+0.2,y-0.5,z-1.6),0.5)
    return loc

def beam_dump(loc, label_text=None):
    d=_box("BeamDump",(0.24,0.24,0.36),loc,_flat("DumpBlack",(0.02,0.02,0.02),1.0))
    if label_text: label(label_text,(loc[0],loc[1]-0.5,loc[2]-0.4),0.3)
    return d

def detector(loc, facing='+X', label_text="Detector", with_filter=True):
    """Photodetector with two red windows; optional long-pass filter at the input."""
    x,y,z=loc
    _cyl("Detector_body",0.8,2.6,(x,y,z),metal_mat('dark'),rot=(0,math.radians(90),0))
    _cone("Detector_nose",0.8,0.42,0.5,(x+1.55,y,z),metal_mat('mid'),rot=(0,math.radians(-90),0))
    rw=_flat("RedWindow",(0.55,0.12,0.12),0.3,emit=1.5)
    _box("Detector_win1",(2.0,0.05,0.4),(x,y-0.8,z+0.32),rw)
    _box("Detector_win2",(2.0,0.05,0.4),(x,y-0.8,z-0.32),rw)
    if with_filter:
        flt=_principled("LPFilter",**{'Base Color':(0.6,0.12,0.12,1),'Roughness':0.05,'Transmission Weight':0.7,'IOR':1.5})
        _cyl("LPFilter_disc",0.28,0.05,(x+1.75,y,z),flt,rot=(0,math.radians(90),0))
    if label_text: label(label_text,(x,y-0.5,z-1.1),0.5)
    return loc

def chopper(loc, label_text="Chopper"):
    x,y,z=loc; m=metal_mat('dark')
    _cyl("Chopper_rim",0.42,0.04,(x,y,z),m,rot=(0,math.radians(90),0))
    _cyl("Chopper_hub",0.07,0.10,(x,y,z),metal_mat('mid'),rot=(0,math.radians(90),0))
    for i in range(6):
        _box(f"Chopper_spoke_{i}",(0.04,0.34,0.04),(x,y,z),m,rot=(math.radians(i*60),math.radians(90),0))
    _cyl("Chopper_motor",0.10,0.3,(x,y,z-0.6),metal_mat('mid'))
    if label_text: label(label_text,(x,y-0.5,z-0.95),0.30)
    return loc

def delay_line(loc, leg=1.05, label_text="Delay τ"):
    """Trombone delay: two fold mirrors + retroreflector on a vertical rail with travel arrows."""
    x,y,z=loc; x1,x2=x-0.25,x+0.25; ztop=z+leg
    mirror((x1,y,z),45,'Y','protected_silver',(0.05,0.5,0.5),None)
    mirror((x2,y,z),-45,'Y','protected_silver',(0.05,0.5,0.5),None)
    _box("Delay_retro",(0.7,0.45,0.30),(x,y,ztop+0.18),metal_mat('mid'))
    _box("Delay_retroFace",(0.66,0.42,0.06),(x,y-0.1,ztop+0.05),metal_mat('protected_silver'))
    _cyl("Delay_rail",0.04,leg+0.3,(x2+0.35,y,z+leg*0.5),metal_mat('dark'))
    _cone("Delay_arrUp",0.07,0,0.14,(x2+0.35,y,ztop+0.2),metal_mat('dark'))
    _cone("Delay_arrDn",0.07,0,0.14,(x2+0.35,y,z-0.05),metal_mat('dark'),rot=(math.radians(180),0,0))
    if label_text: label(label_text,(x,y-0.5,ztop+0.5),0.26)
    return dict(in_port=(x1,y,z), out_port=(x2,y,z), top=ztop, fold1=(x1,y,z), fold2=(x2,y,z))

def lockin(loc, label_text="Lock-in"):
    x,y,z=loc
    _box("Lockin_body",(1.2,0.7,0.7),(x,y,z),metal_mat('aluminum'))
    _box("Lockin_panel",(1.1,0.06,0.58),(x,y-0.36,z),_flat("DarkPanel2",(0.10,0.10,0.12),0.6))
    _box("Lockin_disp",(0.5,0.05,0.18),(x-0.22,y-0.4,z+0.12),_flat("LockinDisp",(0.05,0.6,0.25),0.4,emit=1.2))
    for i,dx in enumerate([0.15,0.32]):
        _cyl(f"Lockin_knob_{i}",0.05,0.08,(x+dx,y-0.4,z-0.12),metal_mat('mid'),rot=(math.radians(90),0,0))
    if label_text: label(label_text,(x,y-0.5,z-0.62),0.26)
    return loc

def cable(pts, name="Cable", color=(0.08,0.08,0.09), depth=0.022):
    crv=bpy.data.curves.new(name,'CURVE'); crv.dimensions='3D'; crv.bevel_depth=depth; crv.bevel_resolution=2
    sp=crv.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp,p in zip(sp.bezier_points,pts):
        bp.co=p; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,crv); bpy.context.collection.objects.link(o)
    o.data.materials.append(_flat(name+"_mat",color,0.5)); return o

def fiber(pts, name="Fiber", glow_wavelength=1550, depth=0.04):
    """Jacketed fiber along a path, with an inner emissive core (false-color for IR)."""
    crv=bpy.data.curves.new(name,'CURVE'); crv.dimensions='3D'; crv.bevel_depth=depth; crv.bevel_resolution=3
    sp=crv.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp,p in zip(sp.bezier_points,pts):
        bp.co=p; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,crv); bpy.context.collection.objects.link(o)
    o.data.materials.append(_flat(name+"_jacket",(0.85,0.85,0.80),0.3))
    if glow_wavelength:
        rc=bpy.data.curves.new(name+"_core",'CURVE'); rc.dimensions='3D'; rc.bevel_depth=depth*0.45; rc.bevel_resolution=2
        sp2=rc.splines.new('BEZIER'); sp2.bezier_points.add(len(pts)-1)
        for bp,p in zip(sp2.bezier_points,pts):
            bp.co=p; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
        co=bpy.data.objects.new(name+"_core",rc); bpy.context.collection.objects.link(co)
        co.data.materials.append(_emission(name+"_coreMat",wavelength_to_rgb(glow_wavelength),5.0))
    return o

def grating_coupler(loc, n_teeth=9, pitch=0.05, tooth_w=0.022, aperture=0.34, name="GC"):
    x,y,z=loc; span=tooth_w+(n_teeth-1)*pitch; x0=x-span/2+tooth_w/2
    _box(name+"_pad",(span+0.04,0.06,aperture+0.04),(x,y+0.01,z),metal_mat('gold'))
    t=_box(name+"_teeth",(tooth_w,0.10,aperture),(x0,y-0.03,z),metal_mat('gold'))
    m=t.modifiers.new("arr","ARRAY"); m.count=n_teeth; m.use_relative_offset=False
    m.use_constant_offset=True; m.constant_offset_displace=(pitch,0,0)
    return t

def photonic_chip_inset(center, width=2.6, label_couplers=True):
    """Composite: SiO2 substrate + Si waveguide + tapers + 2 gold grating couplers + confined red mode
    + green 5-spot pump pattern. Returns dict of key port locations."""
    cx,cz=center; ys,yc,ym=-0.05,-0.18,-0.22
    sub=_box("ChipSubstrate",(width+0.7,0.30,1.4),(cx,ys,cz),_flat("ChipSub",(0.30,0.33,0.37),0.5))
    sub.modifiers.new("b","BEVEL").width=0.03
    _box("WG_Core",(width*0.7,0.07,0.05),(cx,yc,cz),glass_mat('Si'))
    gxl,gxr=cx-width/2,cx+width/2
    grating_coupler((gxl,yc,cz),name="GC_In"); grating_coupler((gxr,yc,cz),name="GC_Out")
    # confined guided mode (red) + grating glow
    _box("Mode_core",(width*0.72,0.015,0.018),(cx,ym,cz),_emission("GuidedRed",wavelength_to_rgb(1550),2.8))
    for nm,gx in [("Glow_In",gxl),("Glow_Out",gxr)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09,location=(gx,ym-0.02,cz)); g=bpy.context.active_object
        g.name=nm; g.scale=(0.7,0.35,0.6); _smooth(g); _setmat(g,_emission("GCglow",wavelength_to_rgb(1550),2.4))
    # green 5-spot sinc pump pattern on the core
    spotmat=_emission("ChipPumpSpot",wavelength_to_rgb(532),3.0)
    for dx in (-0.4,-0.2,0.0,0.2,0.4):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035,location=(cx+dx*width/1.6,ym-0.05,cz))
        s=bpy.context.active_object; s.name=f"PumpSpot_{dx}"; _smooth(s); _setmat(s,spotmat)
    if label_couplers:
        label("Grating Coupler",(gxl,-0.5,cz-1.05),0.16)
        label("Pump Pattern",(cx,-0.5,cz-1.05),0.16)
        label("Grating Coupler",(gxr,-0.5,cz-1.05),0.16)
    return dict(in_port=(gxl,yc,cz+0.2), out_port=(gxr,yc,cz+0.2), center=(cx,yc,cz))

def legend(entries, loc, size=0.24):
    """entries: list of (wavelength_or_rgb, text). Draws emissive swatches + left-aligned text."""
    x,y,z=loc
    for i,(wl,text) in enumerate(entries):
        zz=z-i*0.4
        lin = wavelength_to_rgb(wl) if isinstance(wl,(int,float)) else wl
        _box(f"Leg_{i}",(0.16,0.04,0.10),(x,y+0.08,zz),_emission(f"LegMat_{i}",lin,4.0))
        label(text,(x+0.22,y,zz),size,align='LEFT')

# ----------------------------------------------------------------------------- ASSET PACK
# High-quality pre-modelled optical components (curated .blend). Prefer these over the
# procedural builders above when you want photoreal parts. Pack uses Cycles+Filmic natively
# and components are ~0.4 BU (small) -- pass scale to match the procedural scene (~8x larger).
import os as _os
def _resolve_pack():
    """Find the bundled asset pack relative to this file, then env overrides."""
    here = _os.path.dirname(_os.path.abspath(__file__))
    cands = [
        _os.environ.get("OPTICAL_COMPONENTS_PACK"),
        _os.path.join(here, "Optical_components_pack_V1.blend"),                       # bundled in skill assets/
    ]
    for c in cands:
        if c and _os.path.exists(c):
            return c
    return cands[1]
PACK_PATH = _resolve_pack()
_ACTIVE_PACK = PACK_PATH   # overridable at runtime via detect_asset_library(path=...)
PACK_COMPONENTS = [
    # PROCEDURAL group (parametric shapes)
    "Biconvex spherical lens", "Plano-convex spherical lens", "Plano-concave  spherical lens",
    "Planar lens", "Mirror", "Prism", "Spatial light modulator", "Optical fibre", "Beam",
    # NON-PROCEDURAL group (detailed models)
    "Laser source", "Objective lens", "Photodetector", "CCD Camera",
    # fibre connections
    "Connector", "Detector",
]
# native dimensions (BU) for reference when scaling/placing
PACK_DIMS = {
    "Biconvex spherical lens": (0.400,0.158,0.400), "Plano-convex spherical lens": (0.400,0.112,0.400),
    "Plano-concave  spherical lens": (0.400,0.098,0.400), "Planar lens": (0.400,0.040,0.400),
    "Mirror": (0.300,0.050,0.300), "Prism": (0.260,0.260,0.260),
    "Spatial light modulator": (0.455,0.090,0.455), "Optical fibre": (0.675,0.033,0.023),
    "Laser source": (0.374,0.791,0.336), "Objective lens": (0.411,0.725,0.411),
    "Photodetector": (0.448,0.763,0.246), "CCD Camera": (0.359,0.249,0.359),
}

def append_component(name, location=(0,0,0), scale=1.0, rotation_deg=(0,0,0), pack=None):
    """Append a named object from the optical-components pack into the current scene
    (brings its materials). scale: float or (sx,sy,sz). rotation_deg in degrees.
    Returns the appended object."""
    pack = pack or _ACTIVE_PACK
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(pack, link=False) as (src, dst):
        avail = list(src.objects)
        if name not in avail:
            raise ValueError(f"{name!r} not in pack. Available: {avail}")
        dst.objects = [name]
    new = [o for o in bpy.data.objects if o not in before]
    obj = next((o for o in new if name.split()[0] in o.name), (new[0] if new else None))
    coll = bpy.context.scene.collection
    for o in new:
        if o.name not in bpy.context.scene.objects:
            coll.objects.link(o)
    if obj:
        # pack meshes have origins far from geometry -> recenter origin to bounds first
        try:
            for s in bpy.data.objects: s.select_set(False)
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
            obj.select_set(False)
        except Exception as e:
            print("origin_set skipped:", e)
        obj.location = location
        obj.scale = (scale,scale,scale) if isinstance(scale,(int,float)) else tuple(scale)
        obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    return obj

def list_pack(pack=None):
    """Print the components available in the pack with their native dimensions."""
    pack = pack or _ACTIVE_PACK
    with bpy.data.libraries.load(pack, link=False) as (src, dst):
        names = list(src.objects)
    for n in names:
        print(f"  {n}   {PACK_DIMS.get(n,'')}")
    return names

def detect_asset_library(path=None):
    """ASSET-LIBRARY-FIRST gate. Find/confirm the optical-components library and print the
    components you MUST reuse (instead of hand-modelling). Pass `path` to use the user's own .blend.
    Sets the module-active pack. Returns the component-name list, or None if no library found."""
    global _ACTIVE_PACK
    p = path or _ACTIVE_PACK
    if not (p and _os.path.exists(p)):
        print("WARNING: no asset library found at", p,
              "-- asset-library-first cannot apply; you will have to flag custom geometry.")
        return None
    _ACTIVE_PACK = p
    with bpy.data.libraries.load(p, link=False) as (src, dst):
        names = list(src.objects)
    print("Asset library:", p)
    print("Reuse these (DO NOT hand-model what the library already has):")
    for n in names:
        print("   -", n, PACK_DIMS.get(n, ""))
    return names

def style_preset(name="S2", center=(0.0, 0.0, 0.9), cam_lens=None):
    """Apply a render-style preset (see references/STYLES.md):
       'S1' flat-schematic, 'S2' bright-chrome-illustration, 'S3' realistic-3/4-product.
    Sets engine, view transform, world, a floor/backdrop, a light rig and a camera aimed at `center`.
    Fine-tune the camera framing afterwards. Returns the camera object."""
    import math as _m
    scn = bpy.context.scene; name = name.upper(); C = Vector(center)
    # --- engine + view transform ---
    if name == "S3":
        scn.render.engine = 'CYCLES'
        try:
            cp = bpy.context.preferences.addons['cycles'].preferences
            cp.compute_device_type = 'OPTIX'; cp.refresh_devices()
            for d in cp.devices: d.use = (d.type == 'OPTIX')
            scn.cycles.device = 'GPU'; scn.cycles.samples = 256; scn.cycles.use_denoising = True
            try: scn.cycles.denoiser = 'OPTIX'
            except Exception: pass
        except Exception as e:
            print("GPU setup skipped:", e)
        scn.view_settings.view_transform = 'AgX'
        looks = [e.identifier for e in scn.view_settings.bl_rna.properties['look'].enum_items]
        scn.view_settings.look = next((c for c in ['AgX - Medium High Contrast', 'Medium High Contrast', 'None'] if c in looks), 'None')
        scn.view_settings.exposure = 0.0
    else:
        scn.render.engine = 'BLENDER_EEVEE'
        try: scn.eevee.use_raytracing = True; scn.eevee.taa_render_samples = 96
        except Exception: pass
        scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
        scn.view_settings.exposure = (-0.5 if name == "S2" else 0.0)
    # --- world ---
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); scn.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear(); bg = nt.nodes.new('ShaderNodeBackground'); wout = nt.nodes.new('ShaderNodeOutputWorld')
    if name == "S3":
        tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); rmp = nt.nodes.new('ShaderNodeValToRGB')
        nt.links.new(tc.outputs['Window'], gr.inputs['Vector'])
        rmp.color_ramp.elements[0].color = (0.78, 0.76, 0.88, 1); rmp.color_ramp.elements[1].color = (0.62, 0.60, 0.76, 1)
        nt.links.new(gr.outputs['Fac'], rmp.inputs['Fac']); nt.links.new(rmp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.6
    else:
        bg.inputs['Color'].default_value = (0.80, 0.78, 0.93, 1); bg.inputs['Strength'].default_value = (0.45 if name == "S2" else 0.5)
    nt.links.new(bg.outputs['Background'], wout.inputs['Surface'])
    # --- floor / backdrop ---
    for nm in ["Floor", "WhitePanel"]:
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    floor_col = (0.42, 0.42, 0.47) if name == "S2" else (0.86, 0.84, 0.92)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(C.x, C.y, 0.0)); fl = bpy.context.active_object; fl.name = "Floor"
    fl.data.materials.append(_flat("FloorMat", floor_col, 0.85))
    if name in ("S1", "S2"):  # white field panel behind; world lavender = border
        bpy.ops.mesh.primitive_cube_add(size=1, location=(C.x, C.y + 3.0, C.z)); wp = bpy.context.active_object; wp.name = "WhitePanel"
        wp.scale = (6.0, 0.15, 4.0); wp.data.materials.append(_flat("WhiteField", (0.94, 0.94, 0.96), 0.7, emit=0.3))
        mb = wp.modifiers.new("b", "BEVEL"); mb.width = 0.2; mb.segments = 4; mb.limit_method = 'NONE'
    # --- lights (3-point AREA, native scale) ---
    for nm in ["Key", "Fill", "Rim", "Top"]:
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    def _area(nm, off, en, sz):
        loc = C + Vector(off)
        bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.active_object; L.name = nm
        L.data.energy = en; L.data.size = sz
        L.rotation_euler = (C - loc).to_track_quat('-Z', 'Y').to_euler(); return L
    if name == "S3":
        _area("Key", (-1.8, -1.9, 1.6), 60, 0.9); _area("Fill", (1.8, -2.2, 0.4), 22, 1.2)
        _area("Rim", (0.6, 2.0, 1.7), 45, 0.5); _area("Top", (0.0, -0.3, 2.2), 18, 0.7)
    else:
        _area("Key", (-2.0, -4.0, 2.6), 180, 6); _area("Fill", (3.0, -4.0, 0.4), 80, 7); _area("Rim", (0.0, 3.0, 2.6), 110, 6)
    # --- camera ---
    o = bpy.data.objects.get("MainCam")
    if o: bpy.data.objects.remove(o, do_unlink=True)
    if name == "S3":
        cloc = C + Vector((2.0, -3.3, 0.8)); lens = cam_lens or 70
    else:
        cloc = C + Vector((0.3, -7.5, 0.3)); lens = cam_lens or 60
    bpy.ops.object.camera_add(location=cloc); cam = bpy.context.active_object; cam.name = "MainCam"; cam.data.lens = lens
    cam.rotation_euler = (C - cloc).to_track_quat('-Z', 'Y').to_euler()
    if name == "S3":
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 6.0
    scn.camera = cam
    scn.render.resolution_x, scn.render.resolution_y = 1920, 1200
    print(f"style_preset {name}: engine={scn.render.engine}, view={scn.view_settings.view_transform}")
    return cam

# convenience: false-color reminder string
FALSE_COLOR_NOTE = "NIR/IR shown in false-color; visible wavelengths are perceptual swatches."
