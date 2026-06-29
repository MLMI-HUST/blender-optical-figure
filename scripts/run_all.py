"""run_all.py — one-click regression for the optical-scene toolchain.

For every spec in references/scene_specs/*.json:
  1) OFFLINE structural+geometric validation (validate_optical_scene.check)
  2) BUILD it in Blender (build_from_spec.py, headless) and read the in-Blender validator issue count
Then print a combined PASS/FAIL table.

A spec PASSES when its counts MATCH the committed baseline (references/scene_specs/baseline.json):
{spec: {"err": N, "build": M}}. If no baseline file exists, the fallback is the strict all-zero rule
(offline errors == 0 AND build issues == 0). This lets a spec with a KNOWN, intentional issue (e.g. a
free-space exit beam that legitimately FLOAT-BEAMs) be a green baseline instead of a perpetual FAIL.

Env:
    BLENDER_EXE   path to blender.exe (falls back to "blender" on PATH if unset)

Usage:
    python run_all.py                 # full (offline + Blender build per spec), compare to baseline
    python run_all.py --no-build      # offline only (fast; skips Blender)
    python run_all.py --save-baseline # run, then write the current counts as the new baseline.json
"""
import os, sys, json, glob, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from validate_optical_scene import check

ROOT = os.path.dirname(HERE)
SPECS = sorted(glob.glob(os.path.join(ROOT, "references", "scene_specs", "*.json")))
BLENDER = os.environ.get("BLENDER_EXE", "blender")
BUILD = os.path.join(HERE, "build_from_spec.py")
BASELINE_PATH = os.path.join(ROOT, "references", "scene_specs", "baseline.json")
DO_BUILD = "--no-build" not in sys.argv
SAVE_BASELINE = "--save-baseline" in sys.argv

baseline = {}
if os.path.exists(BASELINE_PATH):
    with open(BASELINE_PATH, encoding="utf-8") as f:
        baseline = json.load(f)

rows = []
for spec in SPECS:
    name = os.path.basename(spec)
    with open(spec, encoding="utf-8") as f:
        s = json.load(f)
    iss = check(s)
    errs = sum(1 for sev, _, _ in iss if sev == "ERROR")
    warns = len(iss) - errs
    build = "-"
    if DO_BUILD:
        out = os.path.join(ROOT, "deliverables", name.replace(".json", "_built.png"))
        try:
            r = subprocess.run([BLENDER, "-b", "-P", BUILD, "--", spec, out],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            m = re.search(r"\((\d+) validator issue", r.stdout or "")
            build = m.group(1) if m else "?"
        except Exception as e:
            build = "ERR:" + type(e).__name__
    rows.append((name, errs, warns, build))

def passes(name, e, b):
    base = baseline.get(name)
    if base is not None:                                   # diff against known-good
        ok_err = (e == base.get("err", 0))
        ok_build = (b == "-") or (str(b) == str(base.get("build", 0)))
        return ok_err and ok_build
    return (e == 0) and (b in ("0", "-"))                  # strict fallback (no baseline)

print("\n=== run_all regression ===")
mode = "vs baseline" if baseline else "strict all-zero (no baseline.json)"
print(f"BLENDER={'set' if 'BLENDER_EXE' in os.environ else 'default'}  |  pass rule: {mode}")
print(f"{'spec':<24}{'offline_err':>12}{'offline_warn':>13}{'build_issues':>14}   result")
allgood = True
for name, e, w, b in rows:
    ok = passes(name, e, b)
    allgood = allgood and ok
    print(f"{name:<24}{e:>12}{w:>13}{str(b):>14}   {'PASS' if ok else 'FAIL'}")
print("\nALL PASS ✓" if allgood else "\nSOME FAILED ✗")

if SAVE_BASELINE:
    newbase = {name: {"err": e, "build": (int(b) if str(b).isdigit() else 0)} for name, e, w, b in rows}
    with open(BASELINE_PATH, "w", encoding="utf-8") as f:
        json.dump(newbase, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"\nwrote baseline {BASELINE_PATH}")

sys.exit(0 if allgood else 1)
