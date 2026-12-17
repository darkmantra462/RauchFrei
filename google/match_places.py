#!/usr/bin/env python3
"""Match our venues to Google place IDs with Places API (New) Text Search.
Stores only what Google's terms allow us to keep: place_id (cacheable) plus our own match verdict.
Google's address/name are used in memory for the check and never written.
Usage: GOOGLE_KEY=... python -I match_places.py <venues.json> <out.csv> [limit]
Resumable: venues already in out.csv are skipped.
"""
import csv, json, math, os, sys, time, urllib.request, urllib.error

KEY = os.environ["GOOGLE_KEY"]
URL = "https://places.googleapis.com/v1/places:searchText"
MASK = "places.id,places.location,places.types,places.businessStatus"
FIELDS = ["venue_id", "google_place_id", "distance_m", "match", "matched_on"]
RANK = {"smoke-free": 0, "outdoor only": 1, "separate room": 2, "smoking allowed": 3, "unknown": 4}

def dist(a, b, c, d):
    r = 6371000; p1, p2 = math.radians(a), math.radians(c)
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(x))

def search(v):
    body = {"textQuery": " ".join(x for x in (v["n"], v.get("a", ""), v.get("p", ""), "Berlin") if x),
            "locationBias": {"circle": {"center": {"latitude": v["y"], "longitude": v["x"]}, "radius": 300.0}},
            "pageSize": 1, "languageCode": "de", "regionCode": "DE"}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json",
        "X-Goog-Api-Key": KEY, "X-Goog-FieldMask": MASK})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r).get("places", [])

venues = [v for v in json.load(open(sys.argv[1], encoding="utf-8")) if v["n"]]
venues.sort(key=lambda v: (RANK[v["s"]], v["n"].lower()))
limit = int(sys.argv[3]) if len(sys.argv) > 3 else len(venues)
done = set()
if os.path.exists(sys.argv[2]):
    done = {r["venue_id"] for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
new = not os.path.exists(sys.argv[2])
f = open(sys.argv[2], "a", newline="", encoding="utf-8"); w = csv.DictWriter(f, FIELDS)
if new: w.writeheader()
n = 0; today = time.strftime("%Y-%m-%d")
for v in venues:
    if v["id"] in done: continue
    if n >= limit: break
    try:
        ps = search(v)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read()[:300].decode(errors="replace")); break
    except Exception as e:
        print("ERR", v["id"], e); time.sleep(2); continue
    if ps:
        p = ps[0]; d = dist(v["y"], v["x"], p["location"]["latitude"], p["location"]["longitude"])
        closed = p.get("businessStatus") == "CLOSED_PERMANENTLY"
        m = "closed" if closed else "good" if d <= 120 else "check" if d <= 400 else "far"
        w.writerow({"venue_id": v["id"], "google_place_id": p["id"], "distance_m": round(d), "match": m, "matched_on": today})
    else:
        w.writerow({"venue_id": v["id"], "google_place_id": "", "distance_m": "", "match": "none", "matched_on": today})
    n += 1; f.flush(); time.sleep(0.12)
print("matched", n, "this run")
