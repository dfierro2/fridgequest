"""
Unit tests for fridgequest.qr_export (shopping list text and QR image).
"""

import os
import tempfile
import unittest

from fridgequest.qr_export import shopping_list_text, create_shopping_qr, shopping_list_link


class TestShoppingListText(unittest.TestCase):
    """Tests for the plain-text shopping list formatter."""

    def test_formats_sorted_items(self):
        """Items should be sorted alphabetically, each on its own line."""
        result = shopping_list_text(["pasta", "cream", "butter"])
        self.assertIn("Shopping list", result)
        self.assertIn("- butter", result)
        self.assertIn("- cream", result)
        self.assertIn("- pasta", result)
        # Check that butter comes before pasta (sorted)
        self.assertTrue(result.index("- butter") < result.index("- pasta"))

    def test_empty_list(self):
        """An empty list should still have the header."""
        result = shopping_list_text([])
        self.assertIn("Shopping list", result)


class TestCreateShoppingQR(unittest.TestCase):
    """Tests for the QR code image generator."""

    def setUp(self):
        # Use a temporary file so we don't write to the real data/ folder
        self.temp_path = os.path.join(tempfile.gettempdir(), "test_qr.png")

    def tearDown(self):
        # Clean up the file after the test
        if os.path.exists(self.temp_path):
            os.remove(self.temp_path)

    def test_creates_png_file(self):
        """create_shopping_qr should save a file and return the path."""
        result = create_shopping_qr(["pasta", "cream"], path=self.temp_path)
        self.assertTrue(os.path.exists(self.temp_path))
        self.assertEqual(result, self.temp_path)


class TestShoppingListLink(unittest.TestCase):
    """Tests for the link to the shopping list page."""

    def test_link_contains_items(self):
        """The link should point to the app and carry the sorted items."""
        link = shopping_list_link(["pasta", "cream"], base_url="http://192.168.1.20:8501")
        self.assertEqual(link, "http://192.168.1.20:8501/?list=cream%2Cpasta")

    def test_spaces_are_encoded(self):
        """Spaces in ingredient names must be encoded for the link."""
        link = shopping_list_link(["soy sauce"], base_url="http://x")
        self.assertIn("soy%20sauce", link)

if __name__ == "__main__":
    unittest.main()
