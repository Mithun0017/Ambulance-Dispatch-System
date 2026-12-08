"""Role checks used by the desktop UI and its action handlers."""


ADMIN = "admin"
DISPATCH_ROLES = {ADMIN, "dispatcher"}


def has_role(user, allowed_roles):
    return bool(user) and user.get("role", "").lower() in allowed_roles


def can_manage_fleet(user):
    return has_role(user, {ADMIN})


def can_dispatch(user):
    return has_role(user, DISPATCH_ROLES)


def require_role(user, allowed_roles):
    if not has_role(user, allowed_roles):
        raise PermissionError("Your role is not permitted to perform this operation.")
