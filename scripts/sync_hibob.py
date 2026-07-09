import json
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.hibob_client import HiBobClient


def main():
    client = HiBobClient()

    fields = [
        "root.id",
        "root.firstName",
        "root.secondName",
        "root.surname",
        "root.email",
        "work.employeeIdInCompany",
        "work.title",
        "work.department",
        "work.site",
        "work.startDate",
        "address.city",
        "financial.bankName",
        "financial.accountnumber",
        "financial.bankAccountType",
        "payroll.salary.monthlyPayment",
        "payroll.salary.payment.currency",
    ]

    print("Consultando empleados activos en HiBob...")

    response = client.search_people(fields=fields, show_inactive=False)
    employees = response.get("employees", [])

    print(f"Empleados activos recibidos: {len(employees)}")

    os.makedirs("output", exist_ok=True)

    with open("output/hibob_employees_sample.json", "w", encoding="utf-8") as f:
        json.dump(employees[:5], f, indent=4, ensure_ascii=False)

    print("Muestra guardada en output/hibob_employees_sample.json")


if __name__ == "__main__":
    main()