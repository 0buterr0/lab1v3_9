from .controllers.admin import AdminController
from .controllers.auth import AuthController
from .controllers.catalog import CatalogController
from .controllers.orders import OrdersController
from .core.config import Config
from .core.db import Database, set_db
from .core.front_controller import FrontController
from .core.logger import configure_logging, get_logger
from .core.router import Router
from .core.security import hash_password
from .core.server import HTTPServerRunner
from .core.session import SessionStore
from .core.templating import TemplateEngine
from .dao.order_dao import OrderDAO
from .dao.product_dao import ProductDAO
from .dao.user_dao import UserDAO

log = get_logger(__name__)


class Application:
    """Composition root. Створює усі залежності й запускає сервер."""

    def __init__(self, host: str = Config.HOST, port: int = Config.PORT,
                 db_path: str = Config.DB_PATH) -> None:
        configure_logging()
        self._host = host
        self._port = port

        self._db = Database(db_path)
        set_db(self._db)
        self._db.init_schema()

        self._user_dao = UserDAO(self._db)
        self._product_dao = ProductDAO(self._db)
        self._order_dao = OrderDAO(self._db)
        self._seed_initial_data()

        self._templates = TemplateEngine()
        self._sessions = SessionStore()

        self._auth = AuthController(self._templates, self._user_dao)
        self._catalog = CatalogController(self._templates, self._product_dao)
        self._orders = OrdersController(self._templates, self._product_dao,
                                        self._order_dao)
        self._admin = AdminController(self._templates, self._product_dao,
                                      self._user_dao, self._order_dao)

        self._router = self._build_router()
        self._front = FrontController(self._router, self._sessions, self._user_dao)

    def _seed_initial_data(self) -> None:
        if self._user_dao.find_by_username("admin") is None:
            self._user_dao.create("admin", hash_password("admin123"), "admin")
            log.info("Seeded admin user (admin/admin123)")
        if self._user_dao.find_by_username("client") is None:
            self._user_dao.create("client", hash_password("client123"), "customer")
            log.info("Seeded customer user (client/client123)")
        if not self._product_dao.list_all():
            self._product_dao.create("Ноутбук", "15.6\" 16GB RAM 512GB SSD", 25999.0, 10)
            self._product_dao.create("Смартфон", "6.1\" 8GB RAM 128GB", 13499.0, 25)
            self._product_dao.create("Навушники", "Бездротові з ANC", 2199.0, 50)
            log.info("Seeded initial catalog")

    def _build_router(self) -> Router:
        r = Router()
        # Public
        r.get("/", self._catalog.home)
        r.get("/login", self._auth.login_form)
        r.post("/login", self._auth.login)
        r.post("/logout", self._auth.logout)
        r.get("/products", self._catalog.list_products)
        r.get("/products/{id}", self._catalog.show_product)
        # Customer
        r.get("/orders", self._orders.my_orders, auth_required=True)
        r.post("/orders", self._orders.create, auth_required=True)
        r.post("/orders/{id}/pay", self._orders.pay, auth_required=True)
        # Admin
        r.get("/admin/products", self._admin.list_products,
              auth_required=True, admin_only=True)
        r.get("/admin/products/new", self._admin.new_product_form,
              auth_required=True, admin_only=True)
        r.post("/admin/products", self._admin.create_product,
               auth_required=True, admin_only=True)
        r.get("/admin/products/{id}/edit", self._admin.edit_product_form,
              auth_required=True, admin_only=True)
        r.post("/admin/products/{id}/update", self._admin.update_product,
               auth_required=True, admin_only=True)
        r.post("/admin/products/{id}/delete", self._admin.delete_product,
               auth_required=True, admin_only=True)
        r.get("/admin/users", self._admin.list_users,
              auth_required=True, admin_only=True)
        r.post("/admin/users/{id}/blacklist", self._admin.toggle_blacklist,
               auth_required=True, admin_only=True)
        r.get("/admin/orders", self._admin.list_orders,
              auth_required=True, admin_only=True)
        return r

    @property
    def front(self) -> FrontController:
        return self._front

    def run(self) -> None:
        runner = HTTPServerRunner(self._host, self._port, self._front)
        runner.start()
