import json
import os
import re


INPUT_FILE = "output/hibob_fields.json"
OUTPUT_FILE = "output/hibob_metadata.json"


TYPE_MAPPING = {
    "text": "TEXT",
    "text-area": "TEXT",
    "number": "NUMERIC",
    "date": "DATE",
    "short-date": "TEXT",
    "time": "TIMESTAMP",
    "boolean": "BOOLEAN",
    "currency": "JSONB",
    "list": "TEXT",
    "multi-list": "JSONB",
    "employee": "JSONB",
    "employee-reference": "JSONB",
    "avatar": "TEXT",
    "document": "JSONB",
    "period": "JSONB",
    "working_pattern": "JSONB",
    "list_id": "TEXT",
    "ssn": "TEXT"
}


def to_column_name(field_id: str) -> str:
    name = field_id.replace(".", "_")
    name = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name)
    return name.lower()


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        fields = json.load(f)

    metadata = []

    for field in fields:
        field_id = field.get("id")
        field_type = field.get("type", "text")

        if not field_id:
            continue

        metadata.append({
            "field_id": field_id,
            "column_name": to_column_name(field_id),
            "name": field.get("name"),
            "category": field.get("category"),
            "category_display_name": field.get("categoryDisplayName"),
            "json_path": field.get("jsonPath"),
            "hibob_type": field_type,
            "sql_type": TYPE_MAPPING.get(field_type, "JSONB"),
            "historical": field.get("historical", False),
            "type_data": field.get("typeData", {})
        })

    os.makedirs("output", exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4, ensure_ascii=False)

    print(f"Metadata generada: {len(metadata)} campos")
    print(f"Archivo guardado en {OUTPUT_FILE}")


if __name__ == "__main__":
    main()