#!/usr/bin/env python3
"""google_place_ids.csv -> SQL update for venues (run after import_venues.py).
Usage: python -I import_google_ids.py <google_place_ids.csv> <out.sql>
"""
import csv, sys
q = lambda v: "null" if not v else "'" + v.replace("'", "''") + "'"
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
with open(sys.argv[2], "w", encoding="utf-8") as f:
    for r in rows:
        f.write(f"update venues set google_place_id={q(r['google_place_id'])}, google_match={q(r['match'])}, google_matched_on={q(r['matched_on'])} where id={q(r['venue_id'])};\n")
print(len(rows), "rows")
