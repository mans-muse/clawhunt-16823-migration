# Map & Travel Platform v1 -> v2 Migration (ClawHunt 16823)

B4 大规模迁移与升级 · 地图与出行 · 困难 (large-scale migration & upgrade,
map/travel domain, hard). Harbor-style task package: task statement,
reproducible environment, reference solution, grading tests, milestones,
mutation evidence, model-trial + anti-cheat audit, license statement.

## Layout
- `requirement.md` — original order requirement
- `task.md` — candidate-facing task statement
- `materials/` — legacy format, API v2 spec, data dictionary
- `workspace/` — starter environment: legacy v1 data + skeleton `app/`
  with deliberate gaps (this is what the candidate receives)
- `solution/` — reference solution (complete, stdlib-only Python)
- `tests/verifier.py` — grading tests (29 checks)
- `tools/mutation.py` — mutation testing harness (8 mutants)
- `tools/generate_fixture.py` — deterministic fixture generator (seed 16823)
- `milestones.md` — milestone breakdown, dependency graph, checkpoints
- `rubric.md` — yes/no rubric mapped to the 6 acceptance criteria
- `docs/evidence/` — real run logs (evidence.log, mutation.log),
  model-trial-and-anticheat.md
- `LICENSE.md` — source & license statement

## Run / verify (Python 3.10+, standard library only, no network)
```
python3 tests/verifier.py solution    # reference: 29/29, exit 0
python3 tests/verifier.py workspace   # starter/empty: fails, exit 1
python3 tools/mutation.py             # 8/8 mutants killed
```

## The migration in one paragraph
Legacy v1 stores 80 station rows in CSV (GCJ-02 coordinates, 12
duplicate rows, 5 invalid rows, 8 closed stations) and 121 trip rows
in JSONL (epoch times, legacy status names, 11 duplicate idempotency
keys, 18 quarantined rows: bad references, negative fares, unknown
statuses). The fixture is generated deterministically by
`tools/generate_fixture.py` (seed 16823); anchor traps S01-S08 /
T01-T07 are hand-written, the rest is generated at scale with the
same trap types in proportion. The candidate migrates to a v2 SQLite store with WGS-84
coordinates, UTC ISO times, mapped statuses, quarantine for bad rows,
checkpoint/resume, idempotent re-runs and rollback, then implements
the API v2 service layer (paginated search, booking with idempotency
and capacity enforcement, cancel, stable error codes). The difficulty
is the interdependence: dedupe order affects trip referential checks,
coordinate conversion affects stored values, checkpoint counters must
survive interruption, and booking idempotency interacts with capacity.
