"""Legacy (v1 files) -> v2 (SQLite) migration.

Features required by the spec: dedupe by latest updated_at, GCJ-02 ->
WGS-84 conversion, timezone normalisation to UTC, quarantine for bad
trip rows, idempotent re-runs, checkpoint/resume after interruption,
and rollback. Standard library only.
"""
import csv
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone

from .coords import gcj02_to_wgs84

SCHEMA = """
CREATE TABLE IF NOT EXISTS stations(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, city TEXT,
  lat REAL NOT NULL, lng REAL NOT NULL,
  status TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trips(
  id TEXT PRIMARY KEY, from_station TEXT NOT NULL, to_station TEXT NOT NULL,
  depart_at_utc TEXT NOT NULL, fare_cents INTEGER NOT NULL,
  capacity INTEGER NOT NULL, status TEXT NOT NULL,
  idempotency_key TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS quarantine(
  trip_id TEXT PRIMARY KEY, reason TEXT NOT NULL, raw TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bookings(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL,
  trip_id TEXT NOT NULL, seats INTEGER NOT NULL,
  total_cents INTEGER NOT NULL, status TEXT NOT NULL,
  idempotency_key TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS migration_state(
  id INTEGER PRIMARY KEY CHECK(id=1), source_hash TEXT,
  stage TEXT, offset INTEGER, counters TEXT, status TEXT);
"""

STATUS_MAP = {"done": "COMPLETED", "scheduled": "SCHEDULED", "cancelled": "CANCELLED"}
COUNTER_KEYS = ["stations_imported", "duplicates_merged", "invalid_skipped",
                "trips_imported", "trips_quarantined", "trip_duplicates_skipped"]


class MigrationInterrupted(Exception):
    pass


def _source_hash(legacy_dir):
    h = hashlib.sha256()
    for name in ("stations.csv", "trips.jsonl"):
        with open(os.path.join(legacy_dir, name), "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def _read_stations(legacy_dir):
    with open(os.path.join(legacy_dir, "stations.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _read_trips(legacy_dir):
    rows = []
    with open(os.path.join(legacy_dir, "trips.jsonl"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _apply_station(conn, row, counters):
    try:
        lat_gcj = float(row["lat_gcj"]); lng_gcj = float(row["lng_gcj"])
        if not (-90 <= lat_gcj <= 90 and -180 <= lng_gcj <= 180):
            raise ValueError("coords out of range")
        updated = row["updated_at"].strip()
        datetime.fromisoformat(updated)
    except (ValueError, KeyError, AttributeError):
        counters["invalid_skipped"] += 1
        return
    lat, lng = gcj02_to_wgs84(lat_gcj, lng_gcj)
    existing = conn.execute(
        "SELECT updated_at FROM stations WHERE id=?", (row["id"],)).fetchone()
    if existing:
        counters["duplicates_merged"] += 1
        if existing[0] >= updated:
            return
        conn.execute(
            "UPDATE stations SET name=?,city=?,lat=?,lng=?,status=?,updated_at=? WHERE id=?",
            (row["name"].strip(), row.get("city", "").strip(), lat, lng,
             row["status"].strip(), updated, row["id"]))
    else:
        counters["stations_imported"] += 1
        conn.execute(
            "INSERT INTO stations VALUES(?,?,?,?,?,?,?)",
            (row["id"], row["name"].strip(), row.get("city", "").strip(),
             lat, lng, row["status"].strip(), updated))


def _apply_trip(conn, row, counters):
    key = row.get("idempotency_key")
    if conn.execute("SELECT 1 FROM trips WHERE idempotency_key=?", (key,)).fetchone():
        counters["trip_duplicates_skipped"] += 1
        return
    reason = None
    if row.get("fare_cents", -1) < 0:
        reason = "negative_fare"
    elif not conn.execute("SELECT 1 FROM stations WHERE id=?",
                          (row.get("from_station"),)).fetchone():
        reason = "unknown_from_station"
    elif not conn.execute("SELECT 1 FROM stations WHERE id=?",
                          (row.get("to_station"),)).fetchone():
        reason = "unknown_to_station"
    elif row.get("status") not in STATUS_MAP:
        reason = "unknown_status"
    if reason:
        cur = conn.execute("INSERT OR IGNORE INTO quarantine VALUES(?,?,?)",
                           (row.get("trip_id"), reason, json.dumps(row, sort_keys=True)))
        if cur.rowcount:
            counters["trips_quarantined"] += 1
        return
    depart_utc = datetime.fromtimestamp(
        row["depart_epoch"], tz=timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO trips VALUES(?,?,?,?,?,?,?,?)",
        (row["trip_id"], row["from_station"], row["to_station"], depart_utc,
         row["fare_cents"], row["capacity"], STATUS_MAP[row["status"]], key))
    counters["trips_imported"] += 1


def _report(conn, counters, already):
    fare_total = conn.execute(
        "SELECT COALESCE(SUM(fare_cents),0) FROM trips").fetchone()[0]
    report = dict(counters)
    report["fare_total_cents"] = fare_total
    report["already_migrated"] = already
    return report


def migrate(legacy_dir, db_path, batch_size=3, interrupt_after_batches=None):
    src_hash = _source_hash(legacy_dir)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        state = conn.execute(
            "SELECT source_hash,stage,offset,counters,status FROM migration_state WHERE id=1"
        ).fetchone()
        if state and state[0] == src_hash and state[4] == "completed":
            return _report(conn, json.loads(state[3]), already=True)
        if state and state[0] == src_hash and state[4] == "in_progress":
            stage, offset, counters = state[1], state[2], json.loads(state[3])
        else:
            for table in ("stations", "trips", "quarantine", "bookings"):
                conn.execute(f"DELETE FROM {table}")
            stage, offset = "stations", 0
            counters = {k: 0 for k in COUNTER_KEYS}
        stations = _read_stations(legacy_dir)
        trips = _read_trips(legacy_dir)
        batches_done = 0
        while stage != "done":
            rows = stations if stage == "stations" else trips
            apply_fn = _apply_station if stage == "stations" else _apply_trip
            batch = rows[offset:offset + batch_size]
            for row in batch:
                apply_fn(conn, row, counters)
            offset += len(batch)
            if offset >= len(rows):
                stage = "trips" if stage == "stations" else "done"
                offset = 0
            conn.execute(
                "INSERT OR REPLACE INTO migration_state VALUES(1,?,?,?,?,?)",
                (src_hash, stage, offset, json.dumps(counters),
                 "completed" if stage == "done" else "in_progress"))
            conn.commit()
            batches_done += 1
            if interrupt_after_batches and batches_done >= interrupt_after_batches and stage != "done":
                raise MigrationInterrupted(f"interrupted at stage={stage} offset={offset}")
        return _report(conn, counters, already=False)
    finally:
        conn.close()


def rollback(db_path):
    """Remove the v2 database entirely (v1 files are untouched)."""
    if os.path.exists(db_path):
        os.remove(db_path)
        return True
    return False
