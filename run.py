"""SaloneCare launcher: python3 patient_record_system   (or python3 run.py)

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
    if os.name == "nt":  # os.execv does not replace the process on Windows
        sys.exit(subprocess.call([python] + sys.argv))
    os.execv(python, [python] + sys.argv)


ensure_environment()

from database import bootstrap  # noqa: E402

if os.name == "nt":
    FIX = """Easiest fix (about 5 minutes):
  1. Download PostgreSQL from https://www.postgresql.org/download/windows/
     and install it. Remember the password you set for the user "postgres".
  2. Make sure the PostgreSQL service is running (it starts automatically).
  3. Run   python run.py   again and type that password when asked."""
else:
    FIX = """Easiest fix (about 2 minutes, no password needed):
  1. Download Postgres.app from https://postgresapp.com and open it.
  2. Click "Initialize" (or "Start") so the server shows as running.
  3. Run   python3 patient_record_system   again."""

HELP = "\nCould not log in to PostgreSQL.\n\n" + FIX + "\n"
NOT_RUNNING = "\nPostgreSQL is not running (or not installed) on this computer.\n\n" + FIX + "\n"


def find_login():
    if not bootstrap.server_is_up():
        print(NOT_RUNNING)
        sys.exit(1)
    login = bootstrap.auto_login()
    if login:
        return login
    print("I could not log in automatically.")
    for _ in range(3):
        password = getpass.getpass(
            "Type your PostgreSQL password (press Enter if you have none): ")
        login = bootstrap.login_with_password(password)
        if login:
            return login
        print("That did not work. Try again.")
    print(HELP)
    sys.exit(1)


def prepare():
    user, password, admin_db = find_login()
    bootstrap.ensure_database(user, password, admin_db)
    bootstrap.ensure_schema(user, password)
    bootstrap.apply_environment(user, password)
    print(f"Connected to PostgreSQL as '{user}'. Starting SaloneCare...")


if __name__ == "__main__":
    prepare()
    from main import main
    sys.exit(main())
