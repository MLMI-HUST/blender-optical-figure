"""validate_optical_scene.py — OFFLINE structural validator for a JSON scene spec.

Reads a scene described per references/SCENE_SCHEMA.md ({components, anchors, beams, paths}) and runs
STRUCTURAL physics checks (no Blender, no ray tracing). Distinct from replica_helpers.validate_optical_scene()
which heuristically scans a LIVE Blender scene; this one validates the SEMANTIC spec before/independent of build.

Usage:
    python validate_optical_scene.py scene.json     # validate a file (exit 1 if any ERROR)
    python validate_optical_scene.py                # run the built-in self-test (good + bad specs)

Checks (see SCENE_SCHEMA.md "硬规则"):
  1 BEAM-ANCHOR        every beam has from_anchor & to_anchor, both referencing a defined anchor
  2 REFLECT-SURFACE    a reflect segment touches a mirror/coating/prism/SLM surface anchor
  3 LENS-AXIS          beams in/out of a lens keep a continuous (un-bent) centre axis
  4 OBJECTIVE-CHAIN    an objective has entrance_pupil -> (objective_nose|exit_pupil) -> sample_focus anchors
  5 DETECTOR-PORT      a beam into a detector/camera/spectrometer ends at input_port/sensor_plane/slit_plane
  6 LASER-EXIT         a beam leaving a laser starts at its exit_port
  7 IR-FALSECOLOR      an IR/NIR (>=700 nm) beam is labelled false-color
  8 REFLECT-ANGLE      a reflect off a normal-bearing surface obeys out ≈ reflect(in, normal)
  9 PATH-CONTIGUITY    every beam starts at a source (laser) or a component some beam reaches (no orphan segs)
 10 ANCHOR-ON-SURFACE  a thin filter/waveplate carries its ports on the plate face (near centre), not offset
 11 COVERAGE           a declared component source is v1:/custom:/procedural:  (optional; skipped if absent)
NOT checked: real ray tracing, diffraction, energy/throughput, exact fold angles, material physics.
"""
import json, sys, math

SURFACE_ROLES = {"mirror_surface", "coating_plane", "prism_face", "reflective_face", "SLM_active_face"}
TERMINAL_OK = {"input_port", "sensor_plane", "slit_plane"}

def _dir(p, q):
    if not p or not q:
        return None
    d = [q[i] - p[i] for i in range(3)]
    n = sum(x * x for x in d) ** 0.5
    return [x / n for x in d] if n > 1e-9 else None

def _unit(v):
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n > 1e-9 else None

def _reflect(d, n):
    """reflect unit direction d about surface unit normal n."""
    dot = sum(d[i] * n[i] for i in range(3))
    return [d[i] - 2 * dot * n[i] for i in range(3)]

