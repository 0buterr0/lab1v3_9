import sqlite3
import threading
from typing import Optional

from .config import Config
from .logger import get_logger

log = get_logger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK(role IN ('admin','customer')),
    blacklisted   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    price       REAL NOT NULL CHECK(price >= 0),
    stock       INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    product_id   INTEGER NOT NULL REFERENCES products(id),
    quantity     INTEGER NOT NULL CHECK(quantity > 0),
    total_price  REAL NOT NULL CHECK(total_price >= 0),
    status       TEXT NOT NULL CHECK(status IN ('new','paid','cancelled')),
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class Database:
    """Тонкий менеджер з'єднання з SQLite. Зберігає окреме з'єднання на потік."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = db_path or Config.DB_PATH
        self._local = threading.local()

    @property
    def path(self) -> str:
        return self._db_path

    def connection(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self._db_path, detect_types=sqlite3.PARSE_DECLTYPES)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            self._local.conn = conn
        return conn

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None

    def init_schema(self) -> None:
        log.info("Initializing database schema at %s", self._db_path)
        conn = self.connection()
        with conn:
            conn.executescript(SCHEMA_SQL)


_default: Optional[Database] = None


def get_db() -> Database:
    global _default
    if _default is None:
        _default = Database()
    return _default


def set_db(db: Database) -> None:
    global _default
    _default = db
