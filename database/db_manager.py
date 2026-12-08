"""
db_manager.py
=============
Central database manager for the Ambulance Dispatch System.
Handles SQLite operations using parameterized queries. Each operation opens a
short-lived connection; managers are inexpensive and accept isolated DB paths
for tests.
"""

import sqlite3
import os
import hashlib
import hmac
import secrets
import base64
import math
import sys

# Resolve paths relative to this file's location
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if getattr(sys, "frozen", False):
    SCHEMA_PATH = os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "database", "schema.sql")
    DB_ROOT = os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
        "AmbulanceDispatchDemo",
    )
    DB_PATH = os.path.join(DB_ROOT, "dispatch.db")
else:
    DB_PATH = os.path.join(BASE_DIR, "database", "dispatch.db")
    SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")


    class ClosingConnection(sqlite3.Connection):
        """Commit/rollback as usual, then release the file handle on context exit."""

        def __exit__(self, exc_type, exc_value, traceback):
            try:
                return super().__exit__(exc_type, exc_value, traceback)
            finally:
                self.close()


class DatabaseManager:
    """Provides CRUD operations for every entity in the system."""

    CURRENT_SCHEMA_VERSION = 1
    PASSWORD_ITERATIONS = 260_000

    def __init__(self, db_path=None, seed_demo=False):
        self.db_path = os.path.abspath(db_path or DB_PATH)
        is_new_database = not os.path.exists(self.db_path)
        self._ensure_db_directory()
        self.initialize_database()
        if seed_demo and is_new_database:
            self._seed_default_data()

    # ─────────────────────────────────────────────
    # INITIALIZATION
    # ─────────────────────────────────────────────

    def _ensure_db_directory(self):
        """Create database directory if it doesn't exist."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

    @staticmethod
    def _validate_coordinates(latitude, longitude):
        if not math.isfinite(float(latitude)) or not math.isfinite(float(longitude)):
            raise ValueError("Coordinates must be finite numbers.")
        if not -90 <= float(latitude) <= 90:
            raise ValueError("Latitude must be between -90 and 90.")
        if not -180 <= float(longitude) <= 180:
            raise ValueError("Longitude must be between -180 and 180.")

    def _get_connection(self):
        """Return a new SQLite connection with row factory enabled."""
        conn = sqlite3.connect(self.db_path, factory=ClosingConnection)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize_database(self):
        """Read and execute the SQL schema file."""
        try:
            with open(SCHEMA_PATH, "r") as f:
                schema_sql = f.read()
            with self._get_connection() as conn:
                conn.executescript(schema_sql)
                version = conn.execute("PRAGMA user_version").fetchone()[0]
                if version < self.CURRENT_SCHEMA_VERSION:
                    conn.execute(f"PRAGMA user_version = {self.CURRENT_SCHEMA_VERSION}")
        except (OSError, sqlite3.Error) as e:
            print(f"[DB] Schema initialization error: {e}")
            raise

    @classmethod
    def _hash_password(cls, password):
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, cls.PASSWORD_ITERATIONS
        )
        return "pbkdf2_sha256${}${}${}".format(
            cls.PASSWORD_ITERATIONS,
            base64.b64encode(salt).decode("ascii"),
            digest.hex(),
        )

    @classmethod
    def _verify_password(cls, password, stored):
        if stored.startswith("pbkdf2_sha256$"):
            try:
                _, iterations, salt, digest = stored.split("$", 3)
                actual = hashlib.pbkdf2_hmac(
                    "sha256",
                    password.encode("utf-8"),
                    base64.b64decode(salt, validate=True),
                    int(iterations),
                ).hex()
                return hmac.compare_digest(actual, digest)
            except (ValueError, TypeError):
                return False
        legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return hmac.compare_digest(legacy, stored)

    def _seed_default_data(self):
        """Insert default admin user and sample data if tables are empty."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Default admin user
            cursor.execute("SELECT COUNT(*) FROM users")
            if cursor.fetchone()[0] == 0:
                cursor.executemany(
                    "INSERT INTO users (username, password, role) VALUES (?,?,?)",
                    [
                        ("admin", self._hash_password("admin123"), "admin"),
                        ("dispatcher", self._hash_password("dispatch123"), "dispatcher"),
                        ("viewer", self._hash_password("viewer123"), "viewer"),
                    ],
                )

            # Sample drivers
            cursor.execute("SELECT COUNT(*) FROM drivers")
            if cursor.fetchone()[0] == 0:
                drivers = [
                    ("Ali Hassan",     "0300-1234567", "LIC-001", 8,  "Available"),
                    ("Sara Malik",     "0301-2345678", "LIC-002", 5,  "Available"),
                    ("Usman Ahmed",    "0302-3456789", "LIC-003", 12, "Available"),
                    ("Fatima Khan",    "0303-4567890", "LIC-004", 3,  "Available"),
                    ("Bilal Raza",     "0304-5678901", "LIC-005", 7,  "Available"),
                    ("Nadia Qureshi",  "0305-6789012", "LIC-006", 10, "Off Duty"),
                    ("Tariq Mehmood",  "0306-7890123", "LIC-007", 4,  "Available"),
                    ("Zara Siddiqui",  "0307-8901234", "LIC-008", 6,  "Available"),
                ]
                cursor.executemany(
                    "INSERT INTO drivers (name,phone,license_number,experience_years,availability_status) VALUES (?,?,?,?,?)",
                    drivers,
                )

            # Sample ambulances (Lahore area coordinates)
            cursor.execute("SELECT COUNT(*) FROM ambulances")
            if cursor.fetchone()[0] == 0:
                ambulances = [
                    ("AMB-001", "Available",   31.5204, 74.3587, 1),
                    ("AMB-002", "Available",   31.5497, 74.3436, 2),
                    ("AMB-003", "On Duty",     31.5100, 74.3400, 3),
                    ("AMB-004", "Available",   31.5600, 74.3700, 4),
                    ("AMB-005", "Maintenance", 31.5300, 74.3200, 5),
                    ("AMB-006", "Available",   31.5800, 74.3900, 6),
                    ("AMB-007", "Available",   31.4900, 74.3100, 7),
                    ("AMB-008", "On Duty",     31.5150, 74.3650, 8),
                ]
                cursor.executemany(
                    "INSERT INTO ambulances (vehicle_number,status,latitude,longitude,driver_id) VALUES (?,?,?,?,?)",
                    ambulances,
                )

            # Sample past emergencies for analytics
            cursor.execute("SELECT COUNT(*) FROM emergencies")
            if cursor.fetchone()[0] == 0:
                severities = ["Low", "Medium", "High", "Critical"]
                statuses   = ["Completed", "Completed", "Completed", "Pending"]
                sample_emergencies = []
                for i in range(30):
                    sev = severities[i % len(severities)]
                    status = statuses[i % len(statuses)]
                    lat = 31.50 + (i % 10) * 0.008
                    lon = 74.33 + (i % 8) * 0.009
                    rt = round(4.0 + (i % 22), 2) if status == "Completed" else None
                    amb_id = None
                    sample_emergencies.append((
                        f"Patient-{i+1}", f"030{i}-0000000",
                        sev, lat, lon, f"Location-{i+1}",
                        amb_id, rt, status
                    ))
                cursor.executemany(
                    """INSERT INTO emergencies
                       (patient_name,phone,severity,latitude,longitude,address,
                        assigned_ambulance_id,response_time,status)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    sample_emergencies,
                )
            conn.commit()

    @staticmethod
    def _validate_driver(name, phone, license_number, experience_years, availability_status):
        if not name.strip() or not phone.strip() or not license_number.strip():
            raise ValueError("Driver name, phone, and license number are required.")
        if int(experience_years) < 0:
            raise ValueError("Driver experience cannot be negative.")
        if availability_status not in {"Available", "On Duty", "Off Duty"}:
            raise ValueError("Invalid driver availability status.")

    # ─────────────────────────────────────────────
    # USER OPERATIONS
    # ─────────────────────────────────────────────

    def authenticate_user(self, username: str, password: str):
        """Return user row if credentials match, else None."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            if not row or not self._verify_password(password, row["password"]):
                return None
            if not row["password"].startswith("pbkdf2_sha256$"):
                conn.execute(
                    "UPDATE users SET password=? WHERE id=?",
                    (self._hash_password(password), row["id"]),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM users WHERE id=?", (row["id"],)).fetchone()
        return dict(row) if row else None

    def get_all_users(self):
        with self._get_connection() as conn:
            rows = conn.execute("SELECT id,username,role,created_at FROM users").fetchall()
        return [dict(r) for r in rows]

    def add_user(self, username, password, role):
        if not username.strip() or len(password) < 8:
            raise ValueError("Username is required and password must contain at least 8 characters.")
        if role not in {"admin", "dispatcher", "viewer"}:
            raise ValueError("Role must be admin, dispatcher, or viewer.")
        hashed = self._hash_password(password)
        with self._get_connection() as conn:
            conn.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)",
                         (username, hashed, role))
            conn.commit()

    # ─────────────────────────────────────────────
    # DRIVER OPERATIONS
    # ─────────────────────────────────────────────

    def get_all_drivers(self):
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM drivers ORDER BY name").fetchall()
        return [dict(r) for r in rows]

    def get_available_drivers(self):
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM drivers WHERE availability_status='Available'").fetchall()
        return [dict(r) for r in rows]

    def add_driver(self, name, phone, license_number, experience_years, availability_status):
        self._validate_driver(name, phone, license_number, experience_years, availability_status)
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO drivers (name,phone,license_number,experience_years,availability_status) VALUES (?,?,?,?,?)",
                (name, phone, license_number, experience_years, availability_status)
            )
            conn.commit()

    def update_driver(self, driver_id, name, phone, license_number, experience_years, availability_status):
        self._validate_driver(name, phone, license_number, experience_years, availability_status)
        with self._get_connection() as conn:
            active = conn.execute(
                """SELECT 1 FROM ambulances a
                   JOIN emergencies e ON e.assigned_ambulance_id=a.id
                   WHERE a.driver_id=? AND e.status='Assigned' LIMIT 1""",
                (driver_id,),
            ).fetchone()
            if active and availability_status != "On Duty":
                raise ValueError("Cannot change the availability of a driver on an active emergency.")
            conn.execute(
                "UPDATE drivers SET name=?,phone=?,license_number=?,experience_years=?,availability_status=? WHERE id=?",
                (name, phone, license_number, experience_years, availability_status, driver_id)
            )
            conn.commit()

    def delete_driver(self, driver_id):
        with self._get_connection() as conn:
            active = conn.execute(
                "SELECT 1 FROM ambulances WHERE driver_id=? AND status='On Duty' LIMIT 1",
                (driver_id,),
            ).fetchone()
            if active:
                raise ValueError("Cannot delete a driver while their ambulance is on duty.")
            conn.execute("UPDATE ambulances SET driver_id=NULL WHERE driver_id=?", (driver_id,))
            conn.execute("DELETE FROM drivers WHERE id=?", (driver_id,))
            conn.commit()

    # ─────────────────────────────────────────────
    # AMBULANCE OPERATIONS
    # ─────────────────────────────────────────────

    def get_all_ambulances(self):
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT a.*, d.name as driver_name
                FROM ambulances a
                LEFT JOIN drivers d ON a.driver_id = d.id
                ORDER BY a.vehicle_number
            """).fetchall()
        return [dict(r) for r in rows]

    def get_available_ambulances(self):
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT a.*, d.availability_status AS driver_status
                FROM ambulances a
                JOIN drivers d ON d.id=a.driver_id
                WHERE a.status='Available' AND d.availability_status='Available'
                  AND NOT EXISTS (
                      SELECT 1 FROM emergencies e
                      WHERE e.assigned_ambulance_id=a.id AND e.status='Assigned'
                  )
            """).fetchall()
        return [dict(r) for r in rows]

    def add_ambulance(self, vehicle_number, status, latitude, longitude, driver_id=None):
        self._validate_coordinates(latitude, longitude)
        if not vehicle_number.strip():
            raise ValueError("Vehicle number is required.")
        if status not in {"Available", "On Duty", "Maintenance"}:
            raise ValueError("Invalid ambulance status.")
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO ambulances (vehicle_number,status,latitude,longitude,driver_id) VALUES (?,?,?,?,?)",
                (vehicle_number, status, latitude, longitude, driver_id)
            )
            conn.commit()

    def update_ambulance(self, amb_id, vehicle_number, status, latitude, longitude, driver_id=None):
        self._validate_coordinates(latitude, longitude)
        if not vehicle_number.strip():
            raise ValueError("Vehicle number is required.")
        if status not in {"Available", "On Duty", "Maintenance"}:
            raise ValueError("Invalid ambulance status.")
        with self._get_connection() as conn:
            active = conn.execute(
                """SELECT 1 FROM emergencies
                   WHERE assigned_ambulance_id=? AND status='Assigned' LIMIT 1""",
                (amb_id,),
            ).fetchone()
            if active and status != "On Duty":
                raise ValueError("Cannot change the status of an ambulance on an active emergency.")
            if active:
                assigned = conn.execute(
                    "SELECT driver_id FROM ambulances WHERE id=?", (amb_id,)
                ).fetchone()
                if assigned and assigned["driver_id"] != driver_id:
                    raise ValueError("Cannot reassign the driver during an active emergency.")
            conn.execute(
                "UPDATE ambulances SET vehicle_number=?,status=?,latitude=?,longitude=?,driver_id=? WHERE id=?",
                (vehicle_number, status, latitude, longitude, driver_id, amb_id)
            )
            conn.commit()

    def update_ambulance_status(self, amb_id, status):
        with self._get_connection() as conn:
            conn.execute("UPDATE ambulances SET status=? WHERE id=?", (status, amb_id))
            conn.commit()

    def update_ambulance_location(self, amb_id, latitude, longitude):
        self._validate_coordinates(latitude, longitude)
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE ambulances SET latitude=?,longitude=? WHERE id=?",
                (latitude, longitude, amb_id)
            )
            conn.commit()

    def delete_ambulance(self, amb_id):
        with self._get_connection() as conn:
            active = conn.execute(
                "SELECT 1 FROM emergencies WHERE assigned_ambulance_id=? AND status='Assigned' LIMIT 1",
                (amb_id,),
            ).fetchone()
            if active:
                raise ValueError("Cannot delete an ambulance assigned to an active emergency.")
            conn.execute("DELETE FROM ambulances WHERE id=?", (amb_id,))
            conn.commit()

    # ─────────────────────────────────────────────
    # EMERGENCY OPERATIONS
    # ─────────────────────────────────────────────

    def get_all_emergencies(self):
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT e.*, a.vehicle_number
                FROM emergencies e
                LEFT JOIN ambulances a ON e.assigned_ambulance_id = a.id
                ORDER BY e.request_time DESC
            """).fetchall()
        return [dict(r) for r in rows]

    def get_active_emergencies(self):
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT e.*, a.vehicle_number
                FROM emergencies e
                LEFT JOIN ambulances a ON e.assigned_ambulance_id=a.id
                WHERE e.status IN ('Pending','Assigned')
                ORDER BY CASE e.severity
                    WHEN 'Critical' THEN 1 WHEN 'High' THEN 2
                    WHEN 'Medium' THEN 3 WHEN 'Low' THEN 4 ELSE 5 END,
                    e.request_time ASC, e.id ASC
            """).fetchall()
        return [dict(r) for r in rows]

    def add_emergency(self, patient_name, phone, severity, latitude, longitude, address="", notes=""):
        self._validate_coordinates(latitude, longitude)
        if not patient_name.strip() or not phone.strip():
            raise ValueError("Patient name and phone are required.")
        if severity not in {"Low", "Medium", "High", "Critical"}:
            raise ValueError("Invalid emergency severity.")
        with self._get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO emergencies
                   (patient_name,phone,severity,latitude,longitude,address,notes,status)
                   VALUES (?,?,?,?,?,?,?,'Pending')""",
                (patient_name, phone, severity, latitude, longitude, address, notes)
            )
            conn.commit()
            return cursor.lastrowid

    def assign_ambulance_to_emergency(self, emergency_id, ambulance_id, response_time_minutes):
        if not math.isfinite(float(response_time_minutes)) or response_time_minutes < 0:
            raise ValueError("Response time must be a non-negative finite number.")
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            emergency = conn.execute(
                "SELECT status FROM emergencies WHERE id=?", (emergency_id,)
            ).fetchone()
            ambulance = conn.execute(
                """SELECT a.driver_id, d.availability_status
                   FROM ambulances a JOIN drivers d ON d.id=a.driver_id
                   WHERE a.id=? AND a.status='Available'
                     AND NOT EXISTS (
                         SELECT 1 FROM emergencies e
                         WHERE e.assigned_ambulance_id=a.id AND e.status='Assigned'
                     )""",
                (ambulance_id,),
            ).fetchone()
            if not emergency or emergency["status"] != "Pending":
                raise ValueError("Emergency is no longer pending.")
            if not ambulance or ambulance["availability_status"] != "Available":
                raise ValueError("Ambulance or its driver is no longer available.")
            conn.execute(
                """UPDATE emergencies SET assigned_ambulance_id=?,response_time=?,status='Assigned'
                   WHERE id=? AND status='Pending'""",
                (ambulance_id, response_time_minutes, emergency_id),
            )
            if conn.execute("SELECT changes()").fetchone()[0] != 1:
                raise ValueError("Emergency could not be assigned.")
            conn.execute(
                "UPDATE ambulances SET status='On Duty' WHERE id=? AND status='Available'",
                (ambulance_id,),
            )
            if conn.execute("SELECT changes()").fetchone()[0] != 1:
                raise ValueError("Ambulance is no longer available.")
            conn.execute(
                "UPDATE drivers SET availability_status='On Duty' WHERE id=?",
                (ambulance["driver_id"],),
            )
            conn.commit()

    def complete_emergency(self, emergency_id):
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT assigned_ambulance_id,status FROM emergencies WHERE id=?", (emergency_id,)
            ).fetchone()
            if not row or row["status"] != "Assigned":
                raise ValueError("Only an assigned emergency can be completed.")
            conn.execute("UPDATE emergencies SET status='Completed' WHERE id=?", (emergency_id,))
            if row["assigned_ambulance_id"]:
                self._release_unit_if_idle(conn, row["assigned_ambulance_id"])
            conn.commit()

    def cancel_emergency(self, emergency_id):
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT assigned_ambulance_id,status FROM emergencies WHERE id=?", (emergency_id,)
            ).fetchone()
            if not row or row["status"] not in ("Pending", "Assigned"):
                raise ValueError("Only an active emergency can be cancelled.")
            conn.execute("UPDATE emergencies SET status='Cancelled' WHERE id=?", (emergency_id,))
            if row["assigned_ambulance_id"]:
                self._release_unit_if_idle(conn, row["assigned_ambulance_id"])
            conn.commit()

    def delete_emergency(self, emergency_id):
        with self._get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT assigned_ambulance_id,status FROM emergencies WHERE id=?", (emergency_id,)
            ).fetchone()
            if not row:
                raise ValueError("Emergency record not found.")
            ambulance_id = row["assigned_ambulance_id"]
            conn.execute("DELETE FROM emergencies WHERE id=?", (emergency_id,))
            if ambulance_id and row["status"] == "Assigned":
                self._release_unit_if_idle(conn, ambulance_id)
            conn.commit()

    @staticmethod
    def _release_unit_if_idle(conn, ambulance_id):
        active = conn.execute(
            "SELECT 1 FROM emergencies WHERE assigned_ambulance_id=? AND status='Assigned' LIMIT 1",
            (ambulance_id,),
        ).fetchone()
        if active:
            return
        row = conn.execute("SELECT driver_id FROM ambulances WHERE id=?", (ambulance_id,)).fetchone()
        conn.execute("UPDATE ambulances SET status='Available' WHERE id=?", (ambulance_id,))
        if row and row["driver_id"]:
            conn.execute(
                "UPDATE drivers SET availability_status='Available' WHERE id=?",
                (row["driver_id"],),
            )

    # ─────────────────────────────────────────────
    # ANALYTICS QUERIES
    # ─────────────────────────────────────────────

    def get_dashboard_stats(self):
        """Return key metrics for the dashboard."""
        with self._get_connection() as conn:
            c = conn.cursor()
            total_amb   = c.execute("SELECT COUNT(*) FROM ambulances").fetchone()[0]
            avail_amb   = c.execute("SELECT COUNT(*) FROM ambulances WHERE status='Available'").fetchone()[0]
            on_duty_amb = c.execute("SELECT COUNT(*) FROM ambulances WHERE status='On Duty'").fetchone()[0]
            maint_amb   = c.execute("SELECT COUNT(*) FROM ambulances WHERE status='Maintenance'").fetchone()[0]
            total_drv   = c.execute("SELECT COUNT(*) FROM drivers").fetchone()[0]
            active_emg  = c.execute("SELECT COUNT(*) FROM emergencies WHERE status IN ('Pending','Assigned')").fetchone()[0]
            total_emg   = c.execute("SELECT COUNT(*) FROM emergencies").fetchone()[0]
            avg_rt      = c.execute("SELECT AVG(response_time) FROM emergencies WHERE response_time IS NOT NULL").fetchone()[0]
        return {
            "total_ambulances":     total_amb,
            "available_ambulances": avail_amb,
            "on_duty_ambulances":   on_duty_amb,
            "maintenance_ambulances": maint_amb,
            "total_drivers":        total_drv,
            "active_emergencies":   active_emg,
            "total_emergencies":    total_emg,
            "avg_response_time":    round(avg_rt, 2) if avg_rt else 0.0,
        }

    def get_severity_distribution(self):
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT severity, COUNT(*) as count FROM emergencies GROUP BY severity"
            ).fetchall()
        return {r["severity"]: r["count"] for r in rows}

    def get_monthly_trend(self):
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT strftime('%Y-%m', request_time) as month, COUNT(*) as count
                FROM emergencies
                GROUP BY month ORDER BY month DESC LIMIT 12
            """).fetchall()
        return [(r["month"], r["count"]) for r in rows]

    def get_ambulance_utilization(self):
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT a.vehicle_number,
                       COUNT(e.id) as total_dispatches
                FROM ambulances a
                LEFT JOIN emergencies e ON a.id = e.assigned_ambulance_id
                GROUP BY a.id ORDER BY total_dispatches DESC
            """).fetchall()
        return [(r["vehicle_number"], r["total_dispatches"]) for r in rows]

    def get_response_time_by_severity(self):
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT severity, AVG(response_time) as avg_rt
                FROM emergencies
                WHERE response_time IS NOT NULL
                GROUP BY severity
            """).fetchall()
        return {r["severity"]: round(r["avg_rt"], 2) for r in rows}

    def log_activity(self, user_id, action, details=""):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO activity_log (user_id,action,details) VALUES (?,?,?)",
                (user_id, action, details)
            )
            conn.commit()

    def get_recent_activity(self, limit=20):
        with self._get_connection() as conn:
            rows = conn.execute(
                """SELECT l.*, u.username
                   FROM activity_log l LEFT JOIN users u ON u.id=l.user_id
                   ORDER BY l.timestamp DESC, l.id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_notification(self, user_id, title, message):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO notifications (user_id,title,message) VALUES (?,?,?)",
                (user_id, title, message),
            )
            conn.commit()

    def get_unread_notifications(self, user_id, limit=20):
        with self._get_connection() as conn:
            rows = conn.execute(
                """SELECT * FROM notifications
                   WHERE read_at IS NULL AND (user_id IS NULL OR user_id=?)
                   ORDER BY created_at DESC, id DESC LIMIT ?""",
                (user_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def mark_notification_read(self, notification_id, user_id):
        with self._get_connection() as conn:
            conn.execute(
                """UPDATE notifications SET read_at=CURRENT_TIMESTAMP
                   WHERE id=? AND (user_id IS NULL OR user_id=?)""",
                (notification_id, user_id),
            )
            conn.commit()

    def backup_database(self, destination):
        destination = os.path.abspath(destination)
        if destination == self.db_path:
            raise ValueError("Backup destination must differ from the active database.")
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        with self._get_connection() as source:
            with sqlite3.connect(destination, factory=ClosingConnection) as backup:
                source.backup(backup)

    def restore_database(self, source_path):
        source_path = os.path.abspath(source_path)
        if source_path == self.db_path:
            raise ValueError("Restore source must differ from the active database.")
        if not os.path.isfile(source_path):
            raise FileNotFoundError(source_path)
        with sqlite3.connect(source_path, factory=ClosingConnection) as source:
            integrity = source.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise sqlite3.DatabaseError("Backup failed SQLite integrity check.")
            version = source.execute("PRAGMA user_version").fetchone()[0]
            if version > self.CURRENT_SCHEMA_VERSION:
                raise sqlite3.DatabaseError("Backup was created by a newer application version.")
            tables = {
                row[0] for row in source.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            required = {"users", "drivers", "ambulances", "emergencies", "activity_log"}
            if not required.issubset(tables):
                raise sqlite3.DatabaseError("File is not a compatible dispatch database.")
            with self._get_connection() as destination:
                source.backup(destination)
        self.initialize_database()