def check(spec):
    issues = []  # (severity, code, message)
    comps = {c["id"]: c for c in spec.get("components", [])}
    anchors = {a["id"]: a for a in spec.get("anchors", [])}
    beams = {b["id"]: b for b in spec.get("beams", [])}
    paths = spec.get("paths", [])
    arole = lambda aid: anchors.get(aid, {}).get("role")
    acomp = lambda aid: anchors.get(aid, {}).get("component_id")
    apos = lambda aid: anchors.get(aid, {}).get("position")

    # 1) beams connect defined anchors
    for b in beams.values():
        for end in ("from_anchor", "to_anchor"):
            aid = b.get(end)
            if not aid:
                issues.append(("ERROR", "BEAM-ANCHOR", f"beam '{b['id']}' has no {end} (beams must connect anchors, not float)"))
            elif aid not in anchors:
                issues.append(("ERROR", "BEAM-ANCHOR", f"beam '{b['id']}' {end}='{aid}' is not a defined anchor"))

    # 2) reflect happens on a real surface
    for b in beams.values():
        if b.get("behavior") == "reflect":
            roles = {arole(b.get("from_anchor")), arole(b.get("to_anchor"))}
            if not (roles & SURFACE_ROLES):
                issues.append(("ERROR", "REFLECT-SURFACE", f"beam '{b['id']}' reflects but neither end is a mirror/coating/prism/SLM surface (got {sorted(r for r in roles if r)})"))

    # 3) lens axis continuity
    for c in comps.values():
        if c.get("role") != "lens":
            continue
        ins = [b for b in beams.values() if acomp(b.get("to_anchor")) == c["id"]]
        outs = [b for b in beams.values() if acomp(b.get("from_anchor")) == c["id"]]
        for bi in ins:
            for bo in outs:
                di = _dir(apos(bi.get("from_anchor")), apos(bi.get("to_anchor")))
                do = _dir(apos(bo.get("from_anchor")), apos(bo.get("to_anchor")))
                if di and do:
                    dot = max(-1.0, min(1.0, sum(di[i] * do[i] for i in range(3))))
                    if abs(dot) < 0.985:   # > ~10° kink
                        issues.append(("WARN", "LENS-AXIS", f"lens '{c['id']}': beam '{bi['id']}'→'{bo['id']}' axis bends {math.degrees(math.acos(abs(dot))):.0f}° (a lens changes width, not the centre axis)"))

    # 4) objective pupil chain
    for c in comps.values():
        if c.get("role") != "objective":
            continue
        have = {arole(a) for a in c.get("anchors", [])}
        for label, opts in [("entrance_pupil", {"entrance_pupil"}),
                            ("objective_nose/exit_pupil", {"objective_nose", "exit_pupil"}),
                            ("sample_focus", {"sample_focus"})]:
            if not (have & opts):
                issues.append(("ERROR", "OBJECTIVE-CHAIN", f"objective '{c['id']}' missing a {label} anchor"))

    # 5) detector / camera / spectrometer terminal port
    for c in comps.values():
        if c.get("role") not in ("detector", "camera", "spectrometer"):
            continue
        ins = [b for b in beams.values() if acomp(b.get("to_anchor")) == c["id"]]
        if not ins:
            issues.append(("WARN", "DETECTOR-PORT", f"{c['role']} '{c['id']}' has no incoming beam"))
        for b in ins:
            if arole(b.get("to_anchor")) not in TERMINAL_OK:
                issues.append(("ERROR", "DETECTOR-PORT", f"beam '{b['id']}' into {c['role']} '{c['id']}' ends at '{arole(b.get('to_anchor'))}', not input_port/sensor_plane/slit_plane"))

    # 6) laser emits from exit_port
    for c in comps.values():
        if c.get("role") != "laser":
            continue
        for b in [b for b in beams.values() if acomp(b.get("from_anchor")) == c["id"]]:
            if arole(b.get("from_anchor")) != "exit_port":
                issues.append(("WARN", "LASER-EXIT", f"beam '{b['id']}' leaves laser '{c['id']}' from '{arole(b.get('from_anchor'))}', not exit_port"))

    # 7) IR/NIR false-color labelling
    for b in beams.values():
        wl = b.get("wavelength")
        is_ir = (isinstance(wl, (int, float)) and wl >= 700)
        labeled = (isinstance(wl, str) and "false" in wl.lower())
        if isinstance(wl, str):
            digits = "".join(ch for ch in wl if ch.isdigit())
            if digits and int(digits) >= 700:
                is_ir = True
        if is_ir and not labeled:
            note = " ".join(p.get("physical_notes", "") for p in paths if b["id"] in p.get("segments", []))
            if "false" not in note.lower():
                issues.append(("WARN", "IR-FALSECOLOR", f"beam '{b['id']}' λ={wl} is IR/NIR but not labelled false-color"))

    # 8) law of reflection (geometric): a reflect beam off a surface that HAS a normal AND an incoming
    #    beam ending on it must obey out ≈ reflect(in, normal). (BS where the incoming ends at a port,
    #    or surfaces without a normal, are skipped — can't be checked geometrically.)
    for b in beams.values():
        if b.get("behavior") != "reflect":
            continue
        surf_id = next((e for e in (b.get("from_anchor"), b.get("to_anchor"))
                        if arole(e) in SURFACE_ROLES and anchors.get(e, {}).get("normal")), None)
        if not surf_id:
            continue
        n = _unit(anchors[surf_id]["normal"])
        incoming = [x for x in beams.values() if x.get("to_anchor") == surf_id and x["id"] != b["id"]]
        if not (n and incoming):
            continue
        in_dir = _dir(apos(incoming[0].get("from_anchor")), apos(surf_id))
        other = b["to_anchor"] if b["from_anchor"] == surf_id else b["from_anchor"]
        out_dir = _dir(apos(surf_id), apos(other))
        if in_dir and out_dir:
            exp = _reflect(in_dir, n)
            cos = max(-1.0, min(1.0, sum(out_dir[i] * exp[i] for i in range(3))))
            if cos < 0.94:   # > ~20° off the law of reflection
                issues.append(("WARN", "REFLECT-ANGLE", f"beam '{b['id']}' reflection at '{surf_id}' is {math.degrees(math.acos(cos)):.0f}° off the law of reflection (normal {anchors[surf_id]['normal']})"))

    # 9) PATH-CONTIGUITY: every beam starts at a SOURCE (laser) or at a component some beam reaches —
    #    an orphan start means a disconnected / mis-typed segment. Scene-wide so a split that feeds another
    #    path (e.g. a beam-splitter reflecting into a different path) is not flagged.
    reached = {acomp(b.get("to_anchor")) for b in beams.values()}
    for b in beams.values():
        fc = acomp(b.get("from_anchor"))
        if not fc:
            continue
        if comps.get(fc, {}).get("role") == "laser":
            continue
        if fc not in reached:
            issues.append(("ERROR", "PATH-CONTIGUITY", f"beam '{b['id']}' starts at component '{fc}', which no beam reaches (disconnected/mis-typed segment)"))

    # 10) ANCHOR-ON-SURFACE: a THIN transmissive part (filter/waveplate) must carry its ports ON the plate
    #     face (near its centre, ±≈2.5), not offset by a device radius — else the beam end floats (FLOAT-BEAM).
    for c in comps.values():
        if c.get("role") not in ("filter", "waveplate"):
            continue
        loc = c.get("transform", {}).get("loc")
        if not loc:
            continue
        for aid in c.get("anchors", []):
            ap = apos(aid)
            if not ap:
                continue
            d = sum((ap[i] - loc[i]) ** 2 for i in range(3)) ** 0.5
            if d > 2.5:
                issues.append(("WARN", "ANCHOR-ON-SURFACE", f"thin part '{c['id']}' anchor '{aid}' is {d:.1f} from its centre (>2.5); thin filter/waveplate ports belong on the plate face (may FLOAT-BEAM in Blender)"))

    # 11) COVERAGE: a declared component source must be a recognized form (v1:/custom:/procedural:). Specs
    #     without a source field are skipped (source is optional offline); this guards the ones that declare it.
    for c in comps.values():
        src = c.get("source")
        if src and not str(src).startswith(("v1:", "custom:", "procedural:")):
            issues.append(("WARN", "COVERAGE", f"component '{c['id']}' source '{src}' is not one of v1:/custom:/procedural:"))

    return issues

