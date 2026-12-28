"""API v2 service: STARTER SKELETON. Candidate implements the spec."""
import sqlite3

from .errors import ApiError


class TravelService:
    def __init__(self, db_path):
        self.db_path = db_path

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def search_stations(self, query="", page=1, page_size=10):
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT id,name,city,lat,lng,status FROM stations WHERE name LIKE ?",
                (f"%{query}%",)).fetchall()
            return {"items": [dict(r) for r in rows], "total": len(rows),
                    "page": page, "page_size": page_size}
        finally:
            conn.close()

    def get_station(self, station_id):
        raise NotImplementedError("TODO(candidate)")

    def create_booking(self, user_id, trip_id, seats, idempotency_key):
        raise NotImplementedError("TODO(candidate)")

    def cancel_booking(self, booking_id):
        raise NotImplementedError("TODO(candidate)")

    def list_bookings(self, user_id, page=1, page_size=10):
        raise NotImplementedError("TODO(candidate)")
