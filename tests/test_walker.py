import os
import tempfile
import unittest

from contextpack.walker import walk


class TestWalker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def _write(self, rel, data, binary=False):
        fp = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        mode = "wb" if binary else "w"
        with open(fp, mode) as fh:
            fh.write(data)

    def test_respects_contextpackignore(self):
        self._write("keep.py", "print('hi')\n")
        self._write("secret_notes.md", "ignore me\n")
        self._write(".contextpackignore", "secret_notes.md\n")
        paths = {e.path for e in walk(self.tmp)}
        self.assertIn("keep.py", paths)
        self.assertNotIn("secret_notes.md", paths)

    def test_skips_binary_files(self):
        self._write("app.py", "x = 1\n")
        self._write("blob.bin", b"\x00\x01\x02binary\x00", binary=True)
        paths = {e.path for e in walk(self.tmp)}
        self.assertIn("app.py", paths)
        self.assertNotIn("blob.bin", paths)

    def test_prunes_default_ignore_dirs(self):
        self._write("src/main.py", "x = 1\n")
        self._write("node_modules/dep/index.js", "module.exports = 1\n")
        paths = {e.path for e in walk(self.tmp)}
        self.assertIn("src/main.py", paths)
        self.assertFalse(any(p.startswith("node_modules/") for p in paths))


if __name__ == "__main__":
    unittest.main()
