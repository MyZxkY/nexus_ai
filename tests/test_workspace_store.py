import os
import tempfile
import unittest

from nexus_core import WorkspaceStore


class WorkspaceStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = WorkspaceStore(path=os.path.join(self.temp_dir.name, "workspace.db"))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_conversation_round_trip_and_auto_title(self):
        chat_id = self.store.create_conversation()
        messages = [
            {"role": "user", "content": "Bantu buat aplikasi"},
            {"role": "assistant", "content": "Tentu.", "model": "demo:free"},
        ]
        self.assertTrue(self.store.save_conversation(chat_id, messages))
        saved = self.store.get_conversation(chat_id)
        self.assertEqual(saved["messages"], messages)
        self.assertEqual(saved["title"], "Bantu buat aplikasi")

    def test_search_and_delete_conversation(self):
        chat_id = self.store.create_conversation()
        self.store.save_conversation(chat_id, [{"role": "user", "content": "bahas database nexus"}])
        self.assertEqual(len(self.store.search_conversations("database")), 1)
        self.assertTrue(self.store.delete_conversation(chat_id))
        self.assertIsNone(self.store.get_conversation(chat_id))

    def test_memory_lifecycle_and_stats(self):
        memory_id = self.store.add("Preferensi bahasa Indonesia")
        self.assertEqual(self.store.list()[0]["content"], "Preferensi bahasa Indonesia")
        self.assertIn("Preferensi bahasa Indonesia", self.store.context())
        self.assertEqual(self.store.stats()["memories"], 1)
        self.assertTrue(self.store.delete(memory_id))
        self.assertEqual(self.store.stats()["memories"], 0)


if __name__ == "__main__":
    unittest.main()
