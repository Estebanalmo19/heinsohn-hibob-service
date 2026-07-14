import json
import os
from typing import Any


INPUT_FILE = "output/hibob_metadata.json"
OUTPUT_FILE = "output/heinsohn_field_candidates.txt"

KEYWORDS = [
    # Nombres e identificación
    "first name",
    "second name",
    "surname",
    "last name",
    "identification",
    "document",
    "national id",
    "ssn",

    # Datos personales
    "gender",
    "birth",
    "address",
    "city",
    "neighborhood",
    "blood",
    "rh",
    "marital",
    "mobile",
    "phone",
    "email",
    "emergency",

    # Datos laborales
    "title",
    "position",
    "payroll",
    "contract",
    "salary type",
    "start date",
    "hire date",
    "functional area",
    "organizational unit",
    "third party",

    # Información bancaria
    "payment",
    "bank",
    "account",
    "currency",

    # Salario
    "salary",
    "concept",
]


def flatten_text(value: Any) -> str:
    """
    Convierte cualquier objeto JSON en texto para poder buscar
    palabras tanto en nombres, rutas, IDs y descripciones.
    """
    try:
        return json.dumps(value, ensure_ascii=False, default=str).lower()
    except Exception:
        return str(value).lower()


def main():
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(
            f"No existe {INPUT_FILE}. "
            "Verifica que hibob_metadata.json esté dentro de output."
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    if not isinstance(metadata, list):
        raise ValueError(
            "hibob_metadata.json no contiene una lista de campos."
        )

    matches = []

    for field in metadata:
        searchable_text = flatten_text(field)

        matched_keywords = [
            keyword
            for keyword in KEYWORDS
            if keyword.lower() in searchable_text
        ]

        if matched_keywords:
            matches.append(
                {
                    "keywords": matched_keywords,
                    "field": field,
                }
            )

    os.makedirs("output", exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as output:
        output.write("CANDIDATOS DE CAMPOS HIBOB PARA HEINSOHN\n")
        output.write("=" * 100 + "\n\n")

        output.write(f"Campos revisados: {len(metadata)}\n")
        output.write(f"Candidatos encontrados: {len(matches)}\n\n")

        for index, match in enumerate(matches, start=1):
            output.write(f"[{index}]\n")
            output.write(
                f"Keywords encontradas: "
                f"{', '.join(match['keywords'])}\n"
            )

            field = match["field"]

            if isinstance(field, dict):
                for key, value in field.items():
                    output.write(f"{key}: {value}\n")
            else:
                output.write(f"value: {field}\n")

            output.write("-" * 100 + "\n")

    print(f"Metadata revisada: {len(metadata)} campos")
    print(f"Candidatos encontrados: {len(matches)}")
    print(f"Archivo generado: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()