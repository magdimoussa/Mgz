#!/usr/bin/env python3
"""Seasonal context for a brief.

Usage: python3 scripts/calendar.py [YYYY-MM-DD] [MARKET]
   eg: python3 scripts/calendar.py 2027-02-15 EG

Prints the moments near a target air date and whether the lead time is realistic.
MARKET (EG|SA|AE|UK|US) filters fixed moments to that market; omit it to see all.
Hijri moments always show for MENA markets.
Hijri dates are calculated; actual observance follows moon sighting and may shift a day.
"""
import sys, json, signal, datetime as dt
from pathlib import Path

try:  # don't traceback when piped to head
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
except (AttributeError, ValueError):
    pass

try:
    from hijridate import Hijri, Gregorian
except ImportError:
    try:
        from hijri_converter import Hijri, Gregorian
    except ImportError:
        sys.exit("pip install hijridate --break-system-packages")

ROOT = Path(__file__).resolve().parent.parent
CAL = json.loads((ROOT / "context" / "calendar.json").read_text())

LEAD = {"ramadan": 120, "eid_al_fitr": 90, "eid_al_adha": 90,
        "Saudi National Day": 56, "Saudi Founding Day": 56, "default": 45}


def hijri_events(year_from, year_to):
    out = []
    for hy in range(year_from, year_to + 1):
        for key, (hm, hd) in {"ramadan": (9, 1), "eid_al_fitr": (10, 1),
                              "eid_al_adha": (12, 10)}.items():
            g = Hijri(hy, hm, hd).to_gregorian()
            out.append((key, dt.date(g.year, g.month, g.day)))
    return out


MENA = {"EG", "SA", "AE", "MENA"}


def main():
    target = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    market = sys.argv[2].upper() if len(sys.argv) > 2 else None
    today = dt.date.today()
    hy = Gregorian(target.year, target.month, target.day).to_hijri().year

    scope = market or "all markets"
    print(f"Target air date: {target}   (today {today}, {(target - today).days} days out)")
    print(f"Hijri year: {hy}   Market: {scope}\n")

    events = []
    if market is None or market in MENA:
        events += hijri_events(hy - 1, hy + 1)

    for f in CAL["fixed_moments"]:
        if market and market not in f.get("markets", []) and "ALL" not in f.get("markets", []):
            continue
        m, d = map(int, f["date"].split("-"))
        for y in (target.year - 1, target.year, target.year + 1):
            events.append((f["name"], dt.date(y, m, d)))

    near = sorted((e for e in events if abs((e[1] - target).days) <= 75),
                  key=lambda e: abs((e[1] - target).days))

    if not near:
        print("No major seasonal moment within 75 days. Treat as an off-calendar brief.")
    for name, date in near:
        delta = (date - target).days
        when = "on air date" if delta == 0 else f"{abs(delta)} days {'after' if delta > 0 else 'before'}"
        print(f"  {name:<28} {date}  ({when})")

    print()
    for name, date in near:
        if abs((date - target).days) > 14:
            continue
        need = LEAD.get(name, LEAD["default"])
        have = (date - today).days
        flag = "OK" if have >= need else "TIGHT" if have >= need * 0.5 else "NOT FEASIBLE"
        print(f"  Lead time for {name}: {have} days available, ~{need} needed  ->  {flag}")
        if flag != "OK":
            print("     This is a smaller brief than the client thinks. Say so before generating.")


if __name__ == "__main__":
    main()
