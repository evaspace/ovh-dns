import hashlib
import tempfile
import unittest

from ovh_dns import load_env, signature


class Tests(unittest.TestCase):
    def test_signature_matches_ovh_formula(self):
        raw = "AS+CK+GET+https://eu.api.ovh.com/1.0/me++1700000000"
        expected = "$1$" + hashlib.sha1(raw.encode()).hexdigest()
        self.assertEqual(signature("AS", "CK", "GET", "https://eu.api.ovh.com/1.0/me", "", 1700000000), expected)

    def test_load_env(self):
        with tempfile.NamedTemporaryFile("w", suffix=".env") as f:
            f.write("# c\nOVH_APPLICATION_KEY='abc'\nOTHER=x=y\n\n")
            f.flush()
            self.assertEqual(load_env(f.name), {"OVH_APPLICATION_KEY": "abc", "OTHER": "x=y"})


if __name__ == "__main__":
    unittest.main()
