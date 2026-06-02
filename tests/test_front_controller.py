import os
import tempfile
import unittest

from src.app import Application


class FrontControllerTests(unittest.TestCase):
    """Інтеграційні тести: проганяємо реальні Request -> Response через
    front controller, без піднімання TCP-сокету."""

    def setUp(self) -> None:
        fd, self.db_path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = Application(host="127.0.0.1", port=0, db_path=self.db_path)
        self.front = self.app.front

    def tearDown(self) -> None:
        try:
            os.unlink(self.db_path)
        except OSError:
            pass

    def _get(self, path: str, headers=None):
        return self.front.handle("GET", path, headers or {}, b"")

    def _post(self, path: str, form: dict, headers=None):
        body = "&".join(f"{k}={v}" for k, v in form.items()).encode("utf-8")
        hdrs = {"Content-Type": "application/x-www-form-urlencoded"}
        if headers:
            hdrs.update(headers)
        return self.front.handle("POST", path, hdrs, body)

    @staticmethod
    def _extract_sid(response) -> str:
        for raw in response.cookies_to_set:
            if raw.startswith("SID="):
                return raw.split(";", 1)[0]
        raise AssertionError("No SID cookie set")

    def test_home_accessible_without_login(self) -> None:
        r = self._get("/")
        self.assertEqual(r.status, 200)
        self.assertIn(b"\xd0\x9a\xd0\xb0\xd1\x82\xd0\xb0\xd0\xbb\xd0\xbe\xd0\xb3", r.body)  # "Каталог"

    def test_protected_route_redirects_to_login(self) -> None:
        r = self._get("/orders")
        self.assertEqual(r.status, 303)
        location = dict(r.headers).get("Location")
        self.assertTrue(location.startswith("/login"))

    def test_admin_route_forbidden_for_customer(self) -> None:
        # login as client
        r = self._post("/login", {"username": "client", "password": "client123"})
        cookie = self._extract_sid(r)
        r2 = self._get("/admin/products", headers={"Cookie": cookie})
        self.assertEqual(r2.status, 403)

    def test_login_success_sets_session_cookie(self) -> None:
        r = self._post("/login", {"username": "admin", "password": "admin123"})
        self.assertEqual(r.status, 303)
        sid_cookie = self._extract_sid(r)
        self.assertTrue(sid_cookie.startswith("SID="))

    def test_login_invalid_credentials_redirects_with_error(self) -> None:
        r = self._post("/login", {"username": "admin", "password": "wrong"})
        self.assertEqual(r.status, 303)
        location = dict(r.headers).get("Location")
        self.assertIn("error=invalid", location)

    def test_unknown_route_returns_404(self) -> None:
        self.assertEqual(self._get("/no/such/path").status, 404)

    def test_full_admin_product_crud_flow(self) -> None:
        login = self._post("/login", {"username": "admin", "password": "admin123"})
        cookie = self._extract_sid(login)
        hdrs = {"Cookie": cookie}

        create = self._post(
            "/admin/products",
            {"name": "TestItem", "description": "d", "price": "9.99", "stock": "3"},
            headers=hdrs,
        )
        self.assertEqual(create.status, 303)

        listed = self._get("/admin/products", headers=hdrs)
        self.assertEqual(listed.status, 200)
        self.assertIn(b"TestItem", listed.body)

    def test_customer_can_place_order_and_pay(self) -> None:
        login = self._post("/login", {"username": "client", "password": "client123"})
        cookie = self._extract_sid(login)
        hdrs = {"Cookie": cookie}

        # Pick any product seeded by the app
        product = self.app._product_dao.list_all()[0]

        place = self._post(
            "/orders",
            {"product_id": str(product.id), "quantity": "1"},
            headers=hdrs,
        )
        self.assertEqual(place.status, 303)

        orders_page = self._get("/orders", headers=hdrs)
        self.assertEqual(orders_page.status, 200)
        self.assertIn(b"new", orders_page.body)

        orders = self.app._order_dao.list_for_user(self.app._user_dao.find_by_username("client").id)
        self.assertEqual(len(orders), 1)

        pay = self._post(f"/orders/{orders[0].id}/pay", {}, headers=hdrs)
        self.assertEqual(pay.status, 303)
        refreshed = self.app._order_dao.find_by_id(orders[0].id)
        self.assertEqual(refreshed.status, "paid")

    def test_blacklisted_user_cannot_login(self) -> None:
        user = self.app._user_dao.find_by_username("client")
        self.app._user_dao.set_blacklisted(user.id, True)
        r = self._post("/login", {"username": "client", "password": "client123"})
        self.assertEqual(r.status, 303)
        self.assertIn("blacklisted", dict(r.headers).get("Location", ""))

    def test_static_file_served(self) -> None:
        r = self._get("/static/style.css")
        self.assertEqual(r.status, 200)
        self.assertTrue(dict(r.headers)["Content-Type"].startswith("text/css"))


if __name__ == "__main__":
    unittest.main()
