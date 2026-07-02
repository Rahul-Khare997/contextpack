import unittest

from contextpack.redact import redact


class TestRedact(unittest.TestCase):
    def test_openai_and_aws_and_assignment(self):
        text = (
            "openai = 'sk-abcdEFGH1234567890ijklmnopqrstuvWX'\n"
            "aws = AKIAIOSFODNN7EXAMPLE\n"
            "API_KEY=supersecretvalue123\n"
        )
        result = redact(text)
        self.assertGreaterEqual(result.count, 3)
        self.assertIn("«REDACTED", result.text)
        self.assertNotIn("sk-abcdEFGH1234567890ijklmnopqrstuvWX", result.text)
        self.assertNotIn("AKIAIOSFODNN7EXAMPLE", result.text)
        self.assertNotIn("supersecretvalue123", result.text)

    def test_preserves_surrounding_context(self):
        result = redact("API_KEY=supersecretvalue123")
        self.assertTrue(result.text.startswith("API_KEY="))

    def test_clean_text_untouched(self):
        clean = "def add(a, b):\n    return a + b\n"
        result = redact(clean)
        self.assertEqual(result.count, 0)
        self.assertEqual(result.text, clean)


if __name__ == "__main__":
    unittest.main()
