"""One-command launcher: python3 run.py

Works with python3 from any terminal (installs packages on first run).
Finds a working PostgreSQL login, creates the database and tables if they
are missing, then starts the Patient Record System.
"""
import getpass
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(ROOT, "venv")


def ensure_environment():
    """Make `python3 run.py` work from any terminal: if PyQt6 or psycopg2 are
    missing, create ./venv, install requirements.txt and restart inside it."""
    try:
        import PyQt6  # noqa: F401
        import psycopg2  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("RUN_PY_RELAUNCHED"):
        sys.exit("Could not install the required packages. "
                 "Run: pip install -r requirements.txt")
    bin_dir = "Scripts" if os.name == "nt" else "bin"
    python = os.path.join(VENV, bin_dir, "python.exe" if os.name == "nt" else "python")
    if not os.path.exists(python):
        print("First run: creating a virtual environment (venv)...")
        subprocess.check_call([sys.executable, "-m", "venv", VENV])
    print("Installing required packages (one time only, about a minute)...")
    subprocess.check_call([python, "-m", "pip", "install", "-q", "-r",
                           os.path.join(ROOT, "requirements.txt")])
    os.environ["RUN_PY_RELAUNCHED"] = "1"
    os.execv(python, [python] + sys.argv)


ensure_environment()

import psycopg2  # noqa: E402

HOST = os.getenv("DB_HOST", "localhost")
PORT = os.getenv("DB_PORT", "5432")
TARGET_DB = os.getenv("DB_NAME", "patient_db")
SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database", "schema.sql")

HELP = """
Could not log in to PostgreSQL.

Easiest fix (about 2 minutes, no password needed):
  1. Download Postgres.app from https://postgresapp.com and open it.
  2. Click "Initialize" (or "Start") so the server shows as running.
  3. Run   python run.py   again.
"""

NOT_RUNNING = """
PostgreSQL is not running (or not installed) on this computer.

Easiest fix (about 2 minutes, no password needed):
  1. Download Postgres.app from https://postgresapp.com and open it.
  2. Click "Initialize" (or "Start") so the server shows as running.
  3. Run   python run.py   again.
"""


def connect(user, password, dbname):
    return psycopg2.connect(host=HOST, port=PORT, dbname=dbname, user=user,
                            password=password, connect_timeout=5)


def try_login(user, password):
    """Return (admin_db, None) if the login works, else (None, error_text)."""
    error = ""
    for admin_db in ("postgres", "template1"):
        try:
            connect(user, password, admin_db).close()
            return admin_db, None
        except psycopg2.OperationalError as exc:
            error = str(exc)
            if "refused" in error.lower() or "could not connect to server" in error.lower():
                return None, "DOWN"
    return None, error


def find_login():
    me = getpass.getuser()
    candidates = []
    if os.getenv("DB_USER"):
        candidates.append((os.getenv("DB_USER"), os.getenv("DB_PASSWORD", "")))
    candidates += [("postgres", "postgres"), (me, ""), ("postgres", "")]

    for user, password in candidates:
        admin_db, error = try_login(user, password)
        if admin_db:
            return user, password, admin_db
        if error == "DOWN":
            print(NOT_RUNNING)
            sys.exit(1)

    print("I could not log in automatically.")
    for _ in range(3):
        password = getpass.getpass(
            "Type your PostgreSQL password (press Enter if you have none): ")
        for user in ("postgres", me):
            admin_db, _ = try_login(user, password)
            if admin_db:
                return user, password, admin_db
        print("That did not work. Try again.")
    print(HELP)
    sys.exit(1)


def ensure_database(user, password, admin_db):
    conn = connect(user, password, admin_db)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TARGET_DB,))
        if cur.fetchone() is None:
            cur.execute(f'CREATE DATABASE "{TARGET_DB}"')
            print(f"Created database '{TARGET_DB}'.")
    conn.close()


def ensure_schema(user, password):
    conn = connect(user, password, TARGET_DB)
    with conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.patients')")
        if cur.fetchone()[0] is None:
            with open(SCHEMA, encoding="utf-8") as f:
                cur.execute(f.read())
            print("Created tables, triggers, procedures, views and sample data.")
    conn.close()


def prepare():
    user, password, admin_db = find_login()
    ensure_database(user, password, admin_db)
    ensure_schema(user, password)
    os.environ["DB_USER"] = user
    os.environ["DB_PASSWORD"] = password
    os.environ["DB_NAME"] = TARGET_DB
    print(f"Connected to PostgreSQL as '{user}'. Starting the app...")


if __name__ == "__main__":
    prepare()
    from main import main
    sys.exit(main())
