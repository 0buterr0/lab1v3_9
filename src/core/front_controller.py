import mimetypes
import os
from http.cookies import SimpleCookie
from typing import Optional
from urllib.parse import parse_qs, urlsplit

from ..dao.user_dao import UserDAO
from .config import Config
from .http_types import Request, Response
from .logger import get_logger
from .router import Router
from .session import SessionStore

log = get_logger(__name__)


class FrontController:
    """Єдина точка входу для всіх HTTP-запитів. Виконує:
      1. Парсинг запиту в Request
      2. Завантаження сесії з cookie
      3. Перевірку авторизації (auth middleware)
      4. Диспетчеризацію в Router
      5. Запис session/cookie у Response
    Це класична реалізація шаблону Front Controller.
    """

    def __init__(self, router: Router, sessions: SessionStore,
                 user_dao: UserDAO) -> None:
        self._router = router
        self._sessions = sessions
        self._user_dao = user_dao

    def handle(self, method: str, raw_path: str, headers: dict,
               body_bytes: bytes) -> Response:
        parts = urlsplit(raw_path)
        path = parts.path or "/"

        # 1. Static files
        if path.startswith(Config.STATIC_URL):
            return self._serve_static(path)

        # 2. Parse request
        request = self._build_request(method, path, parts.query, headers, body_bytes)

        # 3. Load session
        sid = self._sessions.read_sid(request.cookies)
        request.session = self._sessions.load(sid)
        user_id = request.session.get("user_id")
        if user_id is not None:
            try:
                request.user = self._user_dao.find_by_id(int(user_id))
            except (TypeError, ValueError):
                request.user = None

        # 4. Route resolution
        resolved = self._router.resolve(method, path)
        if not resolved:
            log.info("404 %s %s", method, path)
            return Response.not_found()
        route, path_params = resolved
        request.path_params = path_params

        # 5. Auth middleware
        if route.auth_required and request.user is None:
            return Response.redirect(f"/login?next={path}")
        if route.admin_only and (request.user is None or not request.user.is_admin):
            return Response.html("<h1>403</h1><p>Forbidden</p>", status=403)

        # 6. Dispatch + persist session
        try:
            response = route.handler(request)
        except Exception as exc:  # pragma: no cover - defensive
            log.exception("Unhandled error in %s %s: %s", method, path, exc)
            return Response.html("<h1>500</h1><p>Internal Server Error</p>", status=500)

        self._persist_session(request, response, sid)
        log.info("%s %s -> %d", method, path, response.status)
        return response

    def _persist_session(self, request: Request, response: Response,
                         existing_sid: Optional[str]) -> None:
        if not request.session:
            # Empty session — if there was one, destroy it.
            if existing_sid:
                self._sessions.destroy(existing_sid)
                response.add_cookie(self._sessions.cookie_for(existing_sid, destroy=True))
            return
        sid = existing_sid or self._sessions.new_sid()
        self._sessions.save(sid, request.session)
        if sid != existing_sid:
            response.add_cookie(self._sessions.cookie_for(sid))

    def _build_request(self, method: str, path: str, raw_query: str,
                       headers: dict, body_bytes: bytes) -> Request:
        query = self._flatten(parse_qs(raw_query, keep_blank_values=True))
        form: dict = {}
        ctype = headers.get("Content-Type", "").lower()
        if method == "POST" and ctype.startswith("application/x-www-form-urlencoded"):
            try:
                form = self._flatten(
                    parse_qs(body_bytes.decode("utf-8"), keep_blank_values=True)
                )
            except UnicodeDecodeError:
                form = {}
        cookies = SimpleCookie()
        raw_cookie = headers.get("Cookie") or headers.get("cookie")
        if raw_cookie:
            cookies.load(raw_cookie)
        return Request(method=method, path=path, query=query, form=form,
                       headers=dict(headers), cookies=cookies)

    @staticmethod
    def _flatten(parsed: dict) -> dict:
        return {k: (v[0] if isinstance(v, list) and v else "") for k, v in parsed.items()}

    def _serve_static(self, path: str) -> Response:
        rel = path[len(Config.STATIC_URL):].lstrip("/")
        # Prevent path traversal
        safe = os.path.normpath(rel).replace("\\", "/")
        if safe.startswith("..") or safe.startswith("/"):
            return Response.not_found()
        full_path = os.path.join(Config.STATIC_DIR, safe)
        if not os.path.isfile(full_path):
            return Response.not_found()
        with open(full_path, "rb") as f:
            data = f.read()
        mime, _ = mimetypes.guess_type(full_path)
        r = Response(status=200, body=data)
        r.set_header("Content-Type", mime or "application/octet-stream")
        r.set_header("Content-Length", str(len(data)))
        return r
