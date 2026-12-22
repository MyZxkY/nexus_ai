"""Core utilities for NEXUS AI: local memory and a safe calculator."""
import ast
import math
from contextlib import contextmanager
import os
import sqlite3
from datetime import datetime


class MemoryStore:
    """Small SQLite-backed, user-controlled memory store."""

    def __init__(self, path=None):
        self.path = path or os.getenv("NEXUS_MEMORY_DB", "nexus_memory.db")
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )"""
            )

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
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
