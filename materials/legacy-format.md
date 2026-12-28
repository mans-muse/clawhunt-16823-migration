# Legacy v1 format

Fixture: 80 station rows, 121 trip rows, generated deterministically
by `tools/generate_fixture.py` (seed 16823). Anchor traps S01-S08 /
T01-T07 are hand-written; generated rows repeat the same trap types
in proportion.

## stations.csv
Columns: `id,name,lat_gcj,lng_gcj,city,updated_at,status`
- Coordinates are GCJ-02. Some rows are duplicates of the same `id`
  with different `updated_at`; some rows have invalid coordinates.
- `status` is `active` or `closed`. `updated_at` is naive local time
  ISO-8601 (string-comparable).

## trips.jsonl
One JSON object per line: `trip_id, from_station, to_station,
depart_epoch, fare_cents, capacity, status, idempotency_key`
- `depart_epoch` is Unix epoch seconds (UTC instant).
- Legacy `status`: `done`, `scheduled`, `cancelled`.
- Duplicate `idempotency_key` rows exist; some rows reference unknown
  stations, carry negative fares, or use unknown legacy statuses
  (`pending`, `refunded`, `unknown`). Those must be quarantined with a
  reason, not silently dropped.
