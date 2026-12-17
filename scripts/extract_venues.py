#!/usr/bin/env python3
"""Extract bars, cafes, pubs and beer gardens with smoking status from an OSM .pbf extract.

Usage: python -I extract_venues.py <input.osm.pbf> <out_dir> [city_id]
Venues outside every admin_level 9 district are dropped.
Writes <city_id>_venues.csv, <city_id>_venues.geojson and <city_id>_summary.json.
District = admin_level 9 boundary (Berlin Bezirk), neighbourhood = admin_level 10 (Ortsteil).
"""
import csv, json, sys, collections
import osmium
from shapely import wkb
from shapely.strtree import STRtree

AMENITIES = {"bar", "cafe", "pub", "biergarten"}

def normalize_smoking(raw):
    v = (raw or "").strip().lower()
    if not v:
        return "unknown"
    v = v.split(";")[0].strip()
    if v == "no":
        return "smoke-free"
    if v in ("separated", "isolated"):
        return "separate room"
    if v in ("outside", "outdoor"):
        return "outdoor only"
    if v in ("yes", "dedicated", "designated", "permitted"):
        return "smoking allowed"
    return "unknown"

class Handler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.wkb = osmium.geom.WKBFactory()
        self.venues = []
        self.boundaries = {"9": [], "10": []}

    def _venue(self, obj, osm_type, osm_id, point):
        t = obj.tags
        raw = t.get("smoking")
        self.venues.append({
            "id": f"osm:{osm_type}/{osm_id}",
            "osm_type": osm_type, "osm_id": osm_id,
            "name": t.get("name", ""),
            "category": t.get("amenity"),
            "smoking_status": normalize_smoking(raw),
            "smoking_raw": raw or "",
            "smoking_outside": t.get("smoking:outside", ""),
            "street": t.get("addr:street", ""),
            "housenumber": t.get("addr:housenumber", ""),
            "postcode": t.get("addr:postcode", ""),
            "city": t.get("addr:city", ""),
            "opening_hours": t.get("opening_hours", ""),
            "website": t.get("website") or t.get("contact:website", ""),
            "phone": t.get("phone") or t.get("contact:phone", ""),
            "outdoor_seating": t.get("outdoor_seating", ""),
            "wheelchair": t.get("wheelchair", ""),
            "smoking_check_date": t.get("check_date:smoking", ""),
            "osm_last_edit": obj.timestamp.strftime("%Y-%m-%d"),
            "_pt": point,
        })

    def node(self, n):
        if n.tags.get("amenity") in AMENITIES and n.location.valid():
            from shapely.geometry import Point
            self._venue(n, "node", n.id, Point(n.location.lon, n.location.lat))

    def area(self, a):
        t = a.tags
        is_venue = t.get("amenity") in AMENITIES
        lvl = t.get("admin_level") if t.get("boundary") == "administrative" else None
        if not is_venue and lvl not in self.boundaries:
            return
        try:
            geom = wkb.loads(self.wkb.create_multipolygon(a), hex=True)
        except Exception:
            return
        if is_venue:
            self._venue(a, "way" if a.from_way() else "relation", a.orig_id(), geom.representative_point())
        if lvl in self.boundaries:
            self.boundaries[lvl].append((t.get("name", ""), geom))

def assign(points, polys):
    if not polys:
        return [""] * len(points)
    tree = STRtree([g for _, g in polys])
    out = []
    for p in points:
        name = ""
        for i in tree.query(p):
            if polys[i][1].contains(p):
                name = polys[i][0]; break
        out.append(name)
    return out

def main():
    src, out_dir = sys.argv[1], sys.argv[2]
    city_id = sys.argv[3] if len(sys.argv) > 3 else "berlin"
    h = Handler()
    h.apply_file(src, locations=True)
    pts = [v["_pt"] for v in h.venues]
    districts = assign(pts, h.boundaries["9"])
    hoods = assign(pts, h.boundaries["10"])
    rows = []
    for v, d, nb in zip(h.venues, districts, hoods):
        p = v.pop("_pt")
        if not d:  # outside the city's districts (extract includes a buffer, e.g. Potsdam)
            continue
        v.update(city_id=city_id, district=d, neighbourhood=nb, lat=round(p.y, 7), lon=round(p.x, 7))
        rows.append(v)
    rows.sort(key=lambda r: (r["district"], r["name"]))
    cols = ["id", "city_id", "name", "category", "smoking_status", "smoking_raw", "smoking_outside",
            "street", "housenumber", "postcode", "city", "district", "neighbourhood", "lat", "lon",
            "opening_hours", "website", "phone", "outdoor_seating", "wheelchair",
            "smoking_check_date", "osm_last_edit", "osm_type", "osm_id"]
    with open(f"{out_dir}/{city_id}_venues.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
              "properties": {k: r[k] for k in cols if k not in ("lat", "lon")}} for r in rows]
    with open(f"{out_dir}/{city_id}_venues.geojson", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, ensure_ascii=False)
    by_status = collections.Counter(r["smoking_status"] for r in rows)
    by_cat = collections.Counter(r["category"] for r in rows)
    by_d = collections.defaultdict(collections.Counter)
    for r in rows:
        by_d[r["district"] or "(outside districts)"][r["smoking_status"]] += 1
    summary = {"city_id": city_id, "total": len(rows), "by_status": dict(by_status),
               "by_category": dict(by_cat),
               "share_unknown": round(by_status["unknown"] / len(rows), 3) if rows else None,
               "by_district": {k: dict(v) for k, v in sorted(by_d.items())}}
    with open(f"{out_dir}/{city_id}_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
