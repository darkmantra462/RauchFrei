-- Smoke-free Berlin: Supabase (Postgres + PostGIS) schema for the Next.js version.
-- Run in the Supabase SQL editor of a new project (choose an EU region, e.g. Frankfurt).
create extension if not exists postgis;

create type smoking_status as enum ('smoke-free','outdoor only','separate room','smoking allowed','unknown');
create type venue_category as enum ('cafe','bar','pub','biergarten');

create table cities (
  id text primary key,                 -- 'berlin'
  name text not null,
  country text not null,
  center geography(point) not null,
  default_zoom int not null default 12
);
insert into cities values ('berlin','Berlin','DE', st_point(13.40,52.515)::geography, 12);

create table venues (
  id text primary key,                 -- 'osm:node/123' or 'user:<uuid>' for user-added places
  city_id text not null references cities(id),
  name text not null default '',
  category venue_category not null,
  smoking_status smoking_status not null default 'unknown',
  status_source text not null default 'osm',   -- osm | report | owner
  status_checked_on date,
  smoking_raw text, smoking_outside text,
  street text, housenumber text, postcode text,
  district text, neighbourhood text,
  location geography(point) not null,
  opening_hours text, website text, phone text,
  outdoor_seating text, wheelchair text,
  osm_type text, osm_id bigint, osm_last_edit date,
  hidden boolean not null default false,
  updated_at timestamptz not null default now()
);
create index venues_city_status on venues (city_id, smoking_status);
create index venues_location on venues using gist (location);

create table reports (
  id uuid primary key default gen_random_uuid(),
  city_id text not null references cities(id),
  kind text not null check (kind in ('status','new_venue')),
  venue_id text references venues(id),
  venue_name text, address text, category venue_category,
  reported_status smoking_status not null,
  previous_status smoking_status,
  visited_on date,
  note text check (char_length(note) <= 1000),
  review text not null default 'pending' check (review in ('pending','accepted','rejected')),
  created_at timestamptz not null default now()
);
create index reports_pending on reports (city_id, review, created_at);

-- Row level security: anyone may read visible venues and send a report; nobody reads reports
-- except via the service role (admin/moderation), so no accounts are needed for the MVP.
alter table cities enable row level security;
alter table venues enable row level security;
alter table reports enable row level security;
create policy "read cities" on cities for select using (true);
create policy "read venues" on venues for select using (not hidden);
create policy "send reports" on reports for insert to anon, authenticated
  with check (review = 'pending');

-- Venues near a point, for the map/list ("what's around me").
create or replace function venues_near(lat double precision, lon double precision, radius_m int default 1500)
returns setof venues language sql stable as $$
  select * from venues
  where not hidden and st_dwithin(location, st_point(lon, lat)::geography, radius_m)
  order by location <-> st_point(lon, lat)::geography
$$;

-- Google Places link (only the place_id may be stored under Google's terms; never Google's name/address/rating)
alter table venues add column google_place_id text;
alter table venues add column google_match text check (google_match in ('good','check','far','closed','none'));
alter table venues add column google_matched_on date;
