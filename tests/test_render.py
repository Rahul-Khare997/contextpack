import unittest

from contextpack.render import build_tree, render
from contextpack.walker import FileEntry


def _entry(path, text):
    return FileEntry(path=path, abspath=path, size=len(text), text=text,
                     tokens=max(1, len(text) // 4))


class TestRender(unittest.TestCase):
    def test_tree_nests_directories(self):
        tree = build_tree(["src/a.py", "src/sub/b.py", "README.md"])
        self.assertIn("README.md", tree)
        self.assertIn("src/", tree)
        self.assertIn("b.py", tree)

    def test_markdown_has_tree_and_fenced_blocks(self):
        entries = [_entry("src/main.py", "print('hi')"), _entry("README.md", "# Title")]
        out = render(
            entries, "md", root_name="demo", total_tokens=10, redactions=0,
            dropped_paths=[], dropped_tokens=0, estimator="heuristic",
        )
        self.assertIn("## File tree", out)
        self.assertIn("```python", out)
        self.assertIn("### `src/main.py`", out)

    def test_dropped_files_are_reported(self):
        out = render(
            [_entry("README.md", "# hi")], "md", root_name="demo",
            total_tokens=1, redactions=0, dropped_paths=["big.py"],
            dropped_tokens=999, estimator="heuristic",
        )
        self.assertIn("Dropped 1 file", out)
        self.assertIn("big.py", out)

    def test_xml_format(self):
        out = render(
            [_entry("a.py", "x=1")], "xml", root_name="demo", total_tokens=1,
            redactions=0, dropped_paths=[], dropped_tokens=0, estimator="heuristic",
        )
        self.assertIn("<file path=\"a.py\"", out)
        self.assertIn("</context>", out)


if __name__ == "__main__":
    unittest.main()
