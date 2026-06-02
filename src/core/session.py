import secrets
import threading
import time
from http.cookies import SimpleCookie
from typing import Dict, Optional

from .config import Config


class SessionStore:
    """In-memory session store на основі cookie з ідентифікатором сесії.

    У продакшені сесію зберігали б у Redis/БД, але для лабораторної in-memory
    достатньо. Цикл життя cookie: TTL через Max-Age.
    """

    def __init__(self, ttl_seconds: int = Config.SESSION_TTL_SECONDS) -> None:
        self._ttl = ttl_seconds
        self._lock = threading.Lock()
        self._data: Dict[str, Dict[str, str]] = {}
        self._expires: Dict[str, float] = {}

    def _purge_expired(self) -> None:
        now = time.time()
        expired = [sid for sid, exp in self._expires.items() if exp < now]
        for sid in expired:
            self._data.pop(sid, None)
            self._expires.pop(sid, None)

    def load(self, sid: Optional[str]) -> Dict[str, str]:
        if not sid:
            return {}
        with self._lock:
            self._purge_expired()
            if sid not in self._data:
                return {}
            self._expires[sid] = time.time() + self._ttl
            return dict(self._data[sid])

    def save(self, sid: str, data: Dict[str, str]) -> None:
        with self._lock:
            self._data[sid] = dict(data)
            self._expires[sid] = time.time() + self._ttl

    def destroy(self, sid: Optional[str]) -> None:
        if not sid:
            return
        with self._lock:
            self._data.pop(sid, None)
            self._expires.pop(sid, None)

    def new_sid(self) -> str:
        return secrets.token_urlsafe(32)

    def cookie_for(self, sid: str, *, destroy: bool = False) -> str:
        c = SimpleCookie()
        c[Config.SESSION_COOKIE] = "" if destroy else sid
        morsel = c[Config.SESSION_COOKIE]
        morsel["path"] = "/"
        morsel["httponly"] = True
        morsel["samesite"] = "Lax"
        morsel["max-age"] = "0" if destroy else str(self._ttl)
        return morsel.OutputString()

    def read_sid(self, cookies: SimpleCookie) -> Optional[str]:
        if Config.SESSION_COOKIE in cookies:
            value = cookies[Config.SESSION_COOKIE].value
            return value or None
        return None