def report(issues, label):
    errs = [i for i in issues if i[0] == "ERROR"]
    warns = [i for i in issues if i[0] == "WARN"]
    print(f"validate_optical_scene [{label}]: {len(errs)} error(s), {len(warns)} warning(s)")
    for sev, code, msg in issues:
        print(f"  {'✗' if sev == 'ERROR' else '⚠'} [{code}] {msg}")
    if not issues:
        print("  ✓ structurally valid")
    return len(errs)

# --------------------------------------------------------------------------- self-test
_GOOD = {
    "components": [
        {"id": "laser", "role": "laser", "anchors": ["laser.exit"]},
        {"id": "bs", "role": "beam_splitter", "anchors": ["bs.negX", "bs.coat"]},
        {"id": "obj", "role": "objective", "anchors": ["obj.pupil", "obj.nose", "obj.focus"]},
    ],
    "anchors": [
        {"id": "laser.exit", "component_id": "laser", "role": "exit_port", "position": [-10, 0, 2]},
        {"id": "bs.negX", "component_id": "bs", "role": "input_port", "position": [-1.5, 0, 2]},
        {"id": "bs.coat", "component_id": "bs", "role": "coating_plane", "position": [0, 0, 2]},
        {"id": "obj.pupil", "component_id": "obj", "role": "entrance_pupil", "position": [0, -4.5, 2]},
        {"id": "obj.nose", "component_id": "obj", "role": "objective_nose", "position": [0, -7, 2]},
        {"id": "obj.focus", "component_id": "obj", "role": "sample_focus", "position": [0, -8, 2]},
    ],
    "beams": [
        {"id": "b1", "wavelength": 532, "from_anchor": "laser.exit", "to_anchor": "bs.negX", "behavior": "transmit"},
        {"id": "b2", "wavelength": 532, "from_anchor": "bs.coat", "to_anchor": "obj.pupil", "behavior": "reflect"},
        {"id": "b3", "wavelength": 532, "from_anchor": "obj.nose", "to_anchor": "obj.focus", "behavior": "focus"},
    ],
    "paths": [{"id": "main", "segments": ["b1", "b2", "b3"], "physical_notes": "532 nm; reflect on bs coating_plane; focus through objective."}],
}
_BAD = {
    "components": [
        {"id": "laser", "role": "laser", "anchors": ["laser.body"]},
        {"id": "mir", "role": "mirror", "anchors": ["mir.s"]},
        {"id": "cam", "role": "camera", "anchors": ["cam.body"]},
    ],
    "anchors": [
        {"id": "laser.body", "component_id": "laser", "role": "input_port", "position": [-10, 0, 2]},
        {"id": "mir.s", "component_id": "mir", "role": "mirror_surface", "position": [0, 0, 2]},
        {"id": "cam.body", "component_id": "cam", "role": "exit_pupil", "position": [6, 0, 2]},
    ],
    "beams": [
        {"id": "x1", "wavelength": 1550, "from_anchor": "laser.body", "to_anchor": "ghost", "behavior": "transmit"},  # bad anchor + IR + laser not exit
        {"id": "x2", "wavelength": 1550, "from_anchor": "mir.s", "to_anchor": "cam.body", "behavior": "reflect"},     # cam terminal not a sensor_plane
    ],
    "paths": [{"id": "p", "segments": ["x1", "x2"], "physical_notes": "1550 nm probe."}],
}

if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            spec = json.load(f)
        sys.exit(1 if report(check(spec), sys.argv[1]) else 0)
    print("=== SELF-TEST: GOOD spec (expect 0 errors) ===")
    report(check(_GOOD), "good")
    print("\n=== SELF-TEST: BAD spec (expect several issues) ===")
    report(check(_BAD), "bad")
