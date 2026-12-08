import hashlib
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from database.db_manager import DatabaseManager
from services.dispatch_engine import DispatchEngine
from services.operations_service import OperationsService
from services.permissions import can_dispatch, can_manage_fleet


class DispatchDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "dispatch.db")
        self.db = DatabaseManager(db_path=self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def add_unit(self, vehicle, latitude, longitude, driver_status="Available"):
        self.db.add_driver(
            vehicle, "555-0100", vehicle + "-LIC", 4, driver_status
        )
        driver = next(
            row for row in self.db.get_all_drivers()
            if row["license_number"] == vehicle + "-LIC"
        )
        self.db.add_ambulance(
            vehicle, "Available", latitude, longitude, driver["id"]
        )
        ambulance = next(
            row for row in self.db.get_all_ambulances()
            if row["vehicle_number"] == vehicle
        )
        return driver, ambulance

    def add_emergency(self, severity="Medium"):
        return self.db.add_emergency(
            "Demo Patient", "555-0110", severity, 31.52, 74.35
        )

    def test_password_hashing_and_legacy_upgrade(self):
        self.db.add_user("new-user", "secret123", "dispatcher")
        with closing(sqlite3.connect(self.db_path)) as conn:
            stored = conn.execute(
                "SELECT password FROM users WHERE username='new-user'"
            ).fetchone()[0]
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))
        self.assertIsNotNone(self.db.authenticate_user("new-user", "secret123"))
        self.assertIsNone(self.db.authenticate_user("new-user", "wrong"))

        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                "INSERT INTO users (username,password,role) VALUES (?,?,?)",
                ("legacy", hashlib.sha256(b"old-pass").hexdigest(), "dispatcher"),
            )
            conn.commit()
        self.assertIsNotNone(self.db.authenticate_user("legacy", "old-pass"))
        with closing(sqlite3.connect(self.db_path)) as conn:
            migrated = conn.execute(
                "SELECT password FROM users WHERE username='legacy'"
            ).fetchone()[0]
        self.assertTrue(migrated.startswith("pbkdf2_sha256$"))

    def test_off_duty_driver_is_not_dispatchable(self):
        self.add_unit("AMB-AVAILABLE", 31.52, 74.35)
        self.add_unit("AMB-OFF-DUTY", 31.5201, 74.3501, "Off Duty")
        engine = DispatchEngine.__new__(DispatchEngine)
        engine.db = self.db

        result = engine.find_nearest_ambulance(31.52, 74.35)

        self.assertEqual(result["ambulance"].vehicle_number, "AMB-AVAILABLE")

    def test_queue_is_severity_ordered_and_assignment_updates_driver(self):
        low_id = self.add_emergency("Low")
        critical_id = self.add_emergency("Critical")
        driver, ambulance = self.add_unit("AMB-001", 31.52, 74.35)
        engine = DispatchEngine.__new__(DispatchEngine)
        engine.db = self.db

        active = self.db.get_active_emergencies()
        self.assertEqual([row["id"] for row in active], [critical_id, low_id])
        result = engine.auto_dispatch(critical_id)
        self.assertTrue(result["success"])
        self.assertEqual(
            self.db.get_all_drivers()[0]["availability_status"], "On Duty"
        )
        with self.assertRaises(ValueError):
            self.db.update_driver(
                driver["id"], driver["name"], driver["phone"],
                driver["license_number"], driver["experience_years"], "Available",
            )

        self.db.complete_emergency(critical_id)
        self.assertEqual(
            next(a for a in self.db.get_all_ambulances() if a["id"] == ambulance["id"])["status"],
            "Available",
        )
        self.assertEqual(
            next(d for d in self.db.get_all_drivers() if d["id"] == driver["id"])["availability_status"],
            "Available",
        )

    def test_deleting_active_emergency_releases_assigned_unit(self):
        emergency_id = self.add_emergency()
        driver, ambulance = self.add_unit("AMB-002", 31.52, 74.35)
        self.db.assign_ambulance_to_emergency(emergency_id, ambulance["id"], 0.0)

        self.db.delete_emergency(emergency_id)

        current_ambulance = next(
            a for a in self.db.get_all_ambulances() if a["id"] == ambulance["id"]
        )
        current_driver = next(
            d for d in self.db.get_all_drivers() if d["id"] == driver["id"]
        )
        self.assertEqual(current_ambulance["status"], "Available")
        self.assertEqual(current_driver["availability_status"], "Available")

    def test_database_backup_and_restore(self):
        self.db.add_emergency("Before restore", "555-0199", "Low", 31.5, 74.3)
        backup_path = os.path.join(self.temp_dir.name, "backup.db")
        self.db.backup_database(backup_path)
        self.db.add_emergency("After backup", "555-0198", "High", 31.5, 74.3)

        self.db.restore_database(backup_path)

        self.assertEqual(len(self.db.get_all_emergencies()), 1)

    def test_role_permissions(self):
        self.assertTrue(can_manage_fleet({"role": "admin"}))
        self.assertFalse(can_manage_fleet({"role": "dispatcher"}))
        self.assertTrue(can_dispatch({"role": "dispatcher"}))
        self.assertFalse(can_dispatch({"role": "viewer"}))

    def test_viewer_cannot_mutate_through_operations_service(self):
        operations = OperationsService({"role": "viewer"}, self.db)

        with self.assertRaises(PermissionError):
            operations.add_emergency(
                patient_name="Demo", phone="555-0100", severity="Low",
                latitude=31.5, longitude=74.3,
            )

    def test_database_rejects_invalid_coordinates(self):
        with self.assertRaises(ValueError):
            self.db.add_emergency("Demo", "555-0100", "Low", 91, 74.3)

    def test_in_app_notifications_can_be_acknowledged(self):
        self.db.add_notification(None, "Demo alert", "No external message sent.")
        notification = self.db.get_unread_notifications(None)[0]

        self.db.mark_notification_read(notification["id"], None)

        self.assertEqual(self.db.get_unread_notifications(None), [])


if __name__ == "__main__":
    unittest.main()
