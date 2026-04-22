from __future__ import annotations

from copy import deepcopy
from typing import Any

CURRENT_SCHEMA_VERSION = 2


class MigrationError(ValueError):
    pass


def migrate_state(state: dict[str, Any]) -> dict[str, Any]:
    migrated = deepcopy(state)
    version = int(migrated.get("schema_version", 1))
    if version > CURRENT_SCHEMA_VERSION:
        raise MigrationError(f"cannot read future schema version {version}")
    if version == 1:
        migrated = _migrate_v1_to_v2(migrated)
        version = 2
    migrated["schema_version"] = version
    return migrated


def _migrate_v1_to_v2(state: dict[str, Any]) -> dict[str, Any]:
    products = {}
    for raw in state.get("products", []):
        product_id = raw["id"]
        products[product_id] = {
            "id": product_id,
            "name": raw["name"],
            "category": raw.get("category", "uncategorized"),
            "price_cents": raw["price_cents"],
            "stock": raw.get("stock", 0),
            "tags": raw.get("tags", []),
            "discontinued": not raw.get("is_active", True),
            "metadata": raw.get("metadata", {}),
        }
    state["products"] = products
    state.setdefault("orders", {})
    state.setdefault("audit_log", [])
    state["schema_version"] = 2
    return state
