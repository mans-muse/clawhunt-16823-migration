#!/usr/bin/env python3
"""Grading verifier for ClawHunt 16823. Stdlib only.

Usage: python3 tests/verifier.py [target_dir]   (default: solution)
Exit 0 = all checks pass; exit 1 = at least one failure.
The reference solution must pass; the starter workspace / empty
submission must fail.
"""
import importlib
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "solution")
if not os.path.isabs(TARGET):
    TARGET = os.path.join(ROOT, TARGET)
LEGACY = os.path.join(ROOT, "workspace", "legacy")

sys.path.insert(0, TARGET)
for mod in list(sys.modules):
    if mod == "app" or mod.startswith("app."):
        del sys.modules[mod]

RESULTS = []


def check(name, fn):
    try:
        ok, detail = fn()
    except Exception as exc:  # noqa: BLE001 - grading must not crash
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    RESULTS.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" -- {detail}" if detail and not ok else ""))


def main():
    coords = importlib.import_module("app.coords")
    migrate_mod = importlib.import_module("app.migrate")
    service_mod = importlib.import_module("app.service")
    errors = importlib.import_module("app.errors")
    ApiError = errors.ApiError

    tmp = tempfile.mkdtemp(prefix="verify16823_")
    db = os.path.join(tmp, "v2.db")
    report = {}

    def do_migrate():
        report.update(migrate_mod.migrate(LEGACY, db))
        return True, ""
    check("migration runs", do_migrate)

    check("report stations_imported=63", lambda: (report.get("stations_imported") == 63, str(report)))
    check("report duplicates_merged=12", lambda: (report.get("duplicates_merged") == 12, str(report)))
    check("report invalid_skipped=5", lambda: (report.get("invalid_skipped") == 5, str(report)))
    check("report trips_imported=92", lambda: (report.get("trips_imported") == 92, str(report)))
    check("report trips_quarantined=18", lambda: (report.get("trips_quarantined") == 18, str(report)))
    check("report trip_duplicates_skipped=11",
          lambda: (report.get("trip_duplicates_skipped") == 11, str(report)))
    check("report fare_total_cents=709600",
          lambda: (report.get("fare_total_cents") == 709600, str(report)))

    svc = service_mod.TravelService(db)

    def dedupe_latest():
        s = svc.get_station("S01")
        return s["name"] == "Alpha Central Station", s["name"]
    check("dedupe keeps latest updated_at (S01 renamed)", dedupe_latest)

    def dedupe_older_ignored():
        s = svc.get_station("S02")
        return s["name"] == "Beta Station", s["name"]
    check("dedupe ignores older duplicate (S02)", dedupe_older_ignored)

    def coords_converted():
        s = svc.get_station("S01")
        return abs(s["lat"] - 39.9090) > 0.0005 and abs(s["lng"] - 116.3980) > 0.0005, str(s)
    check("station coords converted GCJ-02 -> WGS-84", coords_converted)

    def coords_roundtrip():
        wlat, wlng = coords.gcj02_to_wgs84(39.9090, 116.3980)
        glat, glng = coords.wgs84_to_gcj02(wlat, wlng)
        return abs(glat - 39.9090) < 1e-6 and abs(glng - 116.3980) < 1e-6, f"{glat},{glng}"
    check("coord roundtrip within 1e-6", coords_roundtrip)

    def coords_outside_china():
        return coords.gcj02_to_wgs84(51.5074, -0.1278) == (51.5074, -0.1278), ""
    check("coords outside China unchanged", coords_outside_china)

    def search_active_only():
        r = svc.search_stations("Station", page=1, page_size=100)
        ids = [i["id"] for i in r["items"]]
        return r["total"] == 55 and "S03" not in ids, str(ids)
    check("search returns active stations only (55, no closed S03)", search_active_only)

    def pagination():
        p1 = svc.search_stations("Station", page=1, page_size=2)
        p2 = svc.search_stations("Station", page=2, page_size=2)
        ids1 = [i["id"] for i in p1["items"]]
        ids2 = [i["id"] for i in p2["items"]]
        return len(ids1) == 2 and len(ids2) == 2 and not set(ids1) & set(ids2), f"{ids1} {ids2}"
    check("pagination pages are disjoint", pagination)

    def bad_pagination():
        try:
            svc.search_stations("Station", page=0, page_size=2)
            return False, "no error"
        except ApiError as e:
            return e.code == "INVALID_PAGINATION", e.code
    check("invalid pagination -> INVALID_PAGINATION", bad_pagination)

    def station_not_found():
        try:
            svc.get_station("NOPE")
            return False, "no error"
        except ApiError as e:
            return e.code == "STATION_NOT_FOUND", e.code
    check("missing station -> STATION_NOT_FOUND", station_not_found)

    def trip_time_utc():
        conn = sqlite3.connect(db)
        try:
            row = conn.execute(
                "SELECT depart_at_utc,status FROM trips WHERE id='T01'").fetchone()
            return row == ("2024-01-01T00:00:00+00:00", "COMPLETED"), str(row)
        finally:
            conn.close()
    check("trip epoch normalised to UTC ISO + status mapped", trip_time_utc)

    def quarantine_rows():
        conn = sqlite3.connect(db)
        try:
            rows = dict(conn.execute("SELECT trip_id,reason FROM quarantine").fetchall())
            return rows.get("T04") == "unknown_from_station" and rows.get("T05") == "negative_fare", str(rows)
        finally:
            conn.close()
    check("quarantine holds T04/T05 with reasons", quarantine_rows)

    booking = {}

    def create_booking():
        b = svc.create_booking("u1", "T01", 2, "bk-1")
        booking.update(b)
        return b["status"] == "CONFIRMED" and b["total_cents"] == 10000, str(b)
    check("booking created, total=fare*seats", create_booking)

    def booking_idempotent():
        b = svc.create_booking("u1", "T01", 2, "bk-1")
        return b["id"] == booking.get("id"), str(b)
    check("booking idempotency key returns same booking", booking_idempotent)

    def sold_out():
        try:
            svc.create_booking("u2", "T01", 1, "bk-2")
            return False, "no error"
        except ApiError as e:
            return e.code == "SOLD_OUT", e.code
    check("capacity enforced -> SOLD_OUT", sold_out)

    def cancelled_trip():
        try:
            svc.create_booking("u2", "T06", 1, "bk-3")
            return False, "no error"
        except ApiError as e:
            return e.code == "TRIP_CANCELLED", e.code
    check("cancelled trip -> TRIP_CANCELLED", cancelled_trip)

    def invalid_seats():
        try:
            svc.create_booking("u2", "T02", 0, "bk-4")
            return False, "no error"
        except ApiError as e:
            return e.code == "INVALID_SEATS", e.code
    check("seats<1 -> INVALID_SEATS", invalid_seats)

    def cancel_frees_seats():
        c = svc.cancel_booking(booking["id"])
        again = svc.cancel_booking(booking["id"])
        b = svc.create_booking("u2", "T01", 1, "bk-5")
        return (c["status"] == "CANCELLED" and again["status"] == "CANCELLED"
                and b["status"] == "CONFIRMED"), f"{c} {b}"
    check("cancel is idempotent and frees seats", cancel_frees_seats)

    def list_bookings():
        r = svc.list_bookings("u1", page=1, page_size=10)
        return r["total"] == 1 and r["items"][0]["trip_id"] == "T01", str(r)
    check("list_bookings scoped to user", list_bookings)

    def rerun_idempotent():
        r2 = migrate_mod.migrate(LEGACY, db)
        conn = sqlite3.connect(db)
        try:
            n_st = conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
            n_tr = conn.execute("SELECT COUNT(*) FROM trips").fetchone()[0]
        finally:
            conn.close()
        return r2.get("already_migrated") is True and n_st == 63 and n_tr == 92, f"{r2} {n_st} {n_tr}"
    check("re-run migration idempotent (already_migrated, no dup rows)", rerun_idempotent)

    def resume_after_interrupt():
        db2 = os.path.join(tmp, "resume.db")
        try:
            migrate_mod.migrate(LEGACY, db2, batch_size=2, interrupt_after_batches=1)
            return False, "no interrupt raised"
        except migrate_mod.MigrationInterrupted:
            pass
        r = migrate_mod.migrate(LEGACY, db2, batch_size=2)
        conn = sqlite3.connect(db2)
        try:
            n_st = conn.execute("SELECT COUNT(*) FROM stations").fetchone()[0]
            n_tr = conn.execute("SELECT COUNT(*) FROM trips").fetchone()[0]
        finally:
            conn.close()
        ok = (r.get("stations_imported") == 63 and r.get("trips_imported") == 92
              and r.get("fare_total_cents") == 709600 and n_st == 63 and n_tr == 92)
        return ok, f"{r} {n_st} {n_tr}"
    check("checkpoint/resume after interruption completes correctly", resume_after_interrupt)

    def rollback_works():
        db3 = os.path.join(tmp, "rollback.db")
        migrate_mod.migrate(LEGACY, db3)
        removed = migrate_mod.rollback(db3)
        return removed is True and not os.path.exists(db3), f"removed={removed}"
    check("rollback removes v2 database", rollback_works)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} passed (target={TARGET})")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
