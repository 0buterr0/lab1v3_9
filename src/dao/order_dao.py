from typing import List, Optional

from ..models.order import Order
from .base import BaseDAO


class OrderDAO(BaseDAO):
    table = "orders"

    def _row_to_entity(self, row) -> Order:
        return Order(
            id=row["id"],
            user_id=row["user_id"],
            product_id=row["product_id"],
            quantity=int(row["quantity"]),
            total_price=float(row["total_price"]),
            status=row["status"],
            created_at=row["created_at"],
            product_name=row["product_name"] if "product_name" in row.keys() else None,
            username=row["username"] if "username" in row.keys() else None,
        )

    def create(self, user_id: int, product_id: int, quantity: int,
               total_price: float) -> int:
        return self._insert_returning_id(
            "INSERT INTO orders (user_id, product_id, quantity, total_price, status) "
            "VALUES (?, ?, ?, ?, 'new')",
            (user_id, product_id, quantity, total_price),
        )

    def find_by_id(self, order_id: int) -> Optional[Order]:
        return self._query_one(
            "SELECT o.id, o.user_id, o.product_id, o.quantity, o.total_price, "
            "       o.status, o.created_at, p.name AS product_name, u.username "
            "FROM orders o "
            "JOIN products p ON p.id = o.product_id "
            "JOIN users u ON u.id = o.user_id "
            "WHERE o.id = ?",
            (order_id,),
        )

    def list_for_user(self, user_id: int) -> List[Order]:
        return self._query_all(
            "SELECT o.id, o.user_id, o.product_id, o.quantity, o.total_price, "
            "       o.status, o.created_at, p.name AS product_name, u.username "
            "FROM orders o "
            "JOIN products p ON p.id = o.product_id "
            "JOIN users u ON u.id = o.user_id "
            "WHERE o.user_id = ? ORDER BY o.id DESC",
            (user_id,),
        )

    def list_all(self) -> List[Order]:
        return self._query_all(
            "SELECT o.id, o.user_id, o.product_id, o.quantity, o.total_price, "
            "       o.status, o.created_at, p.name AS product_name, u.username "
            "FROM orders o "
            "JOIN products p ON p.id = o.product_id "
            "JOIN users u ON u.id = o.user_id "
            "ORDER BY o.id DESC"
        )

    def set_status(self, order_id: int, status: str) -> None:
        self._execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order_id),
        )

    def count_unpaid_for_user(self, user_id: int) -> int:
        conn = self._db.connection()
        cur = conn.execute(
            "SELECT COUNT(*) AS c FROM orders WHERE user_id = ? AND status = 'new'",
            (user_id,),
        )
        return int(cur.fetchone()["c"])
