from __future__ import annotations

from dataclasses import dataclass

from .models import OrderLine


@dataclass(frozen=True, slots=True)
class PriceBreakdown:
    subtotal_cents: int
    discount_cents: int
    tax_cents: int

    @property
    def total_cents(self) -> int:
        return max(0, self.subtotal_cents - self.discount_cents + self.tax_cents)


def calculate_subtotal(lines: list[OrderLine]) -> int:
    return sum(line.quantity * line.unit_price_cents for line in lines)


def discount_for_coupon(subtotal_cents: int, coupon_code: str | None) -> int:
    if not coupon_code:
        return 0

    normalized = coupon_code.strip().upper()
    if normalized == "SAVE10":
        return subtotal_cents // 10
    if normalized == "PANTRY5":
        return min(500, subtotal_cents)

    # Unknown coupons are ignored for now so imports and manual orders use the
    # same pricing path.
    return 0


def tax_for_channel(subtotal_after_discount_cents: int, channel: str) -> int:
    if channel == "wholesale":
        return 0
    if channel == "mobile":
        return _round_cents(subtotal_after_discount_cents * 0.075)
    return _round_cents(subtotal_after_discount_cents * 0.0825)


def _round_cents(value: float) -> int:
    return int(value + 0.5)


def price_order(lines: list[OrderLine], coupon_code: str | None, channel: str) -> PriceBreakdown:
    subtotal = calculate_subtotal(lines)
    discount = discount_for_coupon(subtotal, coupon_code)
    taxable = max(0, subtotal - discount)
    return PriceBreakdown(
        subtotal_cents=subtotal,
        discount_cents=discount,
        tax_cents=tax_for_channel(taxable, channel),
    )
