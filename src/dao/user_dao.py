from typing import List, Optional

from ..models.user import User
from .base import BaseDAO


class UserDAO(BaseDAO):
    table = "users"

    def _row_to_entity(self, row) -> User:
        return User(
            id=row["id"],
            username=row["username"],
            password_hash=row["password_hash"],
            role=row["role"],
            blacklisted=bool(row["blacklisted"]),
        )

    def find_by_id(self, user_id: int) -> Optional[User]:
        return self._query_one(
            "SELECT id, username, password_hash, role, blacklisted "
            "FROM users WHERE id = ?",
            (user_id,),
        )

    def find_by_username(self, username: str) -> Optional[User]:
        return self._query_one(
            "SELECT id, username, password_hash, role, blacklisted "
            "FROM users WHERE username = ?",
            (username,),
        )

    def list_customers(self) -> List[User]:
        return self._query_all(
            "SELECT id, username, password_hash, role, blacklisted "
            "FROM users WHERE role = 'customer' ORDER BY username"
        )

    def create(self, username: str, password_hash: str, role: str) -> int:
        return self._insert_returning_id(
            "INSERT INTO users (username, password_hash, role, blacklisted) "
            "VALUES (?, ?, ?, 0)",
            (username, password_hash, role),
        )

    def set_blacklisted(self, user_id: int, value: bool) -> None:
        self._execute(
            "UPDATE users SET blacklisted = ? WHERE id = ?",
            (1 if value else 0, user_id),
        )
