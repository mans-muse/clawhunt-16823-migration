#!/usr/bin/env python3
"""Mutation test: inject one fault at a time into a copy of solution/,
run tests/verifier.py against it. Killed = verifier exits non-zero."""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MUTANTS = [
    ("M1 coords identity (no GCJ->WGS conversion)", "app/coords.py",
     "    return wgs_lat, wgs_lng", "    return gcj_lat, gcj_lng"),
    ("M2 dedupe keeps older duplicate", "app/migrate.py",
     "        if existing[0] >= updated:", "        if existing[0] < updated:"),
    ("M3 booking idempotency lookup disabled", "app/service.py",
     "            if existing:\n                return dict(existing)",
     "            if False:\n                return dict(existing)"),
    ("M4 capacity check removed", "app/service.py",
     "            if booked + seats > capacity:", "            if False:"),
    ("M5 pagination offset always 0 (search)", "app/service.py",
     "        offset = (page - 1) * page_size\n        conn = self._conn()\n        try:\n            total = conn.execute(\n                \"SELECT COUNT(*) FROM stations",
     "        offset = 0\n        conn = self._conn()\n        try:\n            total = conn.execute(\n                \"SELECT COUNT(*) FROM stations"),
    ("M6 fare total ignores seats", "app/service.py",
     "            total_cents = trip[\"fare_cents\"] * seats",
     "            total_cents = trip[\"fare_cents\"]"),
    ("M7 trip time not UTC (UTC+8)", "app/migrate.py",
     "        row[\"depart_epoch\"], tz=timezone.utc).isoformat()",
     "        row[\"depart_epoch\"], tz=__import__('datetime').timezone(__import__('datetime').timedelta(hours=8))).isoformat()"),
    ("M8 closed stations included in search", "app/service.py",
     "\"WHERE status='active' AND name LIKE ? ORDER BY name,id LIMIT ? OFFSET ?\"",
     "\"WHERE name LIKE ? ORDER BY name,id LIMIT ? OFFSET ?\""),
]


def main():
    killed = 0
    for name, rel, old, new in MUTANTS:
        tmp = tempfile.mkdtemp(prefix="mutant16823_")
        target = os.path.join(tmp, "solution")
        shutil.copytree(os.path.join(ROOT, "solution"), target)
        path = os.path.join(target, rel)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        assert old in text, f"mutation anchor not found: {name}"
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new, 1))
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tests", "verifier.py"), target],
            capture_output=True, text=True)
        status = "KILLED" if proc.returncode != 0 else "SURVIVED"
        killed += proc.returncode != 0
        tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
        print(f"{status} {name} (verifier exit {proc.returncode}; {tail})")
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{killed}/{len(MUTANTS)} mutants killed")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
