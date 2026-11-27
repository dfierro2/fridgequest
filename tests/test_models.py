"""
Unit tests for fridgequest.models (Ingredient and Fridge).

Covers creation, validation, serialisation round-trips, and all
CRUD + query methods on the Fridge class.
"""

import unittest

from fridgequest.models import Ingredient, Fridge, VALID_STATUSES


class TestIngredient(unittest.TestCase):
    """Tests for the Ingredient data class."""

    def test_name_is_lowercased_and_stripped(self):
        """Names are normalised so 'Spinach' == 'spinach'."""
        ing = Ingredient("  Spinach  ", "fresh")
        self.assertEqual(ing.name, "spinach")

    def test_default_status_is_fresh(self):
        """Omitting the status argument defaults to 'fresh'."""
        ing = Ingredient("eggs")
        self.assertEqual(ing.status, "fresh")

    def test_invalid_status_raises(self):
        """A status not in VALID_STATUSES must raise ValueError."""
        with self.assertRaises(ValueError):
            Ingredient("eggs", "rotten")

    def test_to_dict(self):
        """to_dict produces a JSON-ready dictionary."""
        ing = Ingredient("eggs", "urgent")
        self.assertEqual(ing.to_dict(), {"name": "eggs", "status": "urgent"})

    def test_from_dict(self):
        """from_dict reconstructs an identical Ingredient."""
        data = {"name": "milk", "status": "soon"}
        ing = Ingredient.from_dict(data)
        self.assertEqual(ing.name, "milk")
        self.assertEqual(ing.status, "soon")

    def test_equality_by_name(self):
        """Two ingredients with the same name are equal regardless of status."""
        a = Ingredient("eggs", "fresh")
        b = Ingredient("eggs", "urgent")
        self.assertEqual(a, b)

    def test_inequality(self):
        """Ingredients with different names are not equal."""
        a = Ingredient("eggs")
        b = Ingredient("milk")
        self.assertNotEqual(a, b)

    def test_hash_consistency(self):
        """Equal ingredients produce the same hash (usable in sets/dicts)."""
        a = Ingredient("eggs", "fresh")
        b = Ingredient("eggs", "urgent")
        self.assertEqual(hash(a), hash(b))

    def test_str(self):
        """__str__ returns a human-readable representation."""
        ing = Ingredient("milk", "soon")
        self.assertEqual(str(ing), "milk (soon)")

    def test_property_validates_status(self):
        """Setting an invalid status via the property raises ValueError."""
        ing = Ingredient("eggs")
        with self.assertRaises(ValueError):
            ing.status = "expired"

    def test_property_allows_valid_change(self):
        """Setting a valid status via the property works."""
        ing = Ingredient("eggs", "fresh")
        ing.status = "urgent"
        self.assertEqual(ing.status, "urgent")

    def test_is_valid_status_static(self):
        """The static method checks whether a status string is allowed."""
        self.assertTrue(Ingredient.is_valid_status("fresh"))
        self.assertFalse(Ingredient.is_valid_status("rotten"))


class TestFridge(unittest.TestCase):
    """Tests for the Fridge collection class."""

    def setUp(self):
        """Create a fridge with three items at different urgency levels."""
        self.fridge = Fridge()
        self.fridge.add(Ingredient("spinach", "urgent"))
        self.fridge.add(Ingredient("eggs", "fresh"))
        self.fridge.add(Ingredient("milk", "soon"))

    # ── Add / Remove ─────────────────────────────────────────────────

    def test_add_and_len(self):
        self.assertEqual(len(self.fridge), 3)

    def test_add_duplicate_returns_false(self):
        """Adding an ingredient whose name already exists is rejected."""
        result = self.fridge.add(Ingredient("spinach", "fresh"))
        self.assertFalse(result)
        self.assertEqual(len(self.fridge), 3)

    def test_remove_existing(self):
        self.assertTrue(self.fridge.remove("eggs"))
        self.assertEqual(len(self.fridge), 2)

    def test_remove_nonexistent(self):
        self.assertFalse(self.fridge.remove("butter"))

    # ── Change status ────────────────────────────────────────────────

    def test_change_status_success(self):
        self.assertTrue(self.fridge.change_status("eggs", "urgent"))
        ing = [i for i in self.fridge.ingredients if i.name == "eggs"][0]
        self.assertEqual(ing.status, "urgent")

    def test_change_status_invalid(self):
        with self.assertRaises(ValueError):
            self.fridge.change_status("eggs", "expired")

    def test_change_status_not_found(self):
        self.assertFalse(self.fridge.change_status("butter", "fresh"))

    # ── Query helpers ────────────────────────────────────────────────

    def test_get_by_status_single(self):
        urgent = self.fridge.get_by_status("urgent")
        self.assertEqual(len(urgent), 1)
        self.assertEqual(urgent[0].name, "spinach")

    def test_get_by_status_multiple(self):
        """Passing several statuses returns the union."""
        result = self.fridge.get_by_status("urgent", "soon")
        names = {i.name for i in result}
        self.assertEqual(names, {"spinach", "milk"})

    def test_get_names(self):
        self.assertEqual(self.fridge.get_names(), {"spinach", "eggs", "milk"})

    def test_get_most_urgent_returns_urgent(self):
        most = self.fridge.get_most_urgent()
        self.assertIsNotNone(most)
        self.assertEqual(most.name, "spinach")
        self.assertEqual(most.status, "urgent")

    def test_get_most_urgent_empty_fridge(self):
        empty = Fridge()
        self.assertIsNone(empty.get_most_urgent())

    # ── Serialisation round-trip ─────────────────────────────────────

    def test_roundtrip(self):
        """to_list → from_list produces an equivalent fridge."""
        data = self.fridge.to_list()
        rebuilt = Fridge.from_list(data)
        self.assertEqual(len(rebuilt), 3)
        self.assertEqual(rebuilt.get_names(), {"spinach", "eggs", "milk"})

    def test_str(self):
        """__str__ returns a readable summary of the fridge contents."""
        text = str(self.fridge)
        self.assertIn("3 item(s)", text)
        self.assertIn("urgent", text)

    def test_status_counts(self):
        """status_counts returns a dict with counts per status."""
        counts = self.fridge.status_counts()
        self.assertEqual(counts["urgent"], 1)
        self.assertEqual(counts["soon"], 1)
        self.assertEqual(counts["fresh"], 1)


if __name__ == "__main__":
    unittest.main()
