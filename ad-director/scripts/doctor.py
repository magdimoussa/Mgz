#!/usr/bin/env python3
"""Check the Ad Director is ready to run. Usage: python3 scripts/doctor.py"""
import json, sys, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ok, warn, fail = [], [], []

# context assets
REQUIRED = ["brief.schema.json", "insight-structures.md", "creativity-templates.md",
            "template-examples.md", "archetypes.md", "levers.md", "scoring-rubric.md",
            "cliche-banlist.md", "calendar.json", "market-rules.json", "shot-grammar.md"]
for f in REQUIRED:
    p = ROOT / "context" / f
    (ok if p.exists() and p.stat().st_size > 200 else fail).append(f"context/{f}")

# agents + skill
for f in ["insight-engine", "idea-generator", "critic", "adversary", "script-developer"]:
    p = ROOT / ".claude" / "agents" / f"{f}.md"
    (ok if p.exists() else fail).append(f".claude/agents/{f}.md")
p = ROOT / ".claude" / "skills" / "make-ad" / "SKILL.md"
(ok if p.exists() else fail).append(".claude/skills/make-ad/SKILL.md")

# json validity
for f in ["brief.schema.json", "calendar.json", "market-rules.json"]:
    try:
        json.loads((ROOT / "context" / f).read_text()); ok.append(f"{f} parses")
    except Exception as e:
        fail.append(f"{f} INVALID: {e}")

# hijridate
if importlib.util.find_spec("hijridate") or importlib.util.find_spec("hijri_converter"):
    ok.append("hijridate installed")
else:
    fail.append("hijridate MISSING  ->  pip install -r requirements.txt")

# brand memory
bm = [p for p in (ROOT / "brand-memory").glob("*.md") if p.name != "_template.md"]
if bm:
    ok.append(f"brand-memory: {len(bm)} client file(s)")
    for p in bm:
        t = p.read_text()
        if "## Distinctive assets" in t:
            seg = t.split("## Distinctive assets")[1].split("##")[0]
            if len([l for l in seg.splitlines() if l.strip().startswith("- ") and len(l.strip()) > 3]) == 0:
                warn.append(f"{p.name}: distinctive_assets EMPTY — every idea will fail the brand swap")
else:
    warn.append("no client brand-memory files yet — copy brand-memory/_template.md")

# worked examples depth
ex = (ROOT / "context" / "template-examples.md").read_text()
n = ex.count("\n- **")
(ok if n >= 80 else warn).append(f"worked examples: {n} (target 120, needs MENA coverage)")

for label, items, mark in (("FAIL", fail, "x"), ("WARN", warn, "!"), ("OK", ok, "+")):
    if not items: continue
    if label != "OK":
        print(f"\n{label}")
        for i in items: print(f"  {mark} {i}")

print(f"\n{len(ok)} ok · {len(warn)} warnings · {len(fail)} failures")
if fail:
    print("\nNot ready. Fix the failures above.")
    sys.exit(1)
print("Ready. Run /make-ad in Claude Code.")
