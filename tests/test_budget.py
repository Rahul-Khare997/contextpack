import unittest

from contextpack.budget import apply_budget
from contextpack.walker import FileEntry


def _entry(path, tokens):
    return FileEntry(path=path, abspath=path, size=tokens * 4, text="x" * (tokens * 4), tokens=tokens)


class TestBudget(unittest.TestCase):
    def test_drops_to_fit_and_reports(self):
        entries = [
            _entry("README.md", 100),
            _entry("src/main.py", 100),
            _entry("tests/test_big.py", 100),
        ]
        kept, dropped = apply_budget(entries, max_tokens=210)
        kept_tokens = sum(e.tokens for e in kept)
        self.assertLessEqual(kept_tokens, 210)
        self.assertEqual(len(dropped), 1)
        # README and source outrank the test file, so the test is dropped.
        self.assertEqual(dropped[0].path, "tests/test_big.py")

    def test_none_budget_keeps_all(self):
        entries = [_entry("a.py", 5000), _entry("b.py", 5000)]
        kept, dropped = apply_budget(entries, max_tokens=None)
        self.assertEqual(len(kept), 2)
        self.assertEqual(dropped, [])

    def test_readme_prioritized_over_source(self):
        entries = [_entry("z_source.py", 100), _entry("README.md", 100)]
        kept, dropped = apply_budget(entries, max_tokens=100)
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0].path, "README.md")


if __name__ == "__main__":
    unittest.main()
