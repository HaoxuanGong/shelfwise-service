from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shelfwise.app import ShelfWiseApp
from shelfwise.auth import AuthError


class CatalogTests(unittest.TestCase):
    def test_search_finds_tags_and_hides_discontinued_by_default(self) -> None:
        app = ShelfWiseApp.in_memory()

        tagged = app.search_products("token-user-1", "vegan")
        discontinued = app.search_products("token-user-1", "cups")

        self.assertEqual([item["id"] for item in tagged], ["oat-milk"])
        self.assertEqual(discontinued, [])

    def test_ops_can_create_product_but_customer_cannot(self) -> None:
        app = ShelfWiseApp.in_memory()
        product = {
            "id": "tea-bags",
            "name": "Tea bags",
            "category": "drinks",
            "price_cents": 399,
            "stock": 20,
            "tags": ["pantry"],
        }

        with self.assertRaises(AuthError):
            app.upsert_product("token-user-1", product)

        created = app.upsert_product("token-ops", product)
        self.assertEqual(created["id"], "tea-bags")


if __name__ == "__main__":
    unittest.main()
