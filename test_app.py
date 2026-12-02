import unittest

from app import health


class HealthTests(unittest.TestCase):
    def test_health_returns_ok(self):
        self.assertEqual(health(), {"status": "OK"})


if __name__ == "__main__":
    unittest.main()