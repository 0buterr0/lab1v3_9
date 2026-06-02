from dataclasses import dataclass, field
from http.cookies import SimpleCookie
from typing import Dict, List, Optional, Tuple


@dataclass
class Request:
    """Розпарсений HTTP-запит у вигляді доменного об'єкта."""

    method: str
    path: str
    query: Dict[str, str] = field(default_factory=dict)
    form: Dict[str, str] = field(default_factory=dict)
    headers: Dict[str, str] = field(default_factory=dict)
    cookies: SimpleCookie = field(default_factory=SimpleCookie)
    path_params: Dict[str, str] = field(default_factory=dict)
    session: Dict[str, str] = field(default_factory=dict)
    user: Optional[object] = None

    def get(self, name: str, default: Optional[str] = None) -> Optional[str]:
        return self.form.get(name, self.query.get(name, default))


@dataclass
class Response:
    status: int = 200
    headers: List[Tuple[str, str]] = field(default_factory=list)
    body: bytes = b""
    cookies_to_set: List[str] = field(default_factory=list)

    def set_header(self, name: str, value: str) -> None:
        self.headers = [h for h in self.headers if h[0].lower() != name.lower()]
        self.headers.append((name, value))

    def add_cookie(self, raw_morsel: str) -> None:
        self.cookies_to_set.append(raw_morsel)

    @classmethod
    def html(cls, body: str, status: int = 200) -> "Response":
        data = body.encode("utf-8")
        r = cls(status=status, body=data)
        r.set_header("Content-Type", "text/html; charset=utf-8")
        r.set_header("Content-Length", str(len(data)))
        return r

    @classmethod
    def redirect(cls, location: str, status: int = 303) -> "Response":
        r = cls(status=status, body=b"")
        r.set_header("Location", location)
        r.set_header("Content-Length", "0")
        return r

    @classmethod
    def text(cls, body: str, status: int = 200) -> "Response":
        data = body.encode("utf-8")
        r = cls(status=status, body=data)
        r.set_header("Content-Type", "text/plain; charset=utf-8")
        r.set_header("Content-Length", str(len(data)))
        return r

    @classmethod
    def not_found(cls, message: str = "Not Found") -> "Response":
        return cls.html(f"<h1>404</h1><p>{message}</p>", status=404)
