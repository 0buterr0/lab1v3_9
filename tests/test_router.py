import unittest

from src.core.http_types import Request, Response
from src.core.router import Router


def _handler(_: Request) -> Response:
    return Response.text("ok")


class RouterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.router = Router()
        self.router.get("/", _handler)
        self.router.get("/products", _handler)
        self.router.get("/products/{id}", _handler)
        self.router.post("/orders/{id}/pay", _handler)

    def test_resolves_static_route(self) -> None:
        match = self.router.resolve("GET", "/products")
        self.assertIsNotNone(match)
        _, params = match
        self.assertEqual(params, {})

    def test_resolves_parameterized_route(self) -> None:
        match = self.router.resolve("GET", "/products/42")
        self.assertIsNotNone(match)
        _, params = match
        self.assertEqual(params, {"id": "42"})

    def test_resolves_trailing_slash(self) -> None:
        self.assertIsNotNone(self.router.resolve("GET", "/products/"))
        self.assertIsNotNone(self.router.resolve("GET", "/products/42/"))

    def test_method_mismatch_does_not_resolve(self) -> None:
        self.assertIsNone(self.router.resolve("POST", "/products/42"))

    def test_unknown_route_returns_none(self) -> None:
        self.assertIsNone(self.router.resolve("GET", "/does-not-exist"))

    def test_multi_param_post_route(self) -> None:
        match = self.router.resolve("POST", "/orders/7/pay")
        self.assertIsNotNone(match)
        _, params = match
        self.assertEqual(params["id"], "7")

    def test_param_does_not_cross_slash(self) -> None:
        # /products/{id} must NOT match /products/42/extra
        self.assertIsNone(self.router.resolve("GET", "/products/42/extra"))
