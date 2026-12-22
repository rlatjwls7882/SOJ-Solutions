import unittest
from unittest.mock import patch

import update_README as index


class PaginationTests(unittest.TestCase):
    def test_cursor_and_legacy_pages(self):
        for first, last, key, value in [
            ({"hasMore": True, "nextCursor": 100}, {"hasMore": False}, "after", 100),
            ({"totalPages": 2}, {"totalPages": 2}, "page", 1),
        ]:
            pages = [dict(first, problems=[{"id": 100}]), dict(last, problems=[{"id": 175}])]
            with patch.object(index, "request_json", side_effect=pages) as request:
                self.assertEqual([p["id"] for p in index.fetch_problems()], [100, 175])
                self.assertEqual(request.call_args.args[1][key], value)

    def test_repeated_or_missing_cursor_stops_generation(self):
        first = {"problems": [{"id": 1}], "hasMore": True, "nextCursor": 1}
        for last in (first, {"problems": [{"id": 2}], "hasMore": True}, {}):
            with patch.object(index, "request_json", side_effect=[first, last]):
                with self.assertRaises(index.SojApiError):
                    index.fetch_problems()

    def test_root_submissions_and_src_are_both_listed(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            src.mkdir()
            (root / "175.cpp").touch()
            (root / "README.md").touch()
            (src / "1.py").touch()
            with patch.object(index, "SOLUTION_ROOT", src):
                self.assertEqual(index.scan_solutions(),
                                 {1: {".py": src / "1.py"}, 175: {".cpp": root / "175.cpp"}})
                (src / "175.cpp").touch()
                with self.assertRaisesRegex(RuntimeError, "Duplicate"):
                    index.scan_solutions()
