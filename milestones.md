# Milestones, dependency graph, checkpoints

Estimated candidate effort: 3-6 hours for a strong engineer/agent
(long-horizon: each milestone's output is the next one's input, and
several defects only surface two milestones later).

## Dependency graph
```
M1 coords ──────────────┐
                        v
M2 schema+station migration ──> M3 trip migration+quarantine ──> M4 checkpoint/resume+rollback
                        │                    │
                        v                    v
                   M5 search/pagination   M6 booking/cancel
                        └────────┬───────────┘
                                 v
                        M7 reconciliation & hardening
```

## Milestones
- M1 Coordinate conversion. Checkpoint: roundtrip < 1e-6 on in-China
  points; out-of-China points unchanged. (Blocks M2 stored values.)
- M2 Station migration: dedupe by latest updated_at, invalid rows
  skipped+counted, WGS-84 stored. Checkpoint: 63 stations imported
  from 80 rows (12 duplicates merged, 5 invalid skipped), report
  counters match fixture; S01 carries the newer name.
- M3 Trip migration: idempotency dedupe, quarantine with reasons,
  epoch->UTC ISO, status mapping. Checkpoint: 92 trips imported
  from 121 rows, 18 quarantined, 11 duplicate keys skipped,
  fare_total_cents=709600. (Depends on M2: referential checks need the
  final station set.)
- M4 Checkpoint/resume + idempotent re-run + rollback. Checkpoint:
  interrupt after batch 1, resume, totals identical to uninterrupted
  run; second full run reports already_migrated with no dup rows.
- M5 Search/pagination + error codes. Checkpoint: closed stations
  excluded, pages disjoint, INVALID_PAGINATION raised.
- M6 Booking lifecycle: idempotency, capacity, cancel frees seats.
  Checkpoint: replayed key returns same booking id; SOLD_OUT at
  capacity; cancel then rebook succeeds.
- M7 Reconciliation & hardening: full verifier green, mutation spot
  checks, README/run instructions verified from a clean copy.
