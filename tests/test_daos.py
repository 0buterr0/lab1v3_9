import os
import tempfile
import unittest

from src.core.db import Database
from src.core.security import hash_password
from src.dao.order_dao import OrderDAO
from src.dao.product_dao import ProductDAO
from src.dao.user_dao import UserDAO


class DAOTestCase(unittest.TestCase):
    def setUp(self) -> None:
        fd, self.db_path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.db = Database(self.db_path)
        self.db.init_schema()
        self.users = UserDAO(self.db)
        self.products = ProductDAO(self.db)
        self.orders = OrderDAO(self.db)

    def tearDown(self) -> None:
        self.db.close()
        try:
            os.unlink(self.db_path)
        except OSError:
            pass


class UserDAOTests(DAOTestCase):
    def test_create_and_find(self) -> None:
        uid = self.users.create("alice", hash_password("pw"), "customer")
        user = self.users.find_by_id(uid)
        self.assertIsNotNone(user)
        self.assertEqual(user.username, "alice")
        self.assertEqual(user.role, "customer")
        self.assertFalse(user.blacklisted)

    def test_find_by_username(self) -> None:
        self.users.create("bob", hash_password("pw"), "customer")
        self.assertIsNotNone(self.users.find_by_username("bob"))
        self.assertIsNone(self.users.find_by_username("nobody"))

    def test_set_blacklisted_toggles(self) -> None:
        uid = self.users.create("c", hash_password("pw"), "customer")
        self.users.set_blacklisted(uid, True)
        self.assertTrue(self.users.find_by_id(uid).blacklisted)
        self.users.set_blacklisted(uid, False)
        self.assertFalse(self.users.find_by_id(uid).blacklisted)

    def test_list_customers_excludes_admins(self) -> None:
        self.users.create("admin1", hash_password("pw"), "admin")
        self.users.create("u1", hash_password("pw"), "customer")
        self.users.create("u2", hash_password("pw"), "customer")
        listed = self.users.list_customers()
        self.assertEqual([u.username for u in listed], ["u1", "u2"])


class ProductDAOTests(DAOTestCase):
    def test_crud_cycle(self) -> None:
        pid = self.products.create("Book", "Novel", 199.0, 5)
        self.assertEqual(len(self.products.list_all()), 1)

        p = self.products.find_by_id(pid)
        self.assertEqual(p.name, "Book")

        self.products.update(pid, "Book v2", "Updated", 249.0, 7)
        p2 = self.products.find_by_id(pid)
        self.assertEqual(p2.name, "Book v2")
        self.assertAlmostEqual(p2.price, 249.0)
        self.assertEqual(p2.stock, 7)

        self.products.delete(pid)
        self.assertIsNone(self.products.find_by_id(pid))

    def test_decrement_stock_success(self) -> None:
        pid = self.products.create("X", "", 10.0, 3)
        self.assertTrue(self.products.decrement_stock(pid, 2))
        self.assertEqual(self.products.find_by_id(pid).stock, 1)

    def test_decrement_stock_insufficient(self) -> None:
        pid = self.products.create("X", "", 10.0, 1)
        self.assertFalse(self.products.decrement_stock(pid, 5))
        self.assertEqual(self.products.find_by_id(pid).stock, 1)


class OrderDAOTests(DAOTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.uid = self.users.create("u", hash_password("pw"), "customer")
        self.pid = self.products.create("P", "", 50.0, 10)

    def test_create_and_list(self) -> None:
        oid = self.orders.create(self.uid, self.pid, 2, 100.0)
        self.assertGreater(oid, 0)
        my = self.orders.list_for_user(self.uid)
        self.assertEqual(len(my), 1)
        self.assertEqual(my[0].product_name, "P")
        self.assertEqual(my[0].username, "u")
        self.assertEqual(my[0].status, "new")

    def test_set_status(self) -> None:
        oid = self.orders.create(self.uid, self.pid, 1, 50.0)
        self.orders.set_status(oid, "paid")
        self.assertEqual(self.orders.find_by_id(oid).status, "paid")

    def test_count_unpaid_for_user(self) -> None:
        self.orders.create(self.uid, self.pid, 1, 50.0)
        oid2 = self.orders.create(self.uid, self.pid, 1, 50.0)
        self.orders.set_status(oid2, "paid")
        self.assertEqual(self.orders.count_unpaid_for_user(self.uid), 1)


if __name__ == "__main__":
    unittest.main()
