"""Finds a working PostgreSQL login and prepares the database (no terminal needed)."""
import getpass
import os
import socket
import sys

import psycopg2

HOST = os.getenv("DB_HOST", "localhost")
PORT = int(os.getenv("DB_PORT", "5432"))
TARGET_DB = os.getenv("DB_NAME", "patient_db")


def schema_path():
    """Locate schema.sql, both when running from source and inside the packaged app."""
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "database", "schema.sql")


def server_is_up():
    try:
        socket.create_connection((HOST, PORT), timeout=2).close()
        return True
    except OSError:
        return False


def connect(user, password, dbname):
    return psycopg2.connect(host=HOST, port=PORT, dbname=dbname, user=user,
                            password=password, connect_timeout=5)


def try_login(user, password):
    for admin_db in ("postgres", "template1"):
        try:
            connect(user, password, admin_db).close()
            return user, password, admin_db
        except psycopg2.OperationalError:
            continue
    return None


def auto_login():
    me = getpass.getuser()
    candidates = []
    if os.getenv("DB_USER"):
        candidates.append((os.getenv("DB_USER"), os.getenv("DB_PASSWORD", "")))
    candidates += [("postgres", "postgres"), (me, ""), ("postgres", "")]
    for user, password in candidates:
        login = try_login(user, password)
        if login:
            return login
    return None


def login_with_password(password):
    for user in ("postgres", getpass.getuser()):
        login = try_login(user, password)
        if login:
            return login
    return None


def ensure_database(user, password, admin_db):
    conn = connect(user, password, admin_db)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TARGET_DB,))
        if cur.fetchone() is None:
            cur.execute(f'CREATE DATABASE "{TARGET_DB}"')
    conn.close()


def ensure_schema(user, password):
    conn = connect(user, password, TARGET_DB)
    with conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.patients')")
        if cur.fetchone()[0] is None:
            with open(schema_path(), encoding="utf-8") as f:
                cur.execute(f.read())
    conn.close()


def apply_environment(user, password):
    os.environ["DB_USER"] = user
    os.environ["DB_PASSWORD"] = password
    os.environ["DB_NAME"] = TARGET_DB
