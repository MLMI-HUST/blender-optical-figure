"""
headless_render.py — render a .blend at high resolution OUTSIDE the MCP (no timeout).

The blender MCP times out on heavy renders; run the FINAL high-res render headless instead:

    & "$env:BLENDER_EXE" -b "<scene>.blend" -P headless_render.py -- "<out>.png" 512 2400 1500

Args after `--`:  out_png  [samples]  [res_x]  [res_y]  [engine: CYCLES|EEVEE]
Defaults: samples=512, 2400x1500, keep the file's engine.

Works for CYCLES (uses OPTIX GPU if available + denoise) and EEVEE. Compositor is disabled
(Glare blows the frame white in 5.1).
"""
import bpy, sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out      = argv[0] if len(argv) > 0 else r"headless_out.png"
samples  = int(argv[1]) if len(argv) > 1 else 512
res_x    = int(argv[2]) if len(argv) > 2 else 2400
res_y    = int(argv[3]) if len(argv) > 3 else 1500
engine   = argv[4] if len(argv) > 4 else None

scn = bpy.context.scene
if engine:
    scn.render.engine = 'CYCLES' if engine.upper() == 'CYCLES' else 'BLENDER_EEVEE'

# kill any compositor glow group (blows white in 5.1)
try:
    scn.compositing_node_group = None
except Exception:
    pass

if scn.render.engine == 'CYCLES':
    try:
        cp = bpy.context.preferences.addons['cycles'].preferences
        cp.compute_device_type = 'OPTIX'; cp.refresh_devices()
        for d in cp.devices:
            d.use = (d.type == 'OPTIX')
        scn.cycles.device = 'GPU'
    except Exception as e:
        print("GPU setup skipped:", e)
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    try: scn.cycles.denoiser = 'OPTIX'
    except Exception: pass
else:
    try: scn.eevee.taa_render_samples = samples
    except Exception: pass
    try: scn.eevee.use_raytracing = True
    except Exception: pass

scn.render.image_settings.file_format = 'PNG'
scn.render.resolution_x = res_x
scn.render.resolution_y = res_y
scn.render.resolution_percentage = 100
scn.render.filepath = out
print(f"[headless] engine={scn.render.engine} samples={samples} res={res_x}x{res_y} -> {out}")
bpy.ops.render.render(write_still=True)
print("[headless] DONE", out)
