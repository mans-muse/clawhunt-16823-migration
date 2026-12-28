#!/usr/bin/env python3
"""Deterministic fixture generator for ClawHunt 16823 (seed 16823).

Regenerates legacy/stations.csv and legacy/trips.jsonl in BOTH
workspace/ and solution/ (identical copies). Anchor rows S01-S08 /
T01-T07 are hand-written traps; the rest is generated at scale with
the same trap types in proportion: duplicate station ids (newer and
older updated_at), invalid coordinates, closed stations, duplicate
trip idempotency keys, unknown station references, negative fares,
unknown legacy statuses, epoch times and legacy status names.

Usage: python3 tools/generate_fixture.py
Stdlib only. Synthetic data; no real stations, users or fares.
"""
import csv
import io
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 16823

ANCHOR_STATIONS = [
    ("S01", "Alpha Station", "39.9087", "116.3975", "Beijing", "2024-01-01T08:00:00", "active"),
    ("S02", "Beta Station", "31.2304", "121.4737", "Shanghai", "2024-01-02T08:00:00", "active"),
    ("S03", "Gamma Station", "23.1291", "113.2644", "Guangzhou", "2024-01-01T08:00:00", "closed"),
    ("S01", "Alpha Central Station", "39.9090", "116.3980", "Beijing", "2024-02-01T08:00:00", "active"),
    ("S04", "Broken Station", "999.0", "116.0", "Nowhere", "2024-01-01T08:00:00", "active"),
    ("S05", "Delta Station", "30.5728", "104.0668", "Chengdu", "2024-01-03T08:00:00", "active"),
    ("S06", "Epsilon Station", "34.3416", "108.9398", "Xian", "2024-01-03T08:00:00", "active"),
    ("S02", "Beta Old Station", "31.2000", "121.4000", "Shanghai", "2023-12-01T08:00:00", "active"),
    ("S07", "Zeta Station", "32.0603", "118.7969", "Nanjing", "2024-01-04T08:00:00", "active"),
    ("S08", "Eta Station", "29.5630", "106.5516", "Chongqing", "2024-01-04T08:00:00", "active"),
]

ANCHOR_TRIPS = [
    {"trip_id": "T01", "from_station": "S01", "to_station": "S02", "depart_epoch": 1704067200, "fare_cents": 5000, "capacity": 2, "status": "done", "idempotency_key": "k1"},
    {"trip_id": "T02", "from_station": "S02", "to_station": "S05", "depart_epoch": 1704153600, "fare_cents": 7500, "capacity": 10, "status": "scheduled", "idempotency_key": "k2"},
    {"trip_id": "T03", "from_station": "S01", "to_station": "S02", "depart_epoch": 1704067200, "fare_cents": 5000, "capacity": 2, "status": "done", "idempotency_key": "k1"},
    {"trip_id": "T04", "from_station": "S99", "to_station": "S02", "depart_epoch": 1704240000, "fare_cents": 1000, "capacity": 5, "status": "scheduled", "idempotency_key": "k4"},
    {"trip_id": "T05", "from_station": "S01", "to_station": "S05", "depart_epoch": 1704240000, "fare_cents": -100, "capacity": 5, "status": "scheduled", "idempotency_key": "k5"},
    {"trip_id": "T06", "from_station": "S05", "to_station": "S06", "depart_epoch": 1704326400, "fare_cents": 3000, "capacity": 1, "status": "cancelled", "idempotency_key": "k6"},
    {"trip_id": "T07", "from_station": "S06", "to_station": "S07", "depart_epoch": 1704412800, "fare_cents": 4200, "capacity": 5, "status": "done", "idempotency_key": "k7"},
]

CITIES = [
    ("Beijing", 39.90, 116.40), ("Shanghai", 31.23, 121.47),
    ("Guangzhou", 23.13, 113.26), ("Shenzhen", 22.55, 114.06),
    ("Chengdu", 30.57, 104.07), ("Xian", 34.34, 108.94),
    ("Nanjing", 32.06, 118.80), ("Chongqing", 29.56, 106.55),
    ("Wuhan", 30.59, 114.31), ("Hangzhou", 30.27, 120.16),
    ("Tianjin", 39.14, 117.18), ("Suzhou", 31.30, 120.58),
]
GREEK = ["Theta", "Iota", "Kappa", "Lambda", "Mu", "Nu", "Xi", "Omicron",
         "Pi", "Rho", "Sigma", "Tau", "Upsilon", "Phi", "Chi", "Psi", "Omega"]


