from dataclasses import dataclass


@dataclass
class User:
    id: int
    username: str
    password_hash: str
    role: str
    blacklisted: bool = False

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"
