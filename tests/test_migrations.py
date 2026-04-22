from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shelfwise.migrations import migrate_state


class MigrationTests(unittest.TestCase):
    def test_v1_product_list_is_keyed_by_product_id(self) -> None:
        fixture = Path(__file__).parent / "fixtures" / "state_v1.json"
        state = json.loads(fixture.read_text(encoding="utf-8"))

        migrated = migrate_state(state)

        self.assertEqual(migrated["schema_version"], 2)
        self.assertIn("granola-bars", migrated["products"])
        self.assertFalse(migrated["products"]["granola-bars"]["discontinued"])


if __name__ == "__main__":
    unittest.main()
