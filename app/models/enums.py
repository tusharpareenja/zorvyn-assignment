import enum


class UserRole(str, enum.Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"


class UserStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"


class TransactionType(str, enum.Enum):
    income = "income"
    expense = "expense"
