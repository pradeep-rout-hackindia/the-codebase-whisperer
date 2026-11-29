import unittest

from redact import MARK, redact

# Built from pieces so that secret scanners do not flag this test file.
OPENAI = "sk-" + "proj-" + "a1B2" * 8
GITHUB = "github_" + "pat_" + "a1B2" * 8
AWS = "AKIA" + "ABCDEFGH12345678"


class RedactTests(unittest.TestCase):
    def assert_hidden(self, text, secret, path="file.py"):
        clean, count = redact(text, path)
        self.assertNotIn(secret, clean)
        self.assertGreaterEqual(count, 1)
        self.assertEqual(clean.count("\n"), text.count("\n"))

    def test_known_token_formats(self):
        for secret in (OPENAI, GITHUB, AWS):
            self.assert_hidden(f"x = call('{secret}')\n", secret)

    def test_assignments_and_config(self):
        self.assert_hidden('password = "hunter2hunter"\n', "hunter2hunter")
        self.assert_hidden('{"client_secret": "abc123abc123"}', "abc123abc123", "a.json")
        self.assert_hidden("spring.datasource.password=petpass99\n", "petpass99",
                           "application.properties")
        self.assert_hidden("  POSTGRES_PASSWORD: petpass99\n", "petpass99", "compose.yml")
        self.assert_hidden("    - MYSQL_PASSWORD=petpass99\n", "petpass99",
                           "docker-compose.yml")
        self.assert_hidden("<db.password>petpass99</db.password>", "petpass99", "a.xml")
        self.assert_hidden("url=postgres://app:petpass99@db:5432/x", "petpass99")

    def test_private_key_keeps_line_numbers(self):
        key = ("a\n-----BEGIN " + "PRIVATE KEY-----\nMIIEabc\n-----END "
               "PRIVATE KEY-----\nb\n")
        self.assert_hidden(key, "MIIEabc")

    def test_ordinary_code_is_untouched(self):
        for text, path in (("token = get_token()\n", "a.py"),
                           ("password: ${DB_PASSWORD}\n", "a.yml"),
                           ("  id-token: write\n", "ci.yml"),
                           ("password:\n  minimum: 8\n", "a.yml"),
                           ("def check(password: str):\n", "a.py")):
            self.assertEqual(redact(text, path), (text, 0))
        self.assertNotIn(MARK, redact("hello", "a.txt")[0])
