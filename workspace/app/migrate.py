"""Legacy v1 -> v2 migration: STARTER SKELETON with deliberate gaps.

Known gaps vs spec (candidate must fix): no dedupe by updated_at, no
coordinate conversion, no quarantine, no idempotency/checkpoint/resume,
no timezone normalisation, no rollback safety.
"""
import csv
import json
import os
import sqlite3

from .migrate_schema import SCHEMA  # noqa: F401  (re-exported for candidate)


class MigrationInterrupted(Exception):
    pass


def migrate(legacy_dir, db_path, batch_size=3, interrupt_after_batches=None):
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        imported = 0
        with open(os.path.join(legacy_dir, "stations.csv"), newline="",
                  encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    conn.execute(
                        "INSERT OR REPLACE INTO stations VALUES(?,?,?,?,?,?,?)",
                        (row["id"], row["name"], row.get("city", ""),
                         float(row["lat_gcj"]), float(row["lng_gcj"]),
                         row["status"], row["updated_at"]))
                    imported += 1
                except Exception:
                    pass
        trips = 0
        with open(os.path.join(legacy_dir, "trips.jsonl"), encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                row = json.loads(line)
                try:
                    conn.execute(
                        "INSERT OR IGNORE INTO trips VALUES(?,?,?,?,?,?,?,?)",
                        (row["trip_id"], row["from_station"], row["to_station"],
                         str(row["depart_epoch"]), row["fare_cents"],
                         row["capacity"], row["status"], row["idempotency_key"]))
                    trips += 1
                except Exception:
                    pass
        conn.commit()
        return {"stations_imported": imported, "duplicates_merged": 0,
                "invalid_skipped": 0, "trips_imported": trips,
                "trips_quarantined": 0, "trip_duplicates_skipped": 0,
                "fare_total_cents": 0, "already_migrated": False}
    finally:
        conn.close()


def rollback(db_path):
    raise NotImplementedError("TODO(candidate): implement rollback")
