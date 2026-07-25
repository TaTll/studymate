import unittest

from src.learning_modes import (
    DEFAULT_LEARNING_MODE,
    get_learning_mode_settings,
    infer_learning_mode,
    normalize_learning_mode,
)


class LearningModesTest(unittest.TestCase):
    def test_chunk_strategy_labels_are_not_agent_goal_labels(self):
        self.assertEqual(DEFAULT_LEARNING_MODE, "均衡检索")
        self.assertEqual(get_learning_mode_settings("重点检索")["chunk_size"], 500)
        self.assertEqual(get_learning_mode_settings("均衡检索")["chunk_size"], 800)
        self.assertEqual(get_learning_mode_settings("长文上下文")["chunk_size"], 1200)

    def test_legacy_learning_mode_values_still_map_to_same_chunk_settings(self):
        self.assertEqual(get_learning_mode_settings("考点复习")["chunk_size"], 500)
        self.assertEqual(get_learning_mode_settings("日常理解")["chunk_size"], 800)
        self.assertEqual(get_learning_mode_settings("详细解读")["chunk_size"], 1200)

    def test_infer_learning_mode_returns_chunk_strategy_label(self):
        self.assertEqual(infer_learning_mode(500, 80), "重点检索")
        self.assertEqual(infer_learning_mode(800, 120), "均衡检索")
        self.assertEqual(infer_learning_mode(1200, 180), "长文上下文")

    def test_normalize_learning_mode_converts_legacy_value_to_strategy_label(self):
        self.assertEqual(normalize_learning_mode("考点复习"), "重点检索")
        self.assertEqual(normalize_learning_mode("日常理解"), "均衡检索")
        self.assertEqual(normalize_learning_mode("详细解读"), "长文上下文")
        self.assertEqual(normalize_learning_mode("unknown"), DEFAULT_LEARNING_MODE)


if __name__ == "__main__":
    unittest.main()
