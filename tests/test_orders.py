from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shelfwise.app import ShelfWiseApp
from shelfwise.auth import AuthError
from shelfwise.orders import OrderError


class OrderTests(unittest.TestCase):
    def test_create_order_reserves_stock(self) -> None:
        app = ShelfWiseApp.in_memory()

        order = app.create_order(
            "token-user-1",
            [{"product_id": "coffee-beans", "quantity": 2}],
        )
        coffee = app.catalog.get_product("coffee-beans")

        self.assertEqual(order["status"], "pending")
        self.assertEqual(coffee.stock, 10)

    def test_cancel_pending_order_releases_stock(self) -> None:
        app = ShelfWiseApp.in_memory()
        order = app.create_order(
            "token-user-1",
            [{"product_id": "oat-milk", "quantity": 3}],
        )

        cancelled = app.cancel_order("token-user-1", order["id"])
        oat_milk = app.catalog.get_product("oat-milk")

        self.assertEqual(cancelled["status"], "cancelled")
        self.assertEqual(oat_milk.stock, 8)

    def test_ops_can_mark_paid_and_fulfill_order(self) -> None:
        app = ShelfWiseApp.in_memory()
        order = app.create_order(
            "token-user-1",
            [{"product_id": "coffee-beans", "quantity": 1}],
        )

        paid = app.mark_paid("token-ops", order["id"])
        fulfilled = app.fulfill_order("token-ops", order["id"])

        self.assertEqual(paid["status"], "paid")
        self.assertEqual(fulfilled["status"], "fulfilled")

    def test_customer_cannot_pay_order(self) -> None:
        app = ShelfWiseApp.in_memory()
        order = app.create_order(
            "token-user-1",
            [{"product_id": "coffee-beans", "quantity": 1}],
        )

        with self.assertRaises(AuthError):
            app.mark_paid("token-user-1", order["id"])

    def test_cannot_sell_discontinued_product(self) -> None:
        app = ShelfWiseApp.in_memory()

        with self.assertRaises(OrderError):
            app.create_order(
                "token-user-1",
                [{"product_id": "paper-cups", "quantity": 1}],
            )


if __name__ == "__main__":
    unittest.main()
