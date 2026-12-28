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
