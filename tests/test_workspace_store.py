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

    def test_preferences_persist_and_are_sanitized(self):
        self.store.save_preferences({
            "mode": "TEAM",
            "model_id": "provider/model-name",
            "temperature": 9,
            "web_search_enabled": True,
            "unexpected": "ignored",
        })
        reopened = WorkspaceStore(path=self.store.path)
        preferences = reopened.get_preferences()
        self.assertEqual(preferences["mode"], "TEAM")
        self.assertEqual(preferences["model_id"], "provider/model-name")
        self.assertEqual(preferences["temperature"], 1.5)
        self.assertTrue(preferences["web_search_enabled"])
        self.assertNotIn("unexpected", preferences)

    def test_knowledge_documents_persist_and_can_be_managed(self):
        doc_id = self.store.save_knowledge_document(
            "panduan-proyek.md", ["NEXUS adalah workspace AI.", "Dokumen disimpan per akun."]
        )
        saved = self.store.list_knowledge_documents()
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["id"], doc_id)
        self.assertEqual(saved[0]["chunks"], ["NEXUS adalah workspace AI.", "Dokumen disimpan per akun."])

        # Reopening the same account database keeps the Knowledge Base available.
        reopened = WorkspaceStore(path=self.store.path)
        self.assertEqual(reopened.list_knowledge_documents()[0]["name"], "panduan-proyek.md")

        updated_id = reopened.save_knowledge_document(
            "panduan-proyek.md", ["Konten versi terbaru."]
        )
        self.assertEqual(updated_id, doc_id)
        self.assertEqual(reopened.list_knowledge_documents()[0]["chunks"], ["Konten versi terbaru."])

        self.assertTrue(reopened.delete_knowledge_document(doc_id))
        self.assertEqual(reopened.list_knowledge_documents(), [])

    def test_clear_knowledge_documents(self):
        self.store.save_knowledge_document("a.txt", ["alpha"])
        self.store.save_knowledge_document("b.txt", ["beta"])
        self.store.clear_knowledge_documents()
        self.assertEqual(self.store.list_knowledge_documents(), [])

    def test_memory_lifecycle_and_stats(self):
        memory_id = self.store.add("Preferensi bahasa Indonesia")
        self.assertEqual(self.store.list()[0]["content"], "Preferensi bahasa Indonesia")
        self.assertIn("Preferensi bahasa Indonesia", self.store.context())
        self.assertEqual(self.store.stats()["memories"], 1)
        self.assertTrue(self.store.delete(memory_id))
        self.assertEqual(self.store.stats()["memories"], 0)


if __name__ == "__main__":
    unittest.main()
