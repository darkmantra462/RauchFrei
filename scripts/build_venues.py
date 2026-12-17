#!/usr/bin/env python3
"""Turn berlin_venues.csv into the compact venues.json the web prototype loads.
Simple OSM opening_hours strings are pre-parsed into weekly minute ranges ("oh");
anything the parser can't read keeps only the raw text, and the "open now" filter skips it.
Usage: python -I build_venues.py <berlin_venues.csv> <out.json>
"""
import csv, json, re, sys

DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
DAY_RE = r"(Mo|Tu|We|Th|Fr|Sa|Su)"

def parse_days(sel):
    out = set()
    for part in sel.split(","):
        part = part.strip()
        if part in ("PH", "SH"): continue
        m = re.fullmatch(DAY_RE + r"(?:-" + DAY_RE + r")?", part)
        if not m: raise ValueError(part)
        a = DAYS.index(m.group(1)); b = DAYS.index(m.group(2) or m.group(1))
        i = a
        while True:
            out.add(i)
            if i == b: break
            i = (i + 1) % 7
    return out

def mins(t):
    h, m = t.split(":"); return int(h) * 60 + int(m)

def parse_oh(s):
    s = s.strip()
    if s == "24/7": return [[[0, 1440]] for _ in range(7)]
    week = [None] * 7
    for rule in [r.strip() for r in s.split(";") if r.strip()]:
        m = re.fullmatch(r"((?:(?:Mo|Tu|We|Th|Fr|Sa|Su|PH|SH)(?:-(?:Mo|Tu|We|Th|Fr|Sa|Su))?,?\s*)+)?\s*(.*)", rule)
        sel, times = (m.group(1) or "").strip().rstrip(","), m.group(2).strip()
        days = parse_days(sel) if sel else set(range(7))
        if not days and sel: continue  # PH-only rule
        if times in ("off", "closed"):
            ranges = []
        else:
            ranges = []
            for t in times.split(","):
                t = t.strip()
                mm = re.fullmatch(r"(\d{1,2}:\d{2})-(\d{1,2}:\d{2})\+?", t) or re.fullmatch(r"(\d{1,2}:\d{2})\+", t)
                if not mm: raise ValueError(t)
                a = mins(mm.group(1))
                b = mins(mm.group(2)) if mm.lastindex == 2 else a + 240
                if b <= a: b += 1440
                ranges.append([a, b])
        for d in days: week[d] = ranges
    return [w or [] for w in week]

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
out, ok = [], 0
for r in rows:
    v = {"id": r["id"], "n": r["name"], "c": r["category"], "s": r["smoking_status"],
         "a": " ".join(x for x in (r["street"], r["housenumber"]) if x), "p": r["postcode"],
         "d": r["district"], "h": r["neighbourhood"], "y": round(float(r["lat"]), 6), "x": round(float(r["lon"]), 6)}
    for k, src in (("raw", "smoking_raw"), ("so", "smoking_outside"), ("o", "opening_hours"), ("w", "website"),
                   ("t", "phone"), ("os", "outdoor_seating"), ("wc", "wheelchair"), ("cd", "smoking_check_date"), ("e", "osm_last_edit")):
        if r[src]: v[k] = r[src]
    if r["opening_hours"]:
        try: v["oh"] = parse_oh(r["opening_hours"]); ok += 1
        except Exception: pass
    out.append(v)
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write("[\n" + ",\n".join(json.dumps(v, ensure_ascii=False, separators=(",", ":")) for v in out) + "\n]\n")
print(len(out), "venues;", ok, "opening hours parsed of", sum(1 for r in rows if r["opening_hours"]))
