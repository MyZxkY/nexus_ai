"""Core utilities for NEXUS AI: local memory and a safe calculator."""
import ast
import hashlib
import hmac
import uuid
import math
import json
import re
from contextlib import contextmanager
import os
import sqlite3
from datetime import datetime


_KB_STOPWORDS = {
    "yang", "dan", "atau", "untuk", "dari", "dengan", "pada", "dalam",
    "adalah", "ini", "itu", "saya", "aku", "kamu", "anda", "tolong",
    "jelaskan", "tentang", "buat", "apa", "bagaimana", "mengapa", "the",
    "this", "that", "with", "from", "what", "when", "where", "which",
}


def rank_knowledge_chunks(query, documents, limit=8):
    """Rank private Knowledge Base chunks; use the native Rust engine when installed."""
    try:
        from _nexus_engine import rank_chunks_py
    except (ImportError, OSError):
        rank_chunks_py = None
    if rank_chunks_py is not None:
        bounded = []
        for document in documents[:500]:
            chunks = document.get("chunks", [])[:500]
            bounded.append((str(document.get("name", "Dokumen"))[:120],
                            [str(chunk)[:1200] for chunk in chunks]))
        try:
            return rank_chunks_py(str(query), bounded, max(1, min(int(limit), 20)))
        except Exception:
            # A native-extension issue must never take down the main Streamlit app.
            pass

    tokenize = lambda value: re.findall(r"[a-z0-9_]{2,}", str(value).lower())
    query_terms = [term for term in tokenize(query) if term not in _KB_STOPWORDS]
    if not query_terms or not documents:
        return []

    candidates = []
    for document in documents:
        name = str(document.get("name", "Dokumen"))[:120]
        for index, chunk in enumerate(document.get("chunks", [])):
            text = str(chunk)[:1200]
            tokens = tokenize(text)
            if tokens:
                candidates.append((name, index, text, tokens))

    if not candidates:
        return []

    total = len(candidates)
    average_length = max(1.0, sum(len(item[3]) for item in candidates) / total)
    document_frequency = {
        term: sum(1 for item in candidates if term in set(item[3]))
        for term in set(query_terms)
    }
    ranked = []
    for name, index, chunk, tokens in candidates:
        frequencies = {}
        for term in tokens:
            frequencies[term] = frequencies.get(term, 0) + 1
        length_norm = len(tokens) / average_length
        score = 0.0
        for term in set(query_terms):
            frequency = frequencies.get(term, 0)
            if not frequency:
                continue
            inverse_frequency = math.log(1 + (total - document_frequency[term] + 0.5) /
                                         (document_frequency[term] + 0.5))
            score += inverse_frequency * (frequency * 2.2) / (frequency + 1.2 * (0.25 + 0.75 * length_norm))
        normalized_query = " ".join(query_terms)
        normalized_chunk = " ".join(tokens)
        if normalized_query and normalized_query in normalized_chunk:
            score += 1.5
        if score > 0:
            name_terms = set(tokenize(name))
            score += 0.35 * len(name_terms & set(query_terms))
            ranked.append((score, name, index, chunk))

    ranked.sort(key=lambda item: (-item[0], item[1].lower(), item[2]))
    return ranked[:max(1, min(int(limit), 20))]



class MemoryStore:
    """Small SQLite-backed, user-controlled memory store."""

    def __init__(self, path=None):
        self.path = path or os.getenv("NEXUS_MEMORY_DB", "nexus_memory.db")
        with self._connect() as connection:
            if self.path != ":memory:":
                connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=15000")
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def add(self, content):
        content = str(content).strip()
        if not content:
            raise ValueError("Memori tidak boleh kosong.")
        if len(content) > 2000:
            raise ValueError("Satu memori maksimal 2.000 karakter.")
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO memories(content, created_at) VALUES (?, ?)",
                (content, datetime.now().isoformat(timespec="seconds")),
            )
            return cursor.lastrowid

    def list(self, limit=30):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, content, created_at FROM memories ORDER BY id DESC LIMIT ?",
                (max(1, min(int(limit), 100)),),
            ).fetchall()
            return [dict(row) for row in rows]

    def delete(self, memory_id):
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM memories WHERE id = ?", (int(memory_id),))
            return cursor.rowcount > 0

    def clear(self):
        with self._connect() as connection:
            connection.execute("DELETE FROM memories")

    def context(self, max_chars=4000):
        memories = self.list(limit=30)
        if not memories:
            return ""
        lines = [f"- {item['content']}" for item in reversed(memories)]
        return "\n".join(lines)[:max_chars]


