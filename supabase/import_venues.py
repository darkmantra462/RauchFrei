#!/usr/bin/env python3
"""Write a SQL file that loads berlin_venues.csv into the venues table (paste into the SQL editor, or psql -f).
Usage: python -I import_venues.py <berlin_venues.csv> <out.sql>
"""
import csv, sys
def q(v): return "null" if v in ("", None) else "'" + str(v).replace("'", "''") + "'"
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write("insert into venues (id,city_id,name,category,smoking_status,status_checked_on,smoking_raw,smoking_outside,street,housenumber,postcode,district,neighbourhood,location,opening_hours,website,phone,outdoor_seating,wheelchair,osm_type,osm_id,osm_last_edit) values\n")
    vals = []
    for r in rows:
        vals.append("(" + ",".join([q(r["id"]), q(r["city_id"]), q(r["name"]) if r["name"] else "''", q(r["category"]), q(r["smoking_status"]),
            q(r["smoking_check_date"][:10]) if len(r["smoking_check_date"]) >= 10 else "null", q(r["smoking_raw"]), q(r["smoking_outside"]),
            q(r["street"]), q(r["housenumber"]), q(r["postcode"]), q(r["district"]), q(r["neighbourhood"]),
            f"st_point({float(r['lon'])},{float(r['lat'])})::geography", q(r["opening_hours"]), q(r["website"]), q(r["phone"]),
            q(r["outdoor_seating"]), q(r["wheelchair"]), q(r["osm_type"]), r["osm_id"] or "null", q(r["osm_last_edit"])]) + ")")
    f.write(",\n".join(vals) + "\non conflict (id) do update set name=excluded.name, opening_hours=excluded.opening_hours, website=excluded.website,\n  osm_last_edit=excluded.osm_last_edit,\n  smoking_status=case when venues.status_source='osm' then excluded.smoking_status else venues.smoking_status end;\n")
print(len(rows), "rows")
