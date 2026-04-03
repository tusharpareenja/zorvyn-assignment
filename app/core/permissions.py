from app.models.enums import UserRole


def can_read_dashboard(role: UserRole) -> bool:
    """Viewer, Analyst, Admin — aggregated dashboard data."""
    return role in (UserRole.viewer, UserRole.analyst, UserRole.admin)


def can_list_records(role: UserRole) -> bool:
    """Analyst and Admin — raw transaction rows and filters."""
    return role in (UserRole.analyst, UserRole.admin)


def can_write_records(role: UserRole) -> bool:
    return role == UserRole.admin


def can_delete_records(role: UserRole) -> bool:
    return role == UserRole.admin


def can_manage_users(role: UserRole) -> bool:
    return role == UserRole.admin