def build_stations(rng):
    rows = list(ANCHOR_STATIONS)
    generated = []  # (id, name, city, status) of unique generated stations
    # 56 unique generated stations S09..S64; every 8th is closed.
    for i in range(9, 65):
        sid = f"S{i:02d}"
        city, clat, clng = CITIES[(i - 9) % len(CITIES)]
        name = f"{GREEK[(i - 9) % len(GREEK)]} {i} Station"
        lat = clat + rng.uniform(-0.25, 0.25)
        lng = clng + rng.uniform(-0.25, 0.25)
        status = "closed" if i % 8 == 0 else "active"
        updated = f"2024-01-{1 + (i % 27):02d}T08:00:00"
        rows.append((sid, name, f"{lat:.4f}", f"{lng:.4f}", city, updated, status))
        generated.append((sid, name, city, status))
    # 10 duplicate rows: 5 newer (rename wins), 5 older (ignored).
    for j, idx in enumerate(range(0, 50, 10)):  # newer duplicates
        sid, name, city, status = generated[idx]
        city_lat = dict((c, (la, ln)) for c, la, ln in CITIES)[city]
        rows.append((sid, name.replace(" Station", " Central Station"),
                     f"{city_lat[0] + 0.01:.4f}", f"{city_lat[1] + 0.01:.4f}",
                     city, "2024-03-01T08:00:00", status))
    for j, idx in enumerate(range(5, 55, 10)):  # older duplicates
        sid, name, city, status = generated[idx]
        city_lat = dict((c, (la, ln)) for c, la, ln in CITIES)[city]
        rows.append((sid, name.replace(" Station", " Old Station"),
                     f"{city_lat[0] - 0.03:.4f}", f"{city_lat[1] - 0.03:.4f}",
                     city, "2023-11-01T08:00:00", status))
    # 4 more invalid-coordinate rows (ids never imported).
    for k, (lat, lng) in enumerate([(999.0, 116.0), (39.9, 999.0),
                                    (-999.0, 116.0), (39.9, -999.0)]):
        rows.append((f"S9{k}", f"Broken {k} Station", str(lat), str(lng),
                     "Nowhere", "2024-01-01T08:00:00", "active"))
    return rows, generated


def build_trips(rng, generated):
    rows = [dict(t) for t in ANCHOR_TRIPS]
    # Stations that exist after migration: anchors S01,S02,S03,S05,S06,S07,S08
    # plus all generated unique stations (closed ones included).
    valid_ids = ["S01", "S02", "S03", "S05", "S06", "S07", "S08"] + \
                [sid for sid, _, _, _ in generated]
    statuses = ["done", "scheduled", "cancelled"]
    n = 8
    valid_keys = []
    # 88 valid generated trips T08..T95.
    for i in range(88):
        frm, to = rng.sample(valid_ids, 2)
        key = f"k{n}"
        rows.append({
            "trip_id": f"T{n:02d}", "from_station": frm, "to_station": to,
            "depart_epoch": 1704067200 + rng.randrange(0, 60) * 86400
                            + rng.randrange(0, 24) * 3600,
            "fare_cents": rng.randrange(8, 160) * 100,
            "capacity": rng.choice([1, 2, 5, 10, 20, 50]),
            "status": statuses[i % 3], "idempotency_key": key,
        })
        valid_keys.append(key)
        n += 1
    # 10 duplicate idempotency-key rows (skipped, first wins).
    for i in range(10):
        frm, to = rng.sample(valid_ids, 2)
        rows.append({
            "trip_id": f"T{n:02d}", "from_station": frm, "to_station": to,
            "depart_epoch": 1704067200 + i * 86400, "fare_cents": 5000,
            "capacity": 5, "status": "scheduled",
            "idempotency_key": valid_keys[i * 7],
        })
        n += 1
    # Quarantine traps: 5 negative fare, 4 unknown from, 4 unknown to,
    # 3 unknown legacy status.
    for i in range(5):
        frm, to = rng.sample(valid_ids, 2)
        rows.append({"trip_id": f"T{n:02d}", "from_station": frm,
                     "to_station": to, "depart_epoch": 1704240000 + i * 3600,
                     "fare_cents": -(100 + i * 50), "capacity": 5,
                     "status": "scheduled", "idempotency_key": f"k{n}"})
        n += 1
    for i in range(4):
        rows.append({"trip_id": f"T{n:02d}", "from_station": f"S8{i}",
                     "to_station": "S02", "depart_epoch": 1704240000 + i * 3600,
                     "fare_cents": 1000, "capacity": 5,
                     "status": "scheduled", "idempotency_key": f"k{n}"})
        n += 1
    for i in range(4):
        rows.append({"trip_id": f"T{n:02d}", "from_station": "S01",
                     "to_station": f"S7{i}", "depart_epoch": 1704240000 + i * 3600,
                     "fare_cents": 1000, "capacity": 5,
                     "status": "scheduled", "idempotency_key": f"k{n}"})
        n += 1
    for i, bad in enumerate(["pending", "refunded", "unknown"]):
        frm, to = rng.sample(valid_ids, 2)
        rows.append({"trip_id": f"T{n:02d}", "from_station": frm,
                     "to_station": to, "depart_epoch": 1704240000 + i * 3600,
                     "fare_cents": 1000, "capacity": 5,
                     "status": bad, "idempotency_key": f"k{n}"})
        n += 1
    return rows


def main():
    rng = random.Random(SEED)
    stations, generated = build_stations(rng)
    trips = build_trips(rng, generated)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["id", "name", "lat_gcj", "lng_gcj", "city",
                     "updated_at", "status"])
    writer.writerows(stations)
    stations_text = buf.getvalue()
    trips_text = "".join(json.dumps(t) + "\n" for t in trips)

    for side in ("workspace", "solution"):
        legacy = os.path.join(ROOT, side, "legacy")
        os.makedirs(legacy, exist_ok=True)
        with open(os.path.join(legacy, "stations.csv"), "w",
                  encoding="utf-8", newline="") as f:
            f.write(stations_text)
        with open(os.path.join(legacy, "trips.jsonl"), "w",
                  encoding="utf-8", newline="") as f:
            f.write(trips_text)
    print(f"seed={SEED} stations_rows={len(stations)} trips_rows={len(trips)}")
    print("wrote workspace/legacy and solution/legacy (identical)")


if __name__ == "__main__":
    main()
