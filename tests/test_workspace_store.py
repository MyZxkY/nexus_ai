import os
import tempfile
import unittest
from unittest.mock import patch

from nexus_core import WorkspaceStore, rank_knowledge_chunks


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

    def test_pin_conversation_and_prioritize_in_history(self):
        older = self.store.create_conversation("Chat lama")
        newer = self.store.create_conversation("Chat baru")
        self.assertFalse(self.store.get_conversation(older)["is_pinned"])
        self.assertTrue(self.store.toggle_conversation_pin(older, True))
        self.assertTrue(self.store.get_conversation(older)["is_pinned"])
        self.assertEqual([item["id"] for item in self.store.list_conversations()], [older, newer])
        self.assertEqual([item["id"] for item in self.store.search_conversations("Chat")], [older, newer])
        self.assertFalse(self.store.toggle_conversation_pin(older, False))
        self.assertEqual([item["id"] for item in self.store.list_conversations()], [newer, older])
        self.assertIsNone(self.store.toggle_conversation_pin(99999, True))

    def test_message_feedback_create_update_and_summary(self):
        chat_id = self.store.create_conversation("Feedback")
        self.store.save_conversation(chat_id, [
            {"role": "user", "content": "Hai"},
            {"role": "assistant", "content": "Halo!"},
            {"role": "assistant", "content": "Jawaban kedua"},
        ])
        self.assertTrue(self.store.rate_message(chat_id, 1, 1))
        self.assertTrue(self.store.rate_message(chat_id, 2, -1))
        self.assertEqual(self.store.get_message_feedback(chat_id), {1: 1, 2: -1})
        self.assertTrue(self.store.rate_message(chat_id, 2, 1))
        self.assertEqual(self.store.get_message_feedback(chat_id), {1: 1, 2: 1})
        self.assertEqual(self.store.feedback_summary(), {"total": 2, "positive": 2, "negative": 0})
        self.assertFalse(self.store.rate_message(99999, 0, 1))
        with self.assertRaises(ValueError):
            self.store.rate_message(chat_id, -1, 1)
        with self.assertRaises(ValueError):
            self.store.rate_message(chat_id, 1, 0)
        with self.assertRaises(ValueError):
            self.store.rate_message(chat_id, 0, 1)
        with self.assertRaises(ValueError):
            self.store.rate_message(chat_id, 99, 1)

    def test_message_feedback_removed_with_conversation(self):
        chat_id = self.store.create_conversation("Delete feedback")
        self.store.save_conversation(chat_id, [
            {"role": "user", "content": "Hai"},
            {"role": "assistant", "content": "Halo!"},
        ])
        self.assertTrue(self.store.rate_message(chat_id, 1, -1))
        self.assertTrue(self.store.delete_conversation(chat_id))
        self.assertEqual(self.store.get_message_feedback(chat_id), {})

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

    def test_response_preferences_are_persisted_and_sanitized(self):
        self.store.save_preferences({"response_style": "Tutor", "response_detail": "Mendalam"})
        reopened = WorkspaceStore(path=self.store.path)
        preferences = reopened.get_preferences()
        self.assertEqual(preferences["response_style"], "Tutor")
        self.assertEqual(preferences["response_detail"], "Mendalam")
        reopened.save_preferences({"response_style": "unknown", "response_detail": "extreme"})
        sanitized = reopened.get_preferences()
        self.assertEqual(sanitized["response_style"], "Natural")
        self.assertEqual(sanitized["response_detail"], "Seimbang")

    def test_custom_instructions_persist_and_are_limited(self):
        self.store.save_preferences({"custom_instructions": "  jawab dalam bahasa Indonesia  "})
        reopened = WorkspaceStore(path=self.store.path)
        self.assertEqual(reopened.get_preferences()["custom_instructions"], "jawab dalam bahasa Indonesia")
        reopened.save_preferences({"custom_instructions": "x" * 1500})
        self.assertEqual(len(reopened.get_preferences()["custom_instructions"]), 1200)
        reopened.save_preferences({"custom_instructions": None})
        self.assertEqual(reopened.get_preferences()["custom_instructions"], "")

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

    def test_knowledge_retrieval_ranks_relevant_chunks(self):
        documents = [
            {"name": "database.md", "chunks": [
                "PostgreSQL database indexing improves query performance.",
                "A recipe for chocolate cake uses flour and cocoa.",
                "Database backups should be tested and encrypted.",
            ]},
            {"name": "guide.md", "chunks": [
                "SQLite database storage supports local workspace persistence."
            ]},
        ]
        ranked = rank_knowledge_chunks("database indexing performance", documents)
        self.assertGreaterEqual(len(ranked), 2)
        self.assertEqual(ranked[0][3], "PostgreSQL database indexing improves query performance.")
        self.assertNotIn("A recipe for chocolate cake uses flour and cocoa.", [item[3] for item in ranked])

    def test_knowledge_retrieval_uses_python_fallback_without_rust(self):
        original_import = __import__

        def without_native(name, *args, **kwargs):
            if name == "_nexus_engine":
                raise ImportError("native extension intentionally unavailable")
            return original_import(name, *args, **kwargs)

        documents = [{"name": "guide.md", "chunks": [
            "SQLite database persistence and workspace backup.",
            "A recipe for chocolate cake.",
        ]}]
        with patch("builtins.__import__", side_effect=without_native):
            ranked = rank_knowledge_chunks("SQLite database persistence", documents)
        self.assertTrue(ranked)
        self.assertIn("SQLite database persistence", ranked[0][3])

    def test_knowledge_retrieval_ignores_stopword_only_queries(self):
        documents = [{"name": "notes.txt", "chunks": ["NEXUS workspace database"]}]
        self.assertEqual(rank_knowledge_chunks("yang dan untuk", documents), [])

    def test_sqlite_uses_wal_and_busy_timeout(self):
        with self.store._connect() as connection:
            journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
            busy_timeout = connection.execute("PRAGMA busy_timeout").fetchone()[0]
            foreign_keys = connection.execute("PRAGMA foreign_keys").fetchone()[0]
        self.assertEqual(str(journal_mode).lower(), "wal")
        self.assertEqual(busy_timeout, 15000)
        self.assertEqual(foreign_keys, 1)

    def test_memory_lifecycle_and_stats(self):
        memory_id = self.store.add("Preferensi bahasa Indonesia")
        self.assertEqual(self.store.list()[0]["content"], "Preferensi bahasa Indonesia")
        self.assertIn("Preferensi bahasa Indonesia", self.store.context())
        self.assertEqual(self.store.stats()["memories"], 1)
        self.assertTrue(self.store.delete(memory_id))
        self.assertEqual(self.store.stats()["memories"], 0)


if __name__ == "__main__":
    unittest.main()
