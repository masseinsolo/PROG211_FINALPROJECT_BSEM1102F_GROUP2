import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor


class Database:
    """Single shared PostgreSQL connection (Singleton pattern)."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._conn = None
        return cls._instance

    def connect(self):
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.getenv("DB_NAME", "patient_db"),
                user=os.getenv("DB_USER", "postgres"),
                password=os.getenv("DB_PASSWORD", "postgres"),
            )
        return self._conn

    @contextmanager
    def transaction(self):
        conn = self.connect()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                yield cur
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def query(self, sql, params=None):
        with self.transaction() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if cur.description else []

    def call(self, procedure, params=()):
        placeholders = ", ".join(["%s"] * len(params))
        return self.query(f"CALL {procedure}({placeholders})", params)

    def close(self):
        if self._conn is not None and not self._conn.closed:
            self._conn.close()
