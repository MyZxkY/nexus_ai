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

    def test_login_throttle_persists_across_sessions_and_resets(self):
        username = "nexus_user"
        for attempt in range(5):
            self.auth.record_login_failure(username, now=1000 + attempt)
        allowed, retry = self.auth.login_status(username, now=1005)
        self.assertFalse(allowed)
        self.assertGreater(retry, 0)
        allowed, retry = self.auth.login_status(username, now=1305)
        self.assertTrue(allowed)
        self.assertEqual(retry, 0)
        self.auth.clear_login_failures(username)
        self.assertTrue(self.auth.login_status(username, now=1305)[0])

    def test_login_throttle_is_scoped_to_client(self):
        for attempt in range(5):
            self.auth.record_login_failure("target_user", now=2000 + attempt, client_key="client-a")
        self.assertFalse(self.auth.login_status("target_user", now=2006, client_key="client-a")[0])
        self.assertTrue(self.auth.login_status("target_user", now=2006, client_key="client-b")[0])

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
