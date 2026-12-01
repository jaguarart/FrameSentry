import tempfile
import unittest
from pathlib import Path
from framesentry import inspect, has_issues, main


class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def files(self, *names):
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic")

    def test_clean(self):
        self.files("shot.0001.exr", "shot.0002.exr")
        self.assertFalse(has_issues(inspect(self.root)))

    def test_gaps_duplicates_padding(self):
        self.files("shot.0001.exr", "shot.0003.exr", "shot.3.exr", "shot.0006.exr")
        result = inspect(self.root)[0]
        self.assertEqual(result["missing_ranges"], [[2, 2], [4, 5]])
        self.assertEqual(result["missing_count"], 3)
        self.assertEqual(len(result["duplicates"]["3"]), 2)
        self.assertTrue(result["inconsistent_padding"])

    def test_expected_bounds(self):
        self.files("a2.png", "a4.png", "a7.png")
        result = inspect(self.root, start=1, end=5)[0]
        self.assertEqual(result["missing_ranges"], [[1, 1], [3, 3], [5, 5]])
        self.assertEqual(result["outside_range"], [7])

    def test_large_gap(self):
        self.files("a1.png", "a1000000000.png")
        self.assertEqual(inspect(self.root)[0]["missing_count"], 999999998)

    def test_recursion_and_zero_bytes(self):
        self.files("one/a1.png", "two/a3.png")
        (self.root / "one/a2.png").touch()
        self.assertEqual(inspect(self.root), [])
        report = inspect(self.root, recursive=True)
        self.assertEqual(len(report), 2)
        self.assertEqual(report[0]["zero_byte_files"], ["a2.png"])

    def test_digit_growth(self):
        self.files("a9.png", "a10.png")
        self.assertFalse(inspect(self.root)[0]["inconsistent_padding"])

    def test_empty(self):
        self.assertTrue(has_issues(inspect(self.root)))

    def test_invalid_bounds(self):
        self.assertEqual(main([str(self.root), "--start", "5", "--end", "1"]), 2)


if __name__ == "__main__":
    unittest.main()
