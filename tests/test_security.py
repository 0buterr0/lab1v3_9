import unittest

from src.core.security import hash_password, verify_password


class SecurityTests(unittest.TestCase):
    def test_hash_is_not_plaintext(self) -> None:
        h = hash_password("hunter2")
        self.assertNotIn("hunter2", h)
        self.assertIn("$", h)

    def test_verify_password_correct(self) -> None:
        h = hash_password("correct horse battery staple")
        self.assertTrue(verify_password("correct horse battery staple", h))

    def test_verify_password_wrong(self) -> None:
        h = hash_password("p@ss")
        self.assertFalse(verify_password("p@SS", h))
        self.assertFalse(verify_password("", h))

    def test_two_hashes_differ_due_to_salt(self) -> None:
        self.assertNotEqual(hash_password("same"), hash_password("same"))

    def test_verify_handles_malformed_stored_value(self) -> None:
        self.assertFalse(verify_password("anything", "not-a-valid-hash"))
