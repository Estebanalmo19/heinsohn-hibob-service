import json
import os
import sys

# Agrega la raíz del proyecto al path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.hibob_client import HiBobClient


def main():

    hibob = HiBobClient()

    print("Consultando catálogo de campos de HiBob...")

    fields = hibob.get_fields()

    os.makedirs("output", exist_ok=True)

    with open("output/hibob_fields.json", "w", encoding="utf-8") as f:
        json.dump(fields, f, indent=4, ensure_ascii=False)

    print(f"Se encontraron {len(fields)} campos.")
    print("Archivo guardado en output/hibob_fields.json")


if __name__ == "__main__":
    main()