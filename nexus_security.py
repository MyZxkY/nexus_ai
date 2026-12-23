"""Security validation helpers for untrusted NEXUS uploads and backups."""
import io
import zipfile

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 2000
MAX_ARCHIVE_UNCOMPRESSED = 60 * 1024 * 1024
MAX_ARCHIVE_RATIO = 500
MAX_BACKUP_CHATS = 100
MAX_BACKUP_MESSAGES = 100
MAX_BACKUP_MEMORIES = 100


def _native_filename_is_safe(name):
    # Apply path-traversal checks in Python before the optional native fast path.
    # The native extension may be older than this policy, so it must never
    # override the cross-platform filename restrictions below.
    if not (
        isinstance(name, str)
        and bool(name.strip())
        and len(name) <= 180
        and name.strip() not in (".", "..")
        and "/" not in name
        and "\\" not in name
        and ".." not in name
        and not any(ord(char) < 32 or ord(char) == 127 for char in name)
    ):
        return False
    try:
        from _nexus_engine import validate_filename_py
        return bool(validate_filename_py(name))
    except (ImportError, OSError, RuntimeError):
        return True


def validate_upload_size(raw, max_bytes=MAX_UPLOAD_BYTES):
    if not isinstance(raw, (bytes, bytearray)):
        raise ValueError("Data upload tidak valid.")
    if len(raw) > max_bytes:
        raise ValueError("Ukuran file maksimal 5 MB.")
    return bytes(raw)


def validate_office_archive(raw):
    """Reject malformed or excessively expansive DOCX/XLSX/PPTX ZIP containers."""
    raw = validate_upload_size(raw)
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise ValueError("Arsip berisi terlalu banyak komponen.")
            total = 0
            for item in entries:
                if item.flag_bits & 0x1:
                    raise ValueError("Arsip terenkripsi tidak didukung.")
                if item.file_size < 0 or item.compress_size < 0:
                    raise ValueError("Metadata arsip tidak valid.")
                total += item.file_size
                if total > MAX_ARCHIVE_UNCOMPRESSED:
                    raise ValueError("Ukuran hasil ekstraksi arsip terlalu besar.")
                if item.file_size > 1024 * 1024 and item.file_size / max(1, item.compress_size) > MAX_ARCHIVE_RATIO:
                    raise ValueError("Rasio kompresi arsip terlalu tinggi.")
    except zipfile.BadZipFile as exc:
        raise ValueError("Format arsip dokumen tidak valid.") from exc
    return True


def validate_backup_documents(documents):
    """Validate bounded Knowledge Base documents before importing them."""
    if not isinstance(documents, list) or len(documents) > 20:
        raise ValueError("Daftar dokumen Knowledge Base backup tidak valid.")
    safe = []
    for document in documents:
        if not isinstance(document, dict):
            raise ValueError("Format dokumen Knowledge Base tidak valid.")
        name = document.get("name", "")
        chunks = document.get("chunks", [])
        if (not isinstance(name, str) or not name.strip() or len(name) > 120
                or not _native_filename_is_safe(name)):
            raise ValueError("Nama dokumen backup tidak valid.")
        if not isinstance(chunks, list) or not chunks or len(chunks) > 80:
            raise ValueError("Bagian dokumen backup tidak valid.")
        if any(not isinstance(chunk, str) or len(chunk) > 1200 for chunk in chunks):
            raise ValueError("Isi dokumen backup tidak valid atau terlalu panjang.")
        safe.append({"name": name, "chunks": chunks})
    return safe


def validate_backup_payload(payload):
    """Validate the complete backup before importing any user-controlled records."""
    if not isinstance(payload, dict) or payload.get("format") != "nexus-workspace-v1":
        raise ValueError("Format backup tidak dikenali.")
    chats = payload.get("conversations", [])
    memories = payload.get("memories", [])
    if not isinstance(chats, list) or len(chats) > MAX_BACKUP_CHATS:
        raise ValueError("Daftar percakapan backup tidak valid.")
    if not isinstance(memories, list) or len(memories) > MAX_BACKUP_MEMORIES:
        raise ValueError("Daftar memori backup tidak valid.")
    for chat in chats:
        if not isinstance(chat, dict):
            raise ValueError("Data percakapan backup tidak valid.")
        title = chat.get("title", "Chat hasil restore")
        messages = chat.get("messages", [])
        if not isinstance(title, str) or len(title) > 100:
            raise ValueError("Judul percakapan backup tidak valid.")
        if not isinstance(messages, list) or len(messages) > MAX_BACKUP_MESSAGES:
            raise ValueError("Daftar pesan backup tidak valid.")
        for message in messages:
            if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
                raise ValueError("Format pesan backup tidak valid.")
            content = message.get("content", "")
            if not isinstance(content, str) or len(content) > 25000:
                raise ValueError("Isi pesan backup tidak valid atau terlalu panjang.")
    for memory in memories:
        if not isinstance(memory, dict):
            raise ValueError("Data memori backup tidak valid.")
        content = memory.get("content", "")
        if not isinstance(content, str) or len(content) > 2000:
            raise ValueError("Isi memori backup tidak valid atau terlalu panjang.")
    return chats, memories
