import unittest
from http.cookies import SimpleCookie

from src.core.config import Config
from src.core.session import SessionStore


class SessionStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = SessionStore(ttl_seconds=60)

    def test_load_returns_empty_for_missing_sid(self) -> None:
        self.assertEqual(self.store.load(None), {})
        self.assertEqual(self.store.load("unknown"), {})

    def test_save_and_load_round_trip(self) -> None:
        sid = self.store.new_sid()
        self.store.save(sid, {"user_id": "1"})
        self.assertEqual(self.store.load(sid), {"user_id": "1"})

    def test_destroy_removes_session(self) -> None:
        sid = self.store.new_sid()
        self.store.save(sid, {"k": "v"})
        self.store.destroy(sid)
        self.assertEqual(self.store.load(sid), {})

    def test_cookie_for_normal_session(self) -> None:
        raw = self.store.cookie_for("abc")
        self.assertIn(f"{Config.SESSION_COOKIE}=abc", raw)
        self.assertIn("HttpOnly", raw)
        self.assertIn("Path=/", raw)

    def test_cookie_for_destroy_has_zero_max_age(self) -> None:
        raw = self.store.cookie_for("abc", destroy=True)
        self.assertIn("Max-Age=0", raw)

    def test_read_sid_parses_cookie_header(self) -> None:
        c = SimpleCookie()
        c.load(f"{Config.SESSION_COOKIE}=xyz123")
        self.assertEqual(self.store.read_sid(c), "xyz123")

    def test_read_sid_returns_none_when_missing(self) -> None:
        self.assertIsNone(self.store.read_sid(SimpleCookie()))

    def test_new_sid_returns_unique_values(self) -> None:
        self.assertNotEqual(self.store.new_sid(), self.store.new_sid())
