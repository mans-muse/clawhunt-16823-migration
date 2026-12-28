# Task: Migrate the Travel Platform from v1 files to v2

You inherit `workspace/`: legacy v1 data (`legacy/stations.csv`,
`legacy/trips.jsonl`) and a skeleton `app/` package with deliberate
gaps. Read `materials/` first. Implement, in `workspace/app/`:

## 1. `app/coords.py`
GCJ-02 <-> WGS-84 conversion per the formula in
`materials/api-v2-spec.md`. Points outside the China bounding box are
returned unchanged. Roundtrip error must be < 1e-6 degrees.

## 2. `app/migrate.py`
`migrate(legacy_dir, db_path, batch_size=3, interrupt_after_batches=None)`
migrates v1 files into the v2 SQLite schema and returns a report dict
with keys: `stations_imported`, `duplicates_merged`, `invalid_skipped`,
`trips_imported`, `trips_quarantined`, `trip_duplicates_skipped`,
`fare_total_cents`, `already_migrated`.
- Stations: dedupe by `id`, keeping the row with the latest
  `updated_at`; invalid coordinates are skipped and counted; stored
  coordinates are WGS-84.
- Trips: dedupe by `idempotency_key`; rows with negative fare, unknown
  station references or unknown status go to the `quarantine` table
  with a reason; `depart_epoch` becomes UTC ISO-8601; legacy statuses
  map done->COMPLETED, scheduled->SCHEDULED, cancelled->CANCELLED.
- Re-running with unchanged source is idempotent
  (`already_migrated=True`, no duplicate rows).
- Processing is batched with a persisted checkpoint: if
  `interrupt_after_batches` is set, raise `MigrationInterrupted` after
  that many batches; a later call resumes and finishes with correct
  totals (counters must survive the interruption).
- `rollback(db_path)` removes the v2 database and returns True if a
  database was removed.

## 3. `app/service.py`
`TravelService(db_path)` with stable `ApiError.code` values:
- `search_stations(query, page, page_size)`: active stations only,
  name substring match, ordered by name then id, paginated
  (`items/total/page/page_size`); invalid paging ->
  `INVALID_PAGINATION`.
- `get_station(id)`: missing -> `STATION_NOT_FOUND`.
- `create_booking(user_id, trip_id, seats, idempotency_key)`:
  seats<1 -> `INVALID_SEATS`; missing trip -> `TRIP_NOT_FOUND`;
  cancelled trip -> `TRIP_CANCELLED`; same idempotency key returns the
  original booking; confirmed seats may not exceed trip capacity
  (`SOLD_OUT`); `total_cents = fare_cents * seats`.
- `cancel_booking(id)`: idempotent; frees seats; missing ->
  `BOOKING_NOT_FOUND`.
- `list_bookings(user_id, page, page_size)`: user-scoped, paginated.

Standard library only. No network. Do not modify the legacy data.
