import json
import os

INPUT_FILE = "output/hibob_metadata.json"
OUTPUT_FILE = "output/create_hibob_master.sql"

SCHEMA = "heinsohn"
TABLE = "hibob_master"

EXCLUDED_COLUMNS = {
    "hibob_id",
    "root_id",
    "id",
}


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    columns = []

    columns.append("hibob_id TEXT PRIMARY KEY")

    for field in metadata:
        column = field["column_name"]
        sql_type = field["sql_type"]

        if column in EXCLUDED_COLUMNS:
            continue

        columns.append(f"{column} {sql_type}")

    columns.append("sync_status TEXT DEFAULT 'PENDING'")
    columns.append("created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
    columns.append("updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
    columns.append("last_sync_at TIMESTAMP")
    columns.append("last_posted_to_heinsohn TIMESTAMP")
    columns.append("raw_json JSONB")

    sql = f"""CREATE SCHEMA IF NOT EXISTS {SCHEMA};

CREATE TABLE IF NOT EXISTS {SCHEMA}.{TABLE} (

    {",\n    ".join(columns)}

);
"""

    os.makedirs("output", exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(sql)

    print(f"Tabla generada con {len(columns)} columnas.")
    print(f"SQL guardado en {OUTPUT_FILE}")


if __name__ == "__main__":
    main()