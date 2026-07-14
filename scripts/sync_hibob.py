import json
import os
import sys
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.hibob_client import HiBobClient
from app.postgres import get_connection, upsert_hibob_employee


FIELDS = [
    # =========================
    # Datos básicos
    # =========================
    "root.id",
    "root.firstName",
    "root.secondName",
    "root.surname",
    "root.email",

    # =========================
    # Información laboral
    # =========================
    "work.employeeIdInCompany",
    "work.title",
    "work.department",
    "work.site",
    "work.startDate",
    "work.originalStartDate",

    # =========================
    # Información personal
    # =========================
    "personal.birthDate",
    "personal.custom.field_1700835733197",

    # =========================
    # Identificación
    # =========================
    "identification.custom.field_1741356531645",

    # =========================
    # Datos legales
    # =========================
    "employee.legalSex",
    "home.familyStatus",

    # =========================
    # Contacto
    # =========================
    "home.mobilePhone",
    "home.privateEmail",

    # =========================
    # Dirección
    # =========================
    "address.line1",
    "address.line2",
    "address.fullAddress",
    "address.city",
    "address.country",

    # =========================
    # Información bancaria
    # =========================
    "financial.bankName",
    "financial.accountnumber",
    "financial.bankAccountType",

    # =========================
    # Contacto de emergencia
    # =========================
    "emergency.firstName",
    "emergency.secondName",
    "emergency.surname",
    "emergency.mobilePhone",
    "emergency.phone",

    # =========================
    # Payroll
    # =========================
    "payroll.employment.contract",
    "payroll.employment.salaryPayType",

    "payroll.salary.monthlyPayment",
    "payroll.salary.payment.currency",
    "payroll.salary.payFrequency",
]


def employee_label(employee: dict) -> str:
    first_name = employee.get("firstName") or ""
    surname = employee.get("surname") or ""
    hibob_id = employee.get("id") or "NO_ID"
    name = f"{first_name} {surname}".strip()
    return f"{name} ({hibob_id})" if name else hibob_id


def main():
    started_at = datetime.now()

    print("Consultando empleados activos en HiBob...")
    client = HiBobClient()
    response = client.search_people(fields=FIELDS, show_inactive=False)
    employees = response.get("employees", [])

    total = len(employees)
    print(f"Empleados recibidos desde HiBob: {total}")

    os.makedirs("output", exist_ok=True)

    with open(
        "output/hibob_employees_sample.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(employees[:5], f, indent=4, ensure_ascii=False)

    synced = 0
    errors = 0

    conn = get_connection()

    try:
        for index, employee in enumerate(employees, start=1):
            label = employee_label(employee)

            try:
                upsert_hibob_employee(conn, employee)
                conn.commit()
                synced += 1
                print(f"[{index}/{total}] OK - {label}")

            except Exception as e:
                conn.rollback()
                errors += 1
                print(f"[{index}/{total}] ERROR - {label} - {e}")

    finally:
        conn.close()

    duration = datetime.now() - started_at

    print("\n===== RESUMEN SYNC =====")
    print(f"Empleados recibidos: {total}")
    print(f"Sincronizados: {synced}")
    print(f"Errores: {errors}")
    print(f"Duración: {duration}")


if __name__ == "__main__":
    main()