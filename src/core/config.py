import os


class Config:
    HOST: str = os.environ.get("APP_HOST", "127.0.0.1")
    PORT: int = int(os.environ.get("APP_PORT", "8000"))
    DB_PATH: str = os.environ.get("APP_DB", "shop.sqlite")
    SESSION_COOKIE: str = "SID"
    SESSION_TTL_SECONDS: int = 60 * 60 * 8
    TEMPLATES_DIR: str = "views"
    STATIC_DIR: str = "static"
    STATIC_URL: str = "/static/"
