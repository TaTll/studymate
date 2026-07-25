import unittest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from src.ocr import collect_ocr_text, configure_ocr_cache


class OcrTest(unittest.TestCase):
    def test_collect_ocr_text_from_paddleocr_v2_result(self):
        result = [
            [
                [[[0, 0], [10, 0], [10, 10], [0, 10]], ("第一行中文", 0.98)],
                [[[0, 12], [10, 12], [10, 22], [0, 22]], ("第二行中文", 0.96)],
            ]
        ]

        self.assertEqual(collect_ocr_text(result), "第一行中文\n第二行中文")

    def test_collect_ocr_text_from_paddleocr_v3_dict_result(self):
        result = {"rec_texts": ["标题", "正文内容"]}

        self.assertEqual(collect_ocr_text(result), "标题\n正文内容")

    def test_configure_ocr_cache_redirects_paddle_writes_to_project_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir) / "ocr_cache"
            with patch.dict(os.environ, {}, clear=True):
                configure_ocr_cache(cache_dir)

                self.assertEqual(os.environ["HOME"], str(cache_dir))
                self.assertEqual(os.environ["USERPROFILE"], str(cache_dir))
                self.assertEqual(os.environ["PADDLE_HOME"], str(cache_dir / "paddle"))
                self.assertEqual(os.environ["XDG_CACHE_HOME"], str(cache_dir))


if __name__ == "__main__":
    unittest.main()
