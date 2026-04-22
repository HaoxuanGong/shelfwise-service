from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Any

from .models import utc_now_iso


DEFAULT_STATE: dict[str, Any] = {
    "schema_version": 2,
    "products": {
        "coffee-beans": {
            "id": "coffee-beans",
            "name": "Coffee beans",
            "category": "drinks",
            "price_cents": 1299,
            "stock": 12,
            "tags": ["caffeinated", "pantry"],
            "discontinued": False,
            "metadata": {"supplier": "north"},
        },
        "oat-milk": {
            "id": "oat-milk",
            "name": "Oat milk",
            "category": "drinks",
            "price_cents": 499,
            "stock": 8,
            "tags": ["vegan", "cold"],
            "discontinued": False,
            "metadata": {"supplier": "west"},
        },
        "paper-cups": {
            "id": "paper-cups",
            "name": "Paper cups",
            "category": "supplies",
            "price_cents": 799,
            "stock": 0,
            "tags": ["kitchen"],
            "discontinued": True,
            "metadata": {"supplier": "legacy"},
        },
    },
    "orders": {},
    "audit_log": [],
}


class JsonStore:
    """Small JSON document store for development and low-volume deployments."""

    def __init__(self, path: Path | str | None = None, initial_state: dict[str, Any] | None = None):
        self.path = Path(path) if path is not None else None
        self._state = deepcopy(initial_state) if initial_state is not None else None

    @classmethod
    def in_memory(cls) -> "JsonStore":
        return cls(initial_state=DEFAULT_STATE)

    def load(self) -> dict[str, Any]:
        if self._state is not None:
            return deepcopy(self._state)

        if self.path is None:
            self._state = deepcopy(DEFAULT_STATE)
            return deepcopy(self._state)

        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._state = deepcopy(DEFAULT_STATE)
            self.save(self._state)
            return deepcopy(self._state)

        with self.path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def save(self, state: dict[str, Any]) -> None:
        state = deepcopy(state)

        if self.path is None:
            self._state = state
            return

        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=f".{self.path.name}.", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(state, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(temp_name, self.path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def append_audit(self, actor_id: str, action: str, subject_id: str, details: dict[str, Any]) -> None:
        state = self.load()
        state.setdefault("audit_log", []).append(
            {
                "at": utc_now_iso(),
                "actor_id": actor_id,
                "action": action,
                "subject_id": subject_id,
                "details": deepcopy(details),
            }
        )
        self.save(state)
