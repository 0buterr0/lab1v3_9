import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from .http_types import Request, Response


HandlerType = Callable[[Request], Response]


@dataclass
class Route:
    method: str
    pattern: str
    handler: HandlerType
    auth_required: bool = False
    admin_only: bool = False
    _regex: "re.Pattern" = None  # type: ignore[assignment]

    def compile(self) -> None:
        regex_parts: List[str] = []
        for segment in self.pattern.strip("/").split("/"):
            if not segment:
                continue
            if segment.startswith("{") and segment.endswith("}"):
                name = segment[1:-1]
                regex_parts.append(f"(?P<{name}>[^/]+)")
            else:
                regex_parts.append(re.escape(segment))
        body = "/" + "/".join(regex_parts) if regex_parts else "/"
        self._regex = re.compile(f"^{body}/?$")

    def match(self, method: str, path: str) -> Optional[dict]:
        if method.upper() != self.method.upper():
            return None
        m = self._regex.match(path)
        if not m:
            return None
        return m.groupdict()


class Router:
    """Власна реалізація routing по HTTP-запитам — без використання
    високорівневих фреймворків. Підтримує параметри шляху виду /products/{id}.
    """

    def __init__(self) -> None:
        self._routes: List[Route] = []

    def add(self, method: str, pattern: str, handler: HandlerType,
            auth_required: bool = False, admin_only: bool = False) -> None:
        route = Route(method=method, pattern=pattern, handler=handler,
                      auth_required=auth_required, admin_only=admin_only)
        route.compile()
        self._routes.append(route)

    def get(self, pattern: str, handler: HandlerType, **kwargs) -> None:
        self.add("GET", pattern, handler, **kwargs)

    def post(self, pattern: str, handler: HandlerType, **kwargs) -> None:
        self.add("POST", pattern, handler, **kwargs)

    def resolve(self, method: str, path: str) -> Optional[Tuple[Route, dict]]:
        for route in self._routes:
            params = route.match(method, path)
            if params is not None:
                return route, params
        return None
