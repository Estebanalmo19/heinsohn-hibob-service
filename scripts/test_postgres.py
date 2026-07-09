import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.postgres import test_connection


def main():
    db, user = test_connection()
    print(f"Conectado a PostgreSQL | DB: {db} | User: {user}")


if __name__ == "__main__":
    main()