# Rauchfrei Berlin / Smoke-free Berlin

Find smoke-free bars, cafés, pubs and beer gardens in Berlin. Map + list, filters (status, type, neighbourhood, open now),
venue pages, German/English, seasonal design, and a form to report a venue's smoking status.

## Layout
- `site/` – the static website (index.html + venues.json + basemap.json). No build step; any static host works.
  `site/venue-preview.html` shows the planned venue page with Google Places UI Kit cards (needs a Google key, entered in the page).
- `data/` – venue dataset built from OpenStreetMap (© OpenStreetMap contributors, ODbL).
- `scripts/` – `extract_venues.py` (OSM .pbf → venues), `build_venues.py` (→ site/venues.json), `build_basemap.py` (→ site/basemap.json).
- `supabase/` – Postgres + PostGIS schema, venue and Google place-ID import scripts.
- `google/` – `match_places.py` (venue → Google place_id) and the matches so far. Never commit API keys.
- `design/` – logo, status icons, seasonal header examples.

## Refresh the data
```
python -I scripts/extract_venues.py berlin-latest.osm.pbf data berlin
python -I scripts/build_venues.py data/berlin_venues.csv site/venues.json
python -I scripts/build_basemap.py berlin-latest.osm.pbf site/basemap.json "<district names, comma separated>"
```
Get the .pbf from https://download.geofabrik.de/europe/germany/berlin.html

## Next
Next.js + Supabase + MapLibre version with a moderation page for reports; Google Places UI Kit on venue pages.
