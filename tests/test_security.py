import io
import unittest
import zipfile
import sys
import types
from unittest.mock import patch

from nexus_security import (
    validate_backup_payload,
    validate_backup_documents,
    validate_office_archive,
    validate_upload_size,
)


class UploadSecurityTests(unittest.TestCase):
    def test_upload_rejects_non_bytes(self):
        for value in ("text", None, 123, {}):
            with self.subTest(value=type(value).__name__):
                with self.assertRaises(ValueError):
                    validate_upload_size(value)

    def test_upload_size_limit(self):
        self.assertEqual(validate_upload_size(b"small"), b"small")
        with self.assertRaises(ValueError):
            validate_upload_size(b"x" * 11, max_bytes=10)

    def test_valid_office_zip_is_accepted(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", "<Types/>")
        self.assertTrue(validate_office_archive(stream.getvalue()))

    def test_corrupt_office_zip_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_office_archive(b"not a zip archive")

    def test_high_expansion_archive_is_rejected(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("payload.xml", "A" * (2 * 1024 * 1024))
        with self.assertRaises(ValueError):
            validate_office_archive(stream.getvalue())


class BackupSecurityTests(unittest.TestCase):
    def test_valid_backup_payload(self):
        chats, memories = validate_backup_payload({
            "format": "nexus-workspace-v1",
            "conversations": [{"title": "Chat", "messages": [
                {"role": "user", "content": "hello"},
                {"role": "assistant", "content": "hi"},
            ]}],
            "memories": [{"content": "private note"}],
        })
        self.assertEqual(len(chats), 1)
        self.assertEqual(len(memories), 1)

    def test_non_object_backup_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_backup_payload([])

    def test_malformed_message_is_rejected_before_import(self):
        with self.assertRaises(ValueError):
            validate_backup_payload({
                "format": "nexus-workspace-v1",
                "conversations": [{"messages": [{"role": "admin", "content": "x"}]}],
                "memories": [],
            })

    def test_valid_knowledge_backup_documents(self):
        documents = validate_backup_documents([
            {"name": "notes.md", "chunks": ["first chunk", "second chunk"]}
        ])
        self.assertEqual(documents[0]["name"], "notes.md")
        self.assertEqual(len(documents[0]["chunks"]), 2)

    def test_backup_document_filename_traversal_is_rejected(self):
        invalid_names = ("../private.txt", "folder\\secret.txt")
        for name in invalid_names:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    validate_backup_documents([{"name": name, "chunks": ["content"]}])

    def test_native_validator_cannot_bypass_python_path_checks(self):
        native = types.ModuleType("_nexus_engine")
        native.validate_filename_py = lambda name: True
        with patch.dict(sys.modules, {"_nexus_engine": native}):
            from nexus_security import _native_filename_is_safe
            self.assertFalse(_native_filename_is_safe("folder\\secret.txt"))
            self.assertFalse(_native_filename_is_safe("../secret.txt"))
            self.assertTrue(_native_filename_is_safe("notes.txt"))

    def test_invalid_knowledge_backup_documents_are_rejected(self):
        invalid = [
            [{"name": "", "chunks": ["x"]}],
            [{"name": "notes.md", "chunks": []}],
            [{"name": "notes.md", "chunks": ["x" * 1201]}],
            [{"name": "notes.md", "chunks": ["x"] * 81}],
            [{}] * 21,
        ]
        for documents in invalid:
            with self.subTest(documents=len(documents)):
                with self.assertRaises(ValueError):
                    validate_backup_documents(documents)

    def test_oversized_backup_collections_are_rejected(self):
        with self.assertRaises(ValueError):
            validate_backup_payload({
                "format": "nexus-workspace-v1",
                "conversations": [{}] * 101,
                "memories": [],
            })


if __name__ == "__main__":
    unittest.main()
