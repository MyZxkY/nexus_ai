"""Account authentication store for NEXUS AI."""
import hashlib
import hmac
import os
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime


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
            connection.execute(
                """CREATE TABLE IF NOT EXISTS login_throttle (
                    username_key TEXT PRIMARY KEY,
                    failures INTEGER NOT NULL,
                    window_started REAL NOT NULL,
                    lockout_until REAL NOT NULL DEFAULT 0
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

    @staticmethod
    def _login_key(username, client_key=""):
        normalized = str(username).strip().lower()[:30]
        client = str(client_key or "")[:200]
        return hashlib.sha256((normalized + "|" + client).encode("utf-8")).hexdigest()

    def login_status(self, username, now=None, client_key=""):
        """Return (allowed, retry_seconds) using a DB-backed throttle across sessions."""
        now = float(time.time() if now is None else now)
        key = self._login_key(username, client_key)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT lockout_until FROM login_throttle WHERE username_key = ?", (key,)
            ).fetchone()
        if row and row["lockout_until"] > now:
            return False, max(1, int(row["lockout_until"] - now + 0.999))
        return True, 0

    def record_login_failure(self, username, now=None, client_key=""):
        """Five failures in 15 minutes trigger a 5-minute pause."""
        now = float(time.time() if now is None else now)
        key = self._login_key(username, client_key)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT failures, window_started, lockout_until FROM login_throttle WHERE username_key = ?",
                (key,),
            ).fetchone()
            if not row or now - row["window_started"] >= 900 or (row["lockout_until"] > 0 and row["lockout_until"] <= now):
                failures, started = 1, now
            else:
                failures, started = int(row["failures"]) + 1, row["window_started"]
            lockout = now + 300 if failures >= 5 else 0
            connection.execute(
                """INSERT INTO login_throttle(username_key, failures, window_started, lockout_until)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(username_key) DO UPDATE SET
                     failures=excluded.failures, window_started=excluded.window_started,
                     lockout_until=excluded.lockout_until""",
                (key, failures, started, lockout),
            )

    def clear_login_failures(self, username, client_key=""):
        key = self._login_key(username, client_key)
        with self._connect() as connection:
            connection.execute("DELETE FROM login_throttle WHERE username_key = ?", (key,))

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


    def get_or_create_google_user(self, subject, email, display_name=""):
        """Map a verified Google OIDC subject to one stable NEXUS workspace."""
        subject = str(subject).strip()
        email = str(email).strip().lower()
        if not subject or len(subject) > 255 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Identitas Google tidak valid.")
        username = "g_" + hashlib.sha256(subject.encode("utf-8")).hexdigest()[:24]
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, username FROM accounts WHERE username = ? COLLATE NOCASE",
                (username,),
            ).fetchone()
        if row:
            return {"id": row["id"], "username": email, "display_name": str(display_name)[:80]}
        # Password is random and never exposed; Google is the only authentication path for this account.
        password = uuid.uuid4().hex + uuid.uuid4().hex
        try:
            user = self.register(username, password)
        except ValueError as exc:
            if "sudah digunakan" not in str(exc):
                raise
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT id, username FROM accounts WHERE username = ? COLLATE NOCASE",
                    (username,),
                ).fetchone()
            if not row:
                raise
            user = {"id": row["id"], "username": row["username"]}
        return {"id": user["id"], "username": email, "display_name": str(display_name)[:80]}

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
