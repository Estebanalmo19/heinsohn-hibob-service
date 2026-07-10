from __future__ import annotations

import argparse
import os
import sys
from typing import Any

from psycopg2.extras import Json, RealDictCursor

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.postgres import get_connection
from config.hibob_to_heinsohn_mapping import map_hibob_to_heinsohn


DEFAULT_TEST_EMAIL = "esteban.alvarez@arrise.com"
SOURCE_TABLE = "heinsohn.hibob_master"
TARGET_TABLE = "heinsohn.employees_to_post"


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Populate Heinsohn employees_to_post from hibob_master."
    )

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--all",
        action="store_true",
        help="Process all employees from hibob_master.",
    )

    group.add_argument(
        "--email",
        type=str,
        help="Process only one employee by corporate email.",
    )

    return parser.parse_args()


def get_target_columns(conn) -> set[str]:
    query = """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'heinsohn'
          AND table_name = 'employees_to_post';
    """

    with conn.cursor() as cur:
        cur.execute(query)
        return {row[0] for row in cur.fetchall()}


def fetch_source_employees(
    conn,
    process_all: bool = False,
    email: str | None = None,
) -> list[dict]:
    if process_all:
        query = f"""
            SELECT *
            FROM {SOURCE_TABLE}
            ORDER BY root_email NULLS LAST;
        """
        params = None

    else:
        selected_email = email or DEFAULT_TEST_EMAIL

        query = f"""
            SELECT *
            FROM {SOURCE_TABLE}
            WHERE LOWER(root_email) = LOWER(%s);
        """
        params = (selected_email,)

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query, params)
        return [dict(row) for row in cur.fetchall()]


def prepare_value(value: Any):
    """
    Convierte listas y diccionarios a JSONB para psycopg2.
    """
    if isinstance(value, (dict, list)):
        return Json(value)

    return value


def upsert_employee(
    conn,
    employee: dict,
    target_columns: set[str],
):
    """
    Inserta o actualiza únicamente columnas que realmente existen
    en heinsohn.employees_to_post.
    """
    excluded_columns = {
        "id",
        "created_at",
        "updated_at",
        "posting_attempts",
        "last_http_status",
        "last_error",
        "last_request_payload",
        "last_response_payload",
        "posted_at",
        "last_attempt_at",
        "heinsohn_person_id",
        "heinsohn_employee_id",
    }

    clean_employee = {
        key: value
        for key, value in employee.items()
        if key in target_columns and key not in excluded_columns
    }

    if not clean_employee.get("hibob_id"):
        raise ValueError("Employee does not have hibob_id")

    columns = list(clean_employee.keys())
    values = [prepare_value(clean_employee[column]) for column in columns]

    insert_columns = ", ".join(columns)
    placeholders = ", ".join(["%s"] * len(columns))

    update_columns = [
        column
        for column in columns
        if column != "hibob_id"
    ]

    update_clause = ",\n                ".join(
        f"{column} = EXCLUDED.{column}"
        for column in update_columns
    )

    if "updated_at" in target_columns:
        update_clause += ",\n                updated_at = CURRENT_TIMESTAMP"

    query = f"""
        INSERT INTO {TARGET_TABLE} (
            {insert_columns}
        )
        VALUES (
            {placeholders}
        )
        ON CONFLICT (hibob_id)
        DO UPDATE SET
            {update_clause};
    """

    with conn.cursor() as cur:
        cur.execute(query, values)


def main():
    args = parse_arguments()

    print("Conectando a PostgreSQL...")

    conn = get_connection()

    try:
        target_columns = get_target_columns(conn)

        employees = fetch_source_employees(
            conn=conn,
            process_all=args.all,
            email=args.email,
        )

        if not employees:
            selected = "todos los empleados" if args.all else (
                args.email or DEFAULT_TEST_EMAIL
            )

            print(f"No se encontraron registros para: {selected}")
            return

        total = len(employees)
        successful = 0
        errors = 0

        print(f"Empleados encontrados: {total}")

        for index, source_employee in enumerate(employees, start=1):
            email = source_employee.get("root_email") or "NO_EMAIL"
            hibob_id = source_employee.get("hibob_id") or "NO_HIBOB_ID"

            try:
                mapped_employee = map_hibob_to_heinsohn(source_employee)

                upsert_employee(
                    conn=conn,
                    employee=mapped_employee,
                    target_columns=target_columns,
                )

                conn.commit()
                successful += 1

                validation_status = mapped_employee.get("validation_status")
                validation_errors = mapped_employee.get("validation_errors", [])

                print(
                    f"[{index}/{total}] OK | "
                    f"{email} | "
                    f"HiBob ID: {hibob_id} | "
                    f"Validation: {validation_status}"
                )

                if validation_errors:
                    for error in validation_errors:
                        print(f"    - {error}")

            except Exception as exc:
                conn.rollback()
                errors += 1

                print(
                    f"[{index}/{total}] ERROR | "
                    f"{email} | "
                    f"HiBob ID: {hibob_id} | "
                    f"{exc}"
                )

        print("\n===== RESUMEN POPULATE =====")
        print(f"Leídos desde hibob_master: {total}")
        print(f"Insertados/actualizados: {successful}")
        print(f"Errores técnicos: {errors}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()