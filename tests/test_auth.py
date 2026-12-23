import os
import tempfile
import unittest
from unittest.mock import patch

from auth_store import AuthStore
from nexus_core import WorkspaceStore


class AuthStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.auth = AuthStore(os.path.join(self.temp_dir.name, "accounts.db"))

    def test_register_and_authenticate(self):
        user = self.auth.register("nexus_user", "very-strong-pass-123")
        self.assertEqual(user["username"], "nexus_user")
        logged_in = self.auth.authenticate("NEXUS_USER", "very-strong-pass-123")
        self.assertEqual(logged_in["id"], user["id"])
        self.assertIsNone(self.auth.authenticate("nexus_user", "wrong-password"))

    def test_duplicate_username_is_rejected_case_insensitively(self):
        self.auth.register("nexus_user", "very-strong-pass-123")
        with self.assertRaises(ValueError):
            self.auth.register("NEXUS_USER", "another-strong-pass-456")

    def test_username_and_password_validation(self):
        with self.assertRaises(ValueError):
            self.auth.register("ab", "very-strong-pass-123")
        with self.assertRaises(ValueError):
            self.auth.register("valid_user", "short")

    def test_each_account_gets_a_separate_workspace(self):
        first = self.auth.register("first_user", "very-strong-pass-123")
        second = self.auth.register("second_user", "very-strong-pass-456")
        with patch.dict(os.environ, {"NEXUS_DATA_DIR": os.path.join(self.temp_dir.name, "users")}):
            first_store = WorkspaceStore(self.auth.workspace_path(first["id"]))
            second_store = WorkspaceStore(self.auth.workspace_path(second["id"]))
            first_store.add("private first account memory")
            self.assertEqual(first_store.list()[0]["content"], "private first account memory")
            self.assertEqual(second_store.list(), [])
            self.assertNotEqual(first_store.path, second_store.path)


if __name__ == "__main__":
    unittest.main()
