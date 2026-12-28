"""API v2 service layer over the migrated SQLite database."""
import sqlite3

from .errors import ApiError


class TravelService:
    def __init__(self, db_path):
        self.db_path = db_path

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _check_page(page, page_size):
        if page < 1 or page_size < 1 or page_size > 100:
            raise ApiError("INVALID_PAGINATION", "page>=1 and 1<=page_size<=100 required")

    def search_stations(self, query="", page=1, page_size=10):
        self._check_page(page, page_size)
        offset = (page - 1) * page_size
        conn = self._conn()
        try:
            total = conn.execute(
                "SELECT COUNT(*) FROM stations WHERE status='active' AND name LIKE ?",
                (f"%{query}%",)).fetchone()[0]
            rows = conn.execute(
                "SELECT id,name,city,lat,lng,status FROM stations "
                "WHERE status='active' AND name LIKE ? ORDER BY name,id LIMIT ? OFFSET ?",
                (f"%{query}%", page_size, offset)).fetchall()
            return {"items": [dict(r) for r in rows], "total": total,
                    "page": page, "page_size": page_size}
        finally:
            conn.close()

    def get_station(self, station_id):
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT id,name,city,lat,lng,status FROM stations WHERE id=?",
                (station_id,)).fetchone()
            if row is None:
                raise ApiError("STATION_NOT_FOUND", f"no station {station_id}")
            return dict(row)
        finally:
            conn.close()

    def create_booking(self, user_id, trip_id, seats, idempotency_key):
        if seats < 1:
            raise ApiError("INVALID_SEATS", "seats must be >= 1")
        conn = self._conn()
        try:
            existing = conn.execute(
                "SELECT * FROM bookings WHERE idempotency_key=?",
                (idempotency_key,)).fetchone()
            if existing:
                return dict(existing)
            trip = conn.execute("SELECT * FROM trips WHERE id=?", (trip_id,)).fetchone()
            if trip is None:
                raise ApiError("TRIP_NOT_FOUND", f"no trip {trip_id}")
            if trip["status"] == "CANCELLED":
                raise ApiError("TRIP_CANCELLED", f"trip {trip_id} is cancelled")
            booked = conn.execute(
                "SELECT COALESCE(SUM(seats),0) FROM bookings "
                "WHERE trip_id=? AND status='CONFIRMED'", (trip_id,)).fetchone()[0]
            capacity = trip["capacity"]
            if booked + seats > capacity:
                raise ApiError("SOLD_OUT", f"trip {trip_id} has no seats left")
            total_cents = trip["fare_cents"] * seats
            cur = conn.execute(
                "INSERT INTO bookings(user_id,trip_id,seats,total_cents,status,idempotency_key) "
                "VALUES(?,?,?,?,?,?)",
                (user_id, trip_id, seats, total_cents, "CONFIRMED", idempotency_key))
            conn.commit()
            row = conn.execute("SELECT * FROM bookings WHERE id=?",
                               (cur.lastrowid,)).fetchone()
            return dict(row)
        finally:
            conn.close()

    def cancel_booking(self, booking_id):
        conn = self._conn()
        try:
            row = conn.execute("SELECT * FROM bookings WHERE id=?",
                               (booking_id,)).fetchone()
            if row is None:
                raise ApiError("BOOKING_NOT_FOUND", f"no booking {booking_id}")
            if row["status"] != "CANCELLED":
                conn.execute("UPDATE bookings SET status='CANCELLED' WHERE id=?",
                             (booking_id,))
                conn.commit()
                row = conn.execute("SELECT * FROM bookings WHERE id=?",
                                   (booking_id,)).fetchone()
            return dict(row)
        finally:
            conn.close()

    def list_bookings(self, user_id, page=1, page_size=10):
        self._check_page(page, page_size)
        offset = (page - 1) * page_size
        conn = self._conn()
        try:
            total = conn.execute(
                "SELECT COUNT(*) FROM bookings WHERE user_id=?", (user_id,)).fetchone()[0]
            rows = conn.execute(
                "SELECT * FROM bookings WHERE user_id=? ORDER BY id LIMIT ? OFFSET ?",
                (user_id, page_size, offset)).fetchall()
            return {"items": [dict(r) for r in rows], "total": total,
                    "page": page, "page_size": page_size}
        finally:
            conn.close()
