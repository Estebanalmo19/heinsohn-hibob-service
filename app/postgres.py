import json
import os
from typing import Any

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def test_connection():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    current_database(),
                    current_user;
                """
            )
            return cur.fetchone()
    finally:
        conn.close()


def unwrap_value(value: Any) -> Any:
    """
    HiBob a veces devuelve campos como:

    {
        "value": "Bogotá"
    }

    Esta función extrae el valor interno cuando corresponde.
    Conserva diccionarios complejos como monedas:
    {
        "value": 1000000,
        "currency": "COP"
    }
    """
    if isinstance(value, dict):
        if set(value.keys()) == {"value"}:
            return value.get("value")

        if "value" in value and len(value) <= 2 and "currency" not in value:
            return value.get("value")

    return value


def get_nested(data: dict, path: str) -> Any:
    """
    Obtiene un valor usando una ruta como:

    payroll.salary.monthlyPayment
    emergency.firstName
    """
    current: Any = data

    for part in path.split("."):
        if not isinstance(current, dict):
            return None

        current = current.get(part)

        if current is None:
            return None

    return current


def get_hibob_field(
    employee: dict,
    path: str,
    *,
    unwrap: bool = True,
) -> Any:
    """
    Soporta las diferentes estructuras que devuelve HiBob:

    1. Estructura anidada:
       employee["work"]["startDate"]

    2. Campo plano:
       employee["work.startDate"]

    3. Campo con slash:
       employee["/work/startDate"] = {"value": "2024-01-01"}

    4. Campos root expuestos directamente:
       employee["firstName"]
    """
    candidates = [
        path,
        f"/{path.replace('.', '/')}",
    ]

    for candidate in candidates:
        if candidate in employee:
            value = employee.get(candidate)
            return unwrap_value(value) if unwrap else value

    value = get_nested(employee, path)

    if value is not None:
        return unwrap_value(value) if unwrap else value

    root_aliases = {
        "root.id": "id",
        "root.firstName": "firstName",
        "root.secondName": "secondName",
        "root.surname": "surname",
        "root.email": "email",
    }

    alias = root_aliases.get(path)

    if alias:
        value = employee.get(alias)
        return unwrap_value(value) if unwrap else value

    return None


def as_json(value: Any) -> str:
    """
    Convierte valores Python a JSON válido para columnas JSONB.
    """
    return json.dumps(
        value,
        ensure_ascii=False,
        default=str,
    )


def upsert_hibob_employee(conn, employee: dict):
    hibob_id = get_hibob_field(employee, "root.id")

    if not hibob_id:
        raise ValueError("Employee does not have HiBob id")

    monthly_payment = get_hibob_field(
        employee,
        "payroll.salary.monthlyPayment",
        unwrap=False,
    )

    if monthly_payment is None:
        monthly_payment = {}

    salary_currency = get_hibob_field(
        employee,
        "payroll.salary.payment.currency",
    )

    if not salary_currency and isinstance(monthly_payment, dict):
        salary_currency = monthly_payment.get("currency")

    sql = """
        INSERT INTO heinsohn.hibob_master (
            hibob_id,

            root_firstname,
            root_secondname,
            root_surname,
            root_email,

            work_employeeidincompany,
            work_title,
            work_department,
            work_site,
            work_startdate,
            work_originalstartdate,

            personal_birthdate,
            personal_custom_field_1700835733197,

            identification_custom_field_1741356531645,

            employee_legalsex,
            home_familystatus,
            home_mobilephone,
            home_privateemail,

            address_line1,
            address_line2,
            address_fulladdress,
            address_city,
            address_country,

            financial_bankname,
            financial_accountnumber,
            financial_bankaccounttype,

            emergency_firstname,
            emergency_secondname,
            emergency_surname,
            emergency_mobilephone,
            emergency_phone,

            payroll_employment_contract,
            payroll_employment_salarypaytype,

            payroll_salary_monthlypayment,
            payroll_salary_payment_currency,
            payroll_salary_payfrequency,

            raw_json,
            sync_status,
            last_sync_at,
            updated_at
        )
        VALUES (
            %(hibob_id)s,

            %(root_firstname)s,
            %(root_secondname)s,
            %(root_surname)s,
            %(root_email)s,

            %(work_employeeidincompany)s,
            %(work_title)s,
            %(work_department)s,
            %(work_site)s,
            %(work_startdate)s,
            %(work_originalstartdate)s,

            %(personal_birthdate)s,
            %(personal_birth_city)s,

            %(identification_number)s,

            %(employee_legalsex)s,
            %(home_familystatus)s,
            %(home_mobilephone)s,
            %(home_privateemail)s,

            %(address_line1)s,
            %(address_line2)s,
            %(address_fulladdress)s,
            %(address_city)s,
            %(address_country)s,

            %(financial_bankname)s,
            %(financial_accountnumber)s,
            %(financial_bankaccounttype)s,

            %(emergency_firstname)s,
            %(emergency_secondname)s,
            %(emergency_surname)s,
            %(emergency_mobilephone)s,
            %(emergency_phone)s,

            %(payroll_employment_contract)s,
            %(payroll_employment_salarypaytype)s,

            %(payroll_salary_monthlypayment)s,
            %(payroll_salary_payment_currency)s,
            %(payroll_salary_payfrequency)s,

            %(raw_json)s,
            'SYNCED',
            CURRENT_TIMESTAMP,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (hibob_id)
        DO UPDATE SET
            root_firstname =
                EXCLUDED.root_firstname,

            root_secondname =
                EXCLUDED.root_secondname,

            root_surname =
                EXCLUDED.root_surname,

            root_email =
                EXCLUDED.root_email,

            work_employeeidincompany =
                EXCLUDED.work_employeeidincompany,

            work_title =
                EXCLUDED.work_title,

            work_department =
                EXCLUDED.work_department,

            work_site =
                EXCLUDED.work_site,

            work_startdate =
                EXCLUDED.work_startdate,

            work_originalstartdate =
                EXCLUDED.work_originalstartdate,

            personal_birthdate =
                EXCLUDED.personal_birthdate,

            personal_custom_field_1700835733197 =
                EXCLUDED.personal_custom_field_1700835733197,

            identification_custom_field_1741356531645 =
                EXCLUDED.identification_custom_field_1741356531645,

            employee_legalsex =
                EXCLUDED.employee_legalsex,

            home_familystatus =
                EXCLUDED.home_familystatus,

            home_mobilephone =
                EXCLUDED.home_mobilephone,

            home_privateemail =
                EXCLUDED.home_privateemail,

            address_line1 =
                EXCLUDED.address_line1,

            address_line2 =
                EXCLUDED.address_line2,

            address_fulladdress =
                EXCLUDED.address_fulladdress,

            address_city =
                EXCLUDED.address_city,

            address_country =
                EXCLUDED.address_country,

            financial_bankname =
                EXCLUDED.financial_bankname,

            financial_accountnumber =
                EXCLUDED.financial_accountnumber,

            financial_bankaccounttype =
                EXCLUDED.financial_bankaccounttype,

            emergency_firstname =
                EXCLUDED.emergency_firstname,

            emergency_secondname =
                EXCLUDED.emergency_secondname,

            emergency_surname =
                EXCLUDED.emergency_surname,

            emergency_mobilephone =
                EXCLUDED.emergency_mobilephone,

            emergency_phone =
                EXCLUDED.emergency_phone,

            payroll_employment_contract =
                EXCLUDED.payroll_employment_contract,

            payroll_employment_salarypaytype =
                EXCLUDED.payroll_employment_salarypaytype,

            payroll_salary_monthlypayment =
                EXCLUDED.payroll_salary_monthlypayment,

            payroll_salary_payment_currency =
                EXCLUDED.payroll_salary_payment_currency,

            payroll_salary_payfrequency =
                EXCLUDED.payroll_salary_payfrequency,

            raw_json =
                EXCLUDED.raw_json,

            sync_status =
                'SYNCED',

            last_sync_at =
                CURRENT_TIMESTAMP,

            updated_at =
                CURRENT_TIMESTAMP;
    """

    params = {
        "hibob_id": str(hibob_id),

        "root_firstname": get_hibob_field(
            employee,
            "root.firstName",
        ),
        "root_secondname": get_hibob_field(
            employee,
            "root.secondName",
        ),
        "root_surname": get_hibob_field(
            employee,
            "root.surname",
        ),
        "root_email": get_hibob_field(
            employee,
            "root.email",
        ),

        "work_employeeidincompany": get_hibob_field(
            employee,
            "work.employeeIdInCompany",
        ),
        "work_title": get_hibob_field(
            employee,
            "work.title",
        ),
        "work_department": get_hibob_field(
            employee,
            "work.department",
        ),
        "work_site": get_hibob_field(
            employee,
            "work.site",
        ),
        "work_startdate": get_hibob_field(
            employee,
            "work.startDate",
        ),
        "work_originalstartdate": get_hibob_field(
            employee,
            "work.originalStartDate",
        ),

        "personal_birthdate": get_hibob_field(
            employee,
            "personal.birthDate",
        ),
        "personal_birth_city": get_hibob_field(
            employee,
            "personal.custom.field_1700835733197",
        ),

        "identification_number": get_hibob_field(
            employee,
            "identification.custom.field_1741356531645",
        ),

        "employee_legalsex": get_hibob_field(
            employee,
            "employee.legalSex",
        ),
        "home_familystatus": get_hibob_field(
            employee,
            "home.familyStatus",
        ),
        "home_mobilephone": get_hibob_field(
            employee,
            "home.mobilePhone",
        ),
        "home_privateemail": get_hibob_field(
            employee,
            "home.privateEmail",
        ),

        "address_line1": get_hibob_field(
            employee,
            "address.line1",
        ),
        "address_line2": get_hibob_field(
            employee,
            "address.line2",
        ),
        "address_fulladdress": get_hibob_field(
            employee,
            "address.fullAddress",
        ),
        "address_city": get_hibob_field(
            employee,
            "address.city",
        ),
        "address_country": get_hibob_field(
            employee,
            "address.country",
        ),

        "financial_bankname": get_hibob_field(
            employee,
            "financial.bankName",
        ),
        "financial_accountnumber": get_hibob_field(
            employee,
            "financial.accountnumber",
        ),
        "financial_bankaccounttype": get_hibob_field(
            employee,
            "financial.bankAccountType",
        ),

        "emergency_firstname": get_hibob_field(
            employee,
            "emergency.firstName",
        ),
        "emergency_secondname": get_hibob_field(
            employee,
            "emergency.secondName",
        ),
        "emergency_surname": get_hibob_field(
            employee,
            "emergency.surname",
        ),
        "emergency_mobilephone": get_hibob_field(
            employee,
            "emergency.mobilePhone",
        ),
        "emergency_phone": get_hibob_field(
            employee,
            "emergency.phone",
        ),

        "payroll_employment_contract": get_hibob_field(
            employee,
            "payroll.employment.contract",
        ),
        "payroll_employment_salarypaytype": get_hibob_field(
            employee,
            "payroll.employment.salaryPayType",
        ),

        "payroll_salary_monthlypayment": as_json(
            monthly_payment
        ),
        "payroll_salary_payment_currency": salary_currency,
        "payroll_salary_payfrequency": get_hibob_field(
            employee,
            "payroll.salary.payFrequency",
        ),

        "raw_json": as_json(employee),
    }

    with conn.cursor() as cur:
        cur.execute(sql, params)