#!/usr/bin/env python3
"""Build a light basemap GeoJSON (districts, neighbourhoods (Ortsteile), water, parks, main roads, rail) from an OSM .pbf.
Usage: python -I build_basemap.py <input.osm.pbf> <out.json> [district,names,to,keep]
"""
import json, sys
import osmium
from shapely import wkb
from shapely.geometry import mapping, LineString
from shapely.ops import unary_union

ROADS = {"motorway": 1, "trunk": 1, "primary": 2, "secondary": 3}
TOL = 0.00025

class H(osmium.SimpleHandler):
    def __init__(s):
        super().__init__(); s.f = osmium.geom.WKBFactory()
        s.districts = []; s.hoods = []; s.water = []; s.parks = []; s.roads = []; s.rail = []
    def area(s, a):
        t = a.tags
        kind = None
        if t.get("boundary") == "administrative" and t.get("admin_level") == "9": kind = "d"
        elif t.get("boundary") == "administrative" and t.get("admin_level") == "10": kind = "n"
        elif t.get("natural") == "water" or t.get("waterway") == "riverbank" or t.get("landuse") == "reservoir": kind = "w"
        elif t.get("leisure") == "park" or t.get("landuse") == "forest" or t.get("natural") == "wood": kind = "p"
        if not kind: return
        try: g = wkb.loads(s.f.create_multipolygon(a), hex=True)
        except Exception: return
        if kind == "d": s.districts.append((t.get("name", ""), g))
        elif kind == "n": s.hoods.append((t.get("name", ""), g))
        elif kind == "w" and g.area > 2e-6: s.water.append(g)
        elif kind == "p" and g.area > 4e-6: s.parks.append(g)
    def way(s, w):
        t = w.tags; hw = t.get("highway"); rw = t.get("railway")
        if hw in ROADS or (rw == "rail" and t.get("usage") == "main" and t.get("service") is None):
            try: g = LineString([(n.lon, n.lat) for n in w.nodes])
            except Exception: return
            (s.roads if hw in ROADS else s.rail).append((ROADS.get(hw, 0), g))

h = H(); h.apply_file(sys.argv[1], locations=True, idx="flex_mem")
city = unary_union([g for _, g in h.districts]).buffer(0.01)
def clip(g): return g.intersection(city)
def rnd(geom):
    m = mapping(geom.simplify(TOL, preserve_topology=True))
    def r(c): return [round(c[0], 4), round(c[1], 4)] if isinstance(c[0], float) else [r(x) for x in c]
    m["coordinates"] = r(m["coordinates"]); return m
feats = []
for n, g in h.districts: feats.append({"type": "Feature", "properties": {"k": "district", "name": n}, "geometry": rnd(g)})
for n, g in h.hoods:
    if g.representative_point().within(city):
        feats.append({"type": "Feature", "properties": {"k": "hood", "name": n, "lat": round(g.representative_point().y, 4), "lon": round(g.representative_point().x, 4)}, "geometry": rnd(g.boundary)})
for k, gs in (("water", h.water), ("park", h.parks)):
    u = clip(unary_union(gs))
    feats.append({"type": "Feature", "properties": {"k": k}, "geometry": rnd(u)})
for lvl in (1, 2, 3):
    u = clip(unary_union([g for l, g in h.roads if l == lvl]))
    feats.append({"type": "Feature", "properties": {"k": "road", "l": lvl}, "geometry": rnd(u)})
if h.rail:
    feats.append({"type": "Feature", "properties": {"k": "rail"}, "geometry": rnd(clip(unary_union([g for _, g in h.rail])))})
keep = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None  # optional comma list of district names to keep
if keep: feats = [f for f in feats if f["properties"]["k"] != "district" or f["properties"]["name"] in keep]
json.dump({"type": "FeatureCollection", "features": feats}, open(sys.argv[2], "w"), separators=(",", ":"))
print(len(h.districts), len(h.water), len(h.parks), len(h.roads), len(h.rail))
