# blender-optical-figure

A [Claude Code](https://claude.com/claude-code) **skill** + reusable toolkit for building high-quality,
**optically-correct** 3D optical-path / lab-setup figures in Blender — from a reference image or a textual
description — faithfully reproducing layout, proportions and beam path, in a chosen style, with optical-physics
and fidelity self-checks.

Use it to draw or replicate interferometers, microscopes, pump-probe / THz-TDS setups, photonic-chip layouts,
and other beam-path diagrams.

## What's inside

```
blender-optical-figure/
├── SKILL.md                      # the skill entry point (workflow + 3 non-negotiable principles)
├── references/                   # the knowledge base
│   ├── OPTICS_REFERENCE.md       #   component physics, wavelength→colour, material indices, standard layouts
│   ├── WORKFLOW.md               #   step-by-step build procedure
│   ├── STYLES.md                 #   render styles (flat-schematic / bright-chrome / realistic 3-4)
│   ├── COUPLING.md               #   anchor catalog + device↔beam coupling checklist
│   ├── COMPONENT_MAP.md          #   asset-library coverage map
│   ├── GOTCHAS.md                #   hard-won pitfalls (emission clipping, radian/degree traps, …)
│   ├── EXAMPLE_MAPPINGS.md       #   real reference figures → device/role/anchor mappings
│   └── TEMPLATES.md / TOOLKIT.md
├── assets/
│   ├── optics_kit.py             # parametric component library + ok.beam / wavelength_to_rgb / studio / render
│   ├── replica_helpers.py        # primitives, ribbon beams, 3D-table helpers, in-Blender scene validator
│   ├── Optical_components_pack_V1.blend   # photoreal optical-component library (append parts from here)
│   └── Optical_components_pack_V2.blend   # stylized parts built for 1:1 replicas
└── scripts/
    ├── headless_render.py        # high-res render outside the MCP
    └── inspect_blend.py          # read-only .blend inspector
```

## Core idea

**Asset-library-first + device semantics + optical anchors + beam links + physical validation.**

1. Read the reference into a structured understanding (components, topology, beams, wavelengths, folds).
2. Append real hardware from the asset pack; self-draw only what the pack lacks.
3. Every beam segment starts and ends on a **named optical anchor** on a real surface — folds happen on
   surfaces, never mid-air.
4. Enforce the physics (dichroic transmit/reflect, objective NA cone, IR false-colour, real material indices)
   and run the self-checkers before rendering.

## Usage

**As a Claude Code skill** — drop this folder into `~/.claude/skills/` and invoke it when you ask Claude to
draw / replicate an optical-path figure in Blender. Requires the `blender` MCP server.

**Directly in Blender** — load the kit and call the high-level builders:

```python
import sys
sys.path.append(r"<path>/blender-optical-figure/assets")
import optics_kit as ok
ok.reset_scene(); ok.studio()
# append photoreal hardware, then draw wavelength-accurate beams / focus cones / labels
```

## Notes

- `Optical_components_pack_V1.blend` is a photoreal component library used as the default asset source.
  Review its licensing before redistributing.
- Renders use EEVEE + Standard view transform so saturated beam colours stay vivid.

---

*Built iteratively with Claude Code. Contributions / updates welcome.*
