"""Role-checked application operations for UI action handlers."""

from database.db_manager import DatabaseManager
from services.dispatch_engine import DispatchEngine
from services.permissions import ADMIN, DISPATCH_ROLES, require_role


class OperationsService:
    def __init__(self, user, db=None):
        self.user = user
        self.db = db or DatabaseManager()
        self.dispatch_engine = DispatchEngine(self.db)

    def add_ambulance(self, **data):
        require_role(self.user, {ADMIN})
        return self.db.add_ambulance(**data)

    def update_ambulance(self, ambulance_id, **data):
        require_role(self.user, {ADMIN})
        return self.db.update_ambulance(ambulance_id, **data)

    def delete_ambulance(self, ambulance_id):
        require_role(self.user, {ADMIN})
        return self.db.delete_ambulance(ambulance_id)

    def add_driver(self, **data):
        require_role(self.user, {ADMIN})
        return self.db.add_driver(**data)

    def update_driver(self, driver_id, **data):
        require_role(self.user, {ADMIN})
        return self.db.update_driver(driver_id, **data)

    def delete_driver(self, driver_id):
        require_role(self.user, {ADMIN})
        return self.db.delete_driver(driver_id)

    def add_emergency(self, **data):
        require_role(self.user, DISPATCH_ROLES)
        return self.db.add_emergency(**data)

    def dispatch_emergency(self, emergency_id):
        require_role(self.user, DISPATCH_ROLES)
        return self.dispatch_engine.auto_dispatch(emergency_id)

    def complete_emergency(self, emergency_id):
        require_role(self.user, DISPATCH_ROLES)
        return self.db.complete_emergency(emergency_id)

    def cancel_emergency(self, emergency_id):
        require_role(self.user, DISPATCH_ROLES)
        return self.db.cancel_emergency(emergency_id)

    def delete_emergency(self, emergency_id):
        require_role(self.user, {ADMIN})
        return self.db.delete_emergency(emergency_id)

    def backup_database(self, destination):
        require_role(self.user, {ADMIN})
        return self.db.backup_database(destination)

    def restore_database(self, source_path):
        require_role(self.user, {ADMIN})
        return self.db.restore_database(source_path)
