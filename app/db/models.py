"""Import all models once so Alembic can discover their metadata."""

from app.modules.auth.model import EmailOtp, RefreshSession
from app.modules.categories.model import Category
from app.modules.expenses.model import Expense, ExpenseSplit
from app.modules.groups.model import Group, GroupMember
from app.modules.personal.model import PersonalCategory, PersonalExpense
from app.modules.settlements.model import Settlement
from app.modules.users.model import User

__all__ = [
    "Category",
    "EmailOtp",
    "Expense",
    "ExpenseSplit",
    "Group",
    "GroupMember",
    "PersonalCategory",
    "PersonalExpense",
    "RefreshSession",
    "Settlement",
    "User",
]