_ALLOWED_BINARY = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a ** b,
}
_ALLOWED_UNARY = {ast.UAdd: lambda value: value, ast.USub: lambda value: -value}
_ALLOWED_FUNCTIONS = {
    "abs": abs,
    "round": round,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
}
_ALLOWED_CONSTANTS = {"pi": math.pi, "e": math.e}


def safe_calculate(expression):
    """Evaluate arithmetic expressions without eval/exec or attribute access."""
    expression = str(expression).strip()
    if not expression or len(expression) > 200:
        raise ValueError("Masukkan ekspresi 1–200 karakter.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Format perhitungan tidak valid.") from exc

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name) and node.id in _ALLOWED_CONSTANTS:
            return _ALLOWED_CONSTANTS[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINARY:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Pangkat dibatasi maksimal 10.")
            result = _ALLOWED_BINARY[type(node.op)](left, right)
            if isinstance(result, (int, float)) and (not math.isfinite(result) or abs(result) > 1e100):
                raise ValueError("Hasil di luar batas yang diizinkan.")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
            return _ALLOWED_UNARY[type(node.op)](visit(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _ALLOWED_FUNCTIONS:
            if node.keywords:
                raise ValueError("Argumen bernama tidak didukung.")
            args = [visit(arg) for arg in node.args]
            if len(args) > 3:
                raise ValueError("Terlalu banyak argumen.")
            return _ALLOWED_FUNCTIONS[node.func.id](*args)
        raise ValueError("Ekspresi mengandung operasi yang tidak diizinkan.")

    try:
        result = visit(tree)
    except (ArithmeticError, OverflowError, TypeError) as exc:
        raise ValueError(f"Perhitungan gagal: {exc}") from exc
    if isinstance(result, (int, float)) and not math.isfinite(result):
        raise ValueError("Hasil bukan angka terbatas.")
    return result





class AuthStore:
    """SQLite account registry with salted PBKDF2 password hashes."""

    ITERATIONS = 310000

    def __init__(self, path=None):
        self.path = path or os.getenv("NEXUS_AUTH_DB", "nexus_accounts.db")
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS accounts (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash BLOB NOT NULL,
                    salt BLOB NOT NULL,
                    iterations INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _validate_username(username):
        import re
        username = str(username).strip().lower()
        if not re.fullmatch(r"[a-z0-9_.-]{3,30}", username):
            raise ValueError("Username 3–30 karakter: huruf kecil, angka, titik, garis bawah, atau strip.")
        return username

    @staticmethod
    def _validate_password(password):
        password = str(password)
        if len(password) < 10:
            raise ValueError("Password minimal 10 karakter.")
        if len(password) > 128:
            raise ValueError("Password maksimal 128 karakter.")
        return password

    @classmethod
    def _derive(cls, password, salt, iterations=None):
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt,
            int(iterations or cls.ITERATIONS)
        )

    def register(self, username, password):
        username = self._validate_username(username)
        password = self._validate_password(password)
        salt = os.urandom(16)
        digest = self._derive(password, salt)
        account_id = str(uuid.uuid4())
        try:
            with self._connect() as connection:
                connection.execute(
                    """INSERT INTO accounts
                       (id, username, password_hash, salt, iterations, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (account_id, username, digest, salt, self.ITERATIONS,
                     datetime.now().isoformat(timespec="seconds")),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Username sudah digunakan. Pilih username lain.") from exc
        return {"id": account_id, "username": username}

    def authenticate(self, username, password):
        username = str(username).strip().lower()[:30]
        password = str(password)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, username, password_hash, salt, iterations FROM accounts WHERE username = ? COLLATE NOCASE",
                (username,),
            ).fetchone()
        if not row:
            # Perform a dummy derivation to reduce username-enumeration timing differences.
            self._derive(password[:128], b"nexus-dummy-salt")
            return None
        candidate = self._derive(password[:128], row["salt"], row["iterations"])
        if not hmac.compare_digest(candidate, row["password_hash"]):
            return None
        return {"id": row["id"], "username": row["username"]}

    def workspace_path(self, account_id):
        # Never use a user-supplied username as a filesystem path.
        safe_id = hashlib.sha256(str(account_id).encode("utf-8")).hexdigest()
        base_dir = os.getenv("NEXUS_DATA_DIR", "nexus_users")
        os.makedirs(base_dir, mode=0o700, exist_ok=True)
        try:
            os.chmod(base_dir, 0o700)
        except OSError:
            pass
        return os.path.join(base_dir, safe_id + ".db")


class WorkspaceStore(MemoryStore):
    """Local SQLite workspace for projects and persistent chat history."""

    def __init__(self, path=None):
        super().__init__(path)
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    messages TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS user_preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS knowledge_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    chunks TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )"""
            )
            conversation_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(conversations)")
            }
            if "is_pinned" not in conversation_columns:
                connection.execute(
                    "ALTER TABLE conversations ADD COLUMN is_pinned INTEGER NOT NULL DEFAULT 0"
                )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS message_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    message_index INTEGER NOT NULL,
                    rating INTEGER NOT NULL CHECK(rating IN (-1, 1)),
                    created_at TEXT NOT NULL,
                    UNIQUE(conversation_id, message_index),
                    FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                )"""
            )

    def create_conversation(self, title="Percakapan baru"):
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO conversations(title, messages, updated_at) VALUES (?, '[]', ?)",
                (str(title)[:100], datetime.now().isoformat(timespec="seconds")),
            )
            return cursor.lastrowid

    def list_conversations(self, limit=40):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, title, updated_at, is_pinned FROM conversations ORDER BY is_pinned DESC, updated_at DESC, id DESC LIMIT ?",
                (max(1, min(int(limit), 100)),),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_conversation(self, conversation_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, title, messages, updated_at, is_pinned FROM conversations WHERE id = ?",
                (int(conversation_id),),
            ).fetchone()
            if not row:
                return None
            item = dict(row)
            try:
                item["messages"] = json.loads(item["messages"])
            except (TypeError, ValueError):
                item["messages"] = []
            return item

    def save_conversation(self, conversation_id, messages, title=None):
        safe_messages = [
            {"role": str(item.get("role", "user")), "content": str(item.get("content", "")),
             **({"model": str(item["model"])} if item.get("model") else {})}
            for item in messages[-100:]
            if isinstance(item, dict) and item.get("role") in ("user", "assistant")
        ]
        with self._connect() as connection:
            current = connection.execute(
                "SELECT title FROM conversations WHERE id = ?", (int(conversation_id),)
            ).fetchone()
            if not current:
                return False
            new_title = title or current["title"]
            if new_title == "Percakapan baru":
                first_user = next((m["content"] for m in safe_messages if m["role"] == "user"), "")
                if first_user:
                    new_title = first_user[:70]
            connection.execute(
                "UPDATE conversations SET title = ?, messages = ?, updated_at = ? WHERE id = ?",
                (str(new_title)[:100], json.dumps(safe_messages, ensure_ascii=False),
                 datetime.now().isoformat(timespec="seconds"), int(conversation_id)),
            )
            return True

    def delete_conversation(self, conversation_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ?", (int(conversation_id),)
            )
            return cursor.rowcount > 0

    def rename_conversation(self, conversation_id, title):
        """Rename a conversation with a safe, bounded title."""
        title = " ".join(str(title).split())[:100]
        if not title:
            raise ValueError("Judul percakapan tidak boleh kosong.")
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, datetime.now().isoformat(timespec="seconds"), int(conversation_id)),
            )
            return cursor.rowcount > 0

    def toggle_conversation_pin(self, conversation_id, pinned=None):
        """Pin or unpin a conversation; returns the resulting pin state."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT is_pinned FROM conversations WHERE id = ?", (int(conversation_id),)
            ).fetchone()
            if row is None:
                return None
            new_state = (not bool(row["is_pinned"])) if pinned is None else bool(pinned)
            connection.execute(
                "UPDATE conversations SET is_pinned = ?, updated_at = ? WHERE id = ?",
                (int(new_state), datetime.now().isoformat(timespec="seconds"), int(conversation_id)),
            )
            return new_state

    def search_conversations(self, query, limit=40):
        """Search conversation titles and message bodies without exposing SQL wildcards."""
        query = str(query).strip()[:100]
        if not query:
            return self.list_conversations(limit)
        pattern = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, title, updated_at, is_pinned FROM conversations
                   WHERE title LIKE ? ESCAPE '\\'
                      OR messages LIKE ? ESCAPE '\\'
                   ORDER BY is_pinned DESC, updated_at DESC, id DESC LIMIT ?""",
                (pattern, pattern, max(1, min(int(limit), 100))),
            ).fetchall()
            return [dict(row) for row in rows]

    def rate_message(self, conversation_id, message_index, rating):
        """Save or update a thumbs-up/down rating for a message in this workspace."""
        try:
            conversation_id = int(conversation_id)
            message_index = int(message_index)
            rating = int(rating)
        except (TypeError, ValueError):
            raise ValueError("Referensi pesan atau rating tidak valid.")
        if message_index < 0 or rating not in (-1, 1):
            raise ValueError("Rating harus berupa -1 atau 1 dan indeks pesan tidak boleh negatif.")
        with self._connect() as connection:
            conversation = connection.execute(
                "SELECT messages FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            if not conversation:
                return False
            try:
                messages = json.loads(conversation["messages"] or "[]")
            except (TypeError, ValueError):
                return False
            if (message_index >= len(messages) or not isinstance(messages[message_index], dict)
                    or messages[message_index].get("role") != "assistant"):
                raise ValueError("Rating hanya dapat diberikan pada jawaban NEXUS yang tersedia.")
            connection.execute(
                """INSERT INTO message_feedback(conversation_id, message_index, rating, created_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(conversation_id, message_index)
                   DO UPDATE SET rating = excluded.rating, created_at = excluded.created_at""",
                (conversation_id, message_index, rating, datetime.now().isoformat(timespec="seconds")),
            )
            return True

    def get_message_feedback(self, conversation_id):
        """Return message-index to rating mapping for one conversation."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT message_index, rating FROM message_feedback WHERE conversation_id = ?",
                (int(conversation_id),),
            ).fetchall()
            return {int(row["message_index"]): int(row["rating"]) for row in rows}

    def feedback_summary(self):
        """Return aggregate positive and negative feedback counts for this account."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total, SUM(CASE WHEN rating = 1 THEN 1 ELSE 0 END) AS positive, "
                "SUM(CASE WHEN rating = -1 THEN 1 ELSE 0 END) AS negative FROM message_feedback"
            ).fetchone()
            return {"total": int(row["total"] or 0), "positive": int(row["positive"] or 0),
                    "negative": int(row["negative"] or 0)}

    def save_knowledge_document(self, name, chunks):
        """Persist a bounded document and its retrieval chunks in this account workspace."""
        name = " ".join(str(name).split())[:120]
        if not name:
            raise ValueError("Nama dokumen tidak boleh kosong.")
        if not isinstance(chunks, list) or not chunks:
            raise ValueError("Dokumen tidak memiliki bagian teks untuk disimpan.")
        safe_chunks = [str(chunk)[:1200] for chunk in chunks[:80] if str(chunk).strip()]
        if not safe_chunks:
            raise ValueError("Dokumen tidak memiliki teks yang dapat digunakan.")
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT id FROM knowledge_documents WHERE name = ? ORDER BY id DESC LIMIT 1",
                (name,),
            ).fetchone()
            if existing:
                connection.execute(
                    "UPDATE knowledge_documents SET chunks = ?, updated_at = ? WHERE id = ?",
                    (json.dumps(safe_chunks, ensure_ascii=False), now, existing["id"]),
                )
                return int(existing["id"])
            cursor = connection.execute(
                "INSERT INTO knowledge_documents(name, chunks, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (name, json.dumps(safe_chunks, ensure_ascii=False), now, now),
            )
            return int(cursor.lastrowid)

    def list_knowledge_documents(self, limit=20):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, name, chunks, created_at, updated_at FROM knowledge_documents ORDER BY id DESC LIMIT ?",
                (max(1, min(int(limit), 20)),),
            ).fetchall()
        documents = []
        for row in rows:
            item = dict(row)
            try:
                chunks = json.loads(item.pop("chunks"))
            except (TypeError, ValueError):
                chunks = []
            item["chunks"] = chunks if isinstance(chunks, list) else []
            documents.append(item)
        return documents

    def delete_knowledge_document(self, document_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM knowledge_documents WHERE id = ?", (int(document_id),)
            )
            return cursor.rowcount > 0

    def clear_knowledge_documents(self):
        with self._connect() as connection:
            connection.execute("DELETE FROM knowledge_documents")

    def get_preferences(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT key, value FROM user_preferences"
            ).fetchall()
        preferences = {}
        for row in rows:
            try:
                preferences[row["key"]] = json.loads(row["value"])
            except (TypeError, ValueError):
                continue
        return preferences

    def save_preferences(self, preferences):
        if not isinstance(preferences, dict):
            raise ValueError("Preferensi tidak valid.")
        allowed = {"mode", "model_id", "temperature", "web_search_enabled", "response_style", "response_detail", "custom_instructions"}
        safe = {key: value for key, value in preferences.items() if key in allowed}
        if "mode" in safe and safe["mode"] not in ("AUTO", "TEAM", "COMPARE"):
            safe["mode"] = "AUTO"
        if "model_id" in safe:
            safe["model_id"] = str(safe["model_id"])[:180]
        if "temperature" in safe:
            try:
                safe["temperature"] = max(0.0, min(1.5, float(safe["temperature"])))
            except (TypeError, ValueError):
                safe["temperature"] = 0.7
        if "web_search_enabled" in safe:
            safe["web_search_enabled"] = bool(safe["web_search_enabled"])
        if "response_style" in safe and safe["response_style"] not in ("Natural", "Profesional", "Tutor", "Ringkas"):
            safe["response_style"] = "Natural"
        if "response_detail" in safe and safe["response_detail"] not in ("Singkat", "Seimbang", "Mendalam"):
            safe["response_detail"] = "Seimbang"
        if "custom_instructions" in safe:
            safe["custom_instructions"] = str(safe["custom_instructions"] or "").strip()[:1200]
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as connection:
            for key, value in safe.items():
                connection.execute(
                    """INSERT INTO user_preferences(key, value, updated_at) VALUES (?, ?, ?)
                       ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
                    (key, json.dumps(value, ensure_ascii=False), now),
                )
        return True

    def stats(self):
        """Return compact workspace counts for the dashboard."""
        with self._connect() as connection:
            conversations = connection.execute(
                "SELECT COUNT(*) FROM conversations"
            ).fetchone()[0]
            messages = connection.execute(
                "SELECT COALESCE(SUM(json_array_length(messages)), 0) FROM conversations"
            ).fetchone()[0]
            memories = connection.execute(
                "SELECT COUNT(*) FROM memories"
            ).fetchone()[0]
            return {
                "conversations": int(conversations),
                "messages": int(messages),
                "memories": int(memories),
            }
