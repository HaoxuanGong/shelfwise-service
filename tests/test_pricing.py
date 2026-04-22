from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shelfwise.models import OrderLine
from shelfwise.pricing import price_order


class PricingTests(unittest.TestCase):
    def test_save10_discount_is_ten_percent(self) -> None:
        breakdown = price_order(
            [OrderLine(product_id="coffee-beans", quantity=2, unit_price_cents=1000)],
            coupon_code="SAVE10",
            channel="web",
        )

        self.assertEqual(breakdown.subtotal_cents, 2000)
        self.assertEqual(breakdown.discount_cents, 200)
        self.assertEqual(breakdown.tax_cents, 149)
        self.assertEqual(breakdown.total_cents, 1949)

    def test_wholesale_channel_has_no_tax(self) -> None:
        breakdown = price_order(
            [OrderLine(product_id="oat-milk", quantity=1, unit_price_cents=500)],
            coupon_code=None,
            channel="wholesale",
        )

        self.assertEqual(breakdown.tax_cents, 0)


if __name__ == "__main__":
    unittest.main()
