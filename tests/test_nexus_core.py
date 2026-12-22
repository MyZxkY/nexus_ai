import tempfile
import unittest
from pathlib import Path

from nexus_core import MemoryStore, WorkspaceStore, safe_calculate


class CalculatorTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(safe_calculate("2 + 3 * 4"), 14)

    def test_math_functions(self):
        self.assertEqual(safe_calculate("sqrt(81)"), 9)
        self.assertAlmostEqual(safe_calculate("sin(pi / 2)"), 1)

    def test_rejects_code_execution(self):
        with self.assertRaises(ValueError):
            safe_calculate("__import__('os').system('echo unsafe')")

    def test_rejects_large_exponents(self):
        with self.assertRaises(ValueError):
            safe_calculate("2 ** 100")


class MemoryStoreTests(unittest.TestCase):
    def test_add_list_delete(self):
        with tempfile.TemporaryDirectory() as folder:
            store = MemoryStore(str(Path(folder) / "memory.db"))
            memory_id = store.add("Prefer jawaban singkat")
            self.assertEqual(store.list()[0]["content"], "Prefer jawaban singkat")
            self.assertTrue(store.delete(memory_id))
            self.assertEqual(store.list(), [])


    def test_workspace_persists_conversations(self):
        with tempfile.TemporaryDirectory() as folder:
            store = WorkspaceStore(str(Path(folder) / "workspace.db"))
            chat_id = store.create_conversation()
            store.save_conversation(chat_id, [
                {"role": "user", "content": "Halo NEXUS"},
                {"role": "assistant", "content": "Halo juga", "model": "free-model"},
            ])
            loaded = store.get_conversation(chat_id)
            self.assertEqual(loaded["messages"][0]["content"], "Halo NEXUS")
            self.assertEqual(loaded["messages"][1]["model"], "free-model")
            self.assertTrue(store.delete_conversation(chat_id))
            self.assertIsNone(store.get_conversation(chat_id))


if __name__ == "__main__":
    unittest.main()
