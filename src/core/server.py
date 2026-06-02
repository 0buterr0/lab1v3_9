from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

from .front_controller import FrontController
from .http_types import Response
from .logger import get_logger

log = get_logger(__name__)


def make_handler_class(front: FrontController) -> type:
    """Створює клас обробника, прив'язаного до конкретного FrontController."""

    class _Handler(BaseHTTPRequestHandler):
        server_version = "Lab1Shop/1.0"

        def log_message(self, format: str, *args) -> None:  # noqa: A003
            # Підмінюємо стандартне логування http.server на наш logger.
            log.debug("http.server: " + format, *args)

        def _read_body(self) -> bytes:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0:
                return b""
            return self.rfile.read(length)

        def _dispatch(self, method: str) -> None:
            headers = {k: v for k, v in self.headers.items()}
            response = front.handle(method, self.path, headers, self._read_body())
            self._write_response(response)

        def _write_response(self, response: Response) -> None:
            self.send_response(response.status)
            for name, value in response.headers:
                self.send_header(name, value)
            for raw_cookie in response.cookies_to_set:
                self.send_header("Set-Cookie", raw_cookie)
            self.end_headers()
            if response.body:
                self.wfile.write(response.body)

        def do_GET(self) -> None:  # noqa: N802
            self._dispatch("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._dispatch("POST")

    return _Handler


class HTTPServerRunner:
    def __init__(self, host: str, port: int, front: FrontController) -> None:
        self._host = host
        self._port = port
        self._front = front
        self._server: ThreadingHTTPServer | None = None

    def start(self) -> None:
        handler_cls = make_handler_class(self._front)
        self._server = ThreadingHTTPServer((self._host, self._port), handler_cls)
        log.info("Listening on http://%s:%d", self._host, self._port)
        try:
            self._server.serve_forever()
        except KeyboardInterrupt:
            log.info("Shutting down by KeyboardInterrupt")
        finally:
            self._server.server_close()

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
