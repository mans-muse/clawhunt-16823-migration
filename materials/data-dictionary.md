# Data dictionary (v2 SQLite)

- `stations(id, name, city, lat, lng, status, updated_at)` — lat/lng
  are WGS-84 after migration.
- `trips(id, from_station, to_station, depart_at_utc, fare_cents,
  capacity, status, idempotency_key)` — status in
  COMPLETED/SCHEDULED/CANCELLED; depart_at_utc is ISO-8601 with +00:00.
- `quarantine(trip_id, reason, raw)` — rejected legacy trip rows with
  machine-readable reason (negative_fare, unknown_from_station,
  unknown_to_station, unknown_status).
- `bookings(id, user_id, trip_id, seats, total_cents, status,
  idempotency_key)` — status CONFIRMED/CANCELLED.
- `migration_state(id=1, source_hash, stage, offset, counters, status)`
  — checkpoint row enabling idempotent re-runs and resume.

Fixture scale (deterministic, `tools/generate_fixture.py`, seed 16823):
80 legacy station rows -> 63 stations (55 active, 8 closed);
121 legacy trip rows -> 92 trips, 18 quarantine rows
(negative_fare x6, unknown_from_station x5, unknown_to_station x4,
unknown_status x3), 11 duplicate idempotency keys skipped;
fare_total_cents=709600.
