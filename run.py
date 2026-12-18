"""Start the website with one command:  python run.py

If the MySQL password saved in backend/.env (or the DB_PASSWORD variable) does not work,
it asks for yours. The password is used for this run only and is never written to a file.
"""
import getpass
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Plain `python run.py` works: if this is not the project's own Python, hand over to it
# (the .venv folder is where Flask and the other packages are installed).
_venv_python = os.path.join(HERE, ".venv", "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
if os.path.exists(_venv_python) and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(os.path.abspath(_venv_python)):
    sys.exit(subprocess.call([_venv_python, os.path.abspath(__file__)] + sys.argv[1:]))
sys.path.insert(0, os.path.join(HERE, "backend"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, "backend", ".env"))

import mysql.connector  # noqa: E402


def can_connect():
    try:
        mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            database=os.getenv("DB_NAME", "ecommerce_analytics"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            connection_timeout=5,
        ).close()
        return True, ""
    except mysql.connector.Error as exc:
        return False, str(exc)


ok, why = can_connect()
if not ok:
    print("Could not connect to MySQL:", why)
    os.environ["DB_PASSWORD"] = getpass.getpass("Type your MySQL password and press Enter: ")
    ok, why = can_connect()
    if not ok:
        sys.exit("Still cannot connect: %s\nCheck that MySQL is running and the password is right." % why)

from app import create_app  # noqa: E402

port = int(os.getenv("PORT", "5000"))
print("\nOpen http://127.0.0.1:%d in your browser. Press Ctrl+C here to stop.\n" % port)
create_app().run(debug=False, port=port)
