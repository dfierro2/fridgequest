# Tests for the shopping list, the link and the QR picture

import os
import tempfile
import unittest

from fridgequest.qr_export import shopping_list_text, create_shopping_qr, shopping_list_link


class TestShoppingListText(unittest.TestCase):
    """Tests for the text of the shopping list."""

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
    """Tests for the QR code picture."""

    def setUp(self):
        """Runs before every test: uses a temporary file, not the real data folder."""
        self.temp_path = os.path.join(tempfile.gettempdir(), "test_qr.png")

    def tearDown(self):
        """Runs after every test: deletes the temporary file."""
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
        """The link opens the app and has the sorted items in it."""
        link = shopping_list_link(["pasta", "cream"], base_url="http://192.168.1.20:8501")
        self.assertEqual(link, "http://192.168.1.20:8501/?list=cream%2Cpasta")

    def test_spaces_are_encoded(self):
        """Spaces in ingredient names must be encoded for the link."""
        link = shopping_list_link(["soy sauce"], base_url="http://x")
        self.assertIn("soy%20sauce", link)


if __name__ == "__main__":
    unittest.main()
