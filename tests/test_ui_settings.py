import unittest

from src.ui_settings import selected_top_k, top_k_options


class UiSettingsTest(unittest.TestCase):
    def test_top_k_options_include_saved_custom_value(self):
        self.assertEqual(top_k_options(7), [3, 5, 7, 8])

    def test_top_k_options_keep_default_order_when_saved_value_exists(self):
        self.assertEqual(top_k_options(5), [3, 5, 8])

    def test_selected_top_k_falls_back_when_saved_value_is_invalid(self):
        self.assertEqual(selected_top_k("bad", default=5), 5)


if __name__ == "__main__":
    unittest.main()
