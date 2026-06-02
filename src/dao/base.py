from abc import ABC, abstractmethod
from typing import Any, Iterable, List, Optional

from ..core.db import Database, get_db


class BaseDAO(ABC):
    """Абстрактний DAO. Інкапсулює доступ до з'єднання й типові операції CRUD.

    Полімофризм: конкретні DAO перевизначають _row_to_entity для перетворення
    SQLite Row у відповідну доменну модель.
    """

    table: str = ""

    def __init__(self, db: Optional[Database] = None) -> None:
        self._db = db or get_db()

    @property
    def db(self) -> Database:
        return self._db

    @abstractmethod
    def _row_to_entity(self, row) -> Any:  # pragma: no cover - interface
        ...

    def _execute(self, sql: str, params: Iterable[Any] = ()) -> None:
        conn = self._db.connection()
        with conn:
            conn.execute(sql, tuple(params))

    def _executemany(self, sql: str, params_seq: Iterable[Iterable[Any]]) -> None:
        conn = self._db.connection()
        with conn:
            conn.executemany(sql, [tuple(p) for p in params_seq])

    def _query_one(self, sql: str, params: Iterable[Any] = ()):
        conn = self._db.connection()
        cur = conn.execute(sql, tuple(params))
        row = cur.fetchone()
        return self._row_to_entity(row) if row else None

    def _query_all(self, sql: str, params: Iterable[Any] = ()) -> List[Any]:
        conn = self._db.connection()
        cur = conn.execute(sql, tuple(params))
        return [self._row_to_entity(r) for r in cur.fetchall()]

    def _insert_returning_id(self, sql: str, params: Iterable[Any]) -> int:
        conn = self._db.connection()
        with conn:
            cur = conn.execute(sql, tuple(params))
            return int(cur.lastrowid)
