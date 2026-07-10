import os
import sys
import json

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.heinsohn_client import HeinsohnClient


def main():
    client = HeinsohnClient()
    response = client.authenticate()

    print("Autenticación exitosa.")
    print(json.dumps(response, indent=4, ensure_ascii=False))


if __name__ == "__main__":
    main()