from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


# Campos mínimos para considerar un registro potencialmente publicable.
# Todavía no significa que Heinsohn lo vaya a aceptar: faltan homologaciones HR.
REQUIRED_FIELDS = [
    "hibob_id",
    "first_name",
    "first_last_name",
    "identification_number",
    "birth_date",
    "start_date",
]


def get_nested(data: dict, path: str, default=None):
    """
    Obtiene un valor dentro de un diccionario usando una ruta tipo:
    personal.birthDate
    payroll.salary.monthlyPayment.value
    """
    current: Any = data

    for key in path.split("."):
        if not isinstance(current, dict):
            return default

        current = current.get(key)

        if current is None:
            return default

    return current


def normalize_raw_json(value: Any) -> dict:
    """
    PostgreSQL normalmente devuelve JSONB como dict.
    También soporta texto JSON por seguridad.
    """
    if isinstance(value, dict):
        return value

    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}

    return {}


def first_available(
    row: dict,
    columns: list[str] | None = None,
    raw_paths: list[str] | None = None,
    default=None,
):
    """
    Busca primero en columnas de hibob_master y luego dentro de raw_json.
    """
    columns = columns or []
    raw_paths = raw_paths or []

    for column in columns:
        value = row.get(column)

        if value not in (None, "", [], {}):
            return value

    raw_json = normalize_raw_json(row.get("raw_json"))

    for path in raw_paths:
        value = get_nested(raw_json, path)

        if value not in (None, "", [], {}):
            return value

    return default


def to_text(value: Any) -> str | None:
    if value is None:
        return None

    if isinstance(value, dict) and "value" in value:
        value = value["value"]

    text = str(value).strip()
    return text or None


def to_date(value: Any) -> date | None:
    if value in (None, ""):
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    text = str(value).strip()

    formats = (
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%d/%m/%Y",
    )

    for date_format in formats:
        try:
            return datetime.strptime(text[:26], date_format).date()
        except ValueError:
            continue

    return None


def to_decimal(value: Any) -> Decimal | None:
    if value in (None, ""):
        return None

    if isinstance(value, dict):
        value = value.get("value")

    if value in (None, ""):
        return None

    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError):
        return None


def extract_monthly_salary(row: dict) -> Decimal | None:
    value = first_available(
        row,
        columns=["payroll_salary_monthlypayment"],
        raw_paths=[
            "payroll.salary.monthlyPayment",
            "/payroll/salary/monthlyPayment.value",
        ],
    )

    return to_decimal(value)


def split_surname(full_surname: Any) -> tuple[str | None, str | None]:
    """
    Separación provisional.

    Ojo: esto no es infalible para apellidos compuestos.
    Conservaremos el apellido completo cuando solo exista un valor.
    """
    surname = to_text(full_surname)

    if not surname:
        return None, None

    parts = surname.split()

    if len(parts) == 1:
        return parts[0], None

    return parts[0], " ".join(parts[1:])


def validate_employee(employee: dict) -> list[str]:
    errors: list[str] = []

    for field in REQUIRED_FIELDS:
        if employee.get(field) in (None, ""):
            errors.append(f"Missing required field: {field}")

    return errors


def map_hibob_to_heinsohn(row: dict) -> dict:
    full_surname = first_available(
        row,
        columns=[
            "root_surname",
            "personal_surname",
        ],
        raw_paths=[
            "surname",
            "root.surname",
            "/root/surname.value",
        ],
    )

    first_last_name, second_last_name = split_surname(full_surname)

    employee = {
        # Identificadores
        "hibob_id": to_text(
            first_available(
                row,
                columns=["hibob_id", "root_id"],
                raw_paths=["id", "/root/id.value"],
            )
        ),
        "employee_id_company": to_text(
            first_available(
                row,
                columns=["work_employeeidincompany"],
                raw_paths=[
                    "work.employeeIdInCompany",
                    "/work/employeeIdInCompany.value",
                ],
            )
        ),

        # Datos personales
        "first_name": to_text(
            first_available(
                row,
                columns=["root_firstname"],
                raw_paths=["firstName", "root.firstName", "/root/firstName.value"],
            )
        ),
        "second_name": to_text(
            first_available(
                row,
                columns=["root_secondname"],
                raw_paths=["secondName", "root.secondName"],
            )
        ),
        "first_last_name": first_last_name,
        "second_last_name": second_last_name,

        "identification_type_hibob": to_text(
            first_available(
                row,
                columns=[
                    "personal_identificationtype",
                    "personal_idtype",
                ],
                raw_paths=[
                    "personal.identificationType",
                    "identification.type",
                ],
            )
        ),
        "identification_type_heinsohn": None,

        "identification_number": to_text(
            first_available(
                row,
                columns=[
                    "personal_identificationnumber",
                    "personal_idnumber",
                    "personal_nationalid",
                ],
                raw_paths=[
                    "personal.identificationNumber",
                    "identification.number",
                    "personal.nationalId",
                ],
            )
        ),

        "gender_hibob": to_text(
            first_available(
                row,
                columns=["personal_gender"],
                raw_paths=["personal.gender", "gender"],
            )
        ),
        "gender_heinsohn": None,

        "birth_date": to_date(
            first_available(
                row,
                columns=["personal_birthdate"],
                raw_paths=["personal.birthDate", "birthDate"],
            )
        ),

        "birth_city_hibob": to_text(
            first_available(
                row,
                columns=["personal_birthcity"],
                raw_paths=["personal.birthCity"],
            )
        ),
        "birth_city_dane": None,

        "address": to_text(
            first_available(
                row,
                columns=[
                    "address_address1",
                    "address_line1",
                    "personal_address",
                ],
                raw_paths=[
                    "address.address1",
                    "address.line1",
                    "address.street",
                ],
            )
        ),

        "residence_city_hibob": to_text(
            first_available(
                row,
                columns=["address_city"],
                raw_paths=["address.city", "/address/city.value"],
            )
        ),
        "residence_city_dane": None,

        "neighborhood": to_text(
            first_available(
                row,
                columns=["address_neighborhood"],
                raw_paths=["address.neighborhood"],
            )
        ),

        "blood_group": to_text(
            first_available(
                row,
                columns=["personal_bloodgroup"],
                raw_paths=["personal.bloodGroup"],
            )
        ),

        "rh_factor": to_text(
            first_available(
                row,
                columns=["personal_rhfactor"],
                raw_paths=["personal.rhFactor"],
            )
        ),

        "marital_status_hibob": to_text(
            first_available(
                row,
                columns=["personal_maritalstatus"],
                raw_paths=["personal.maritalStatus"],
            )
        ),
        "marital_status_heinsohn": None,

        "mobile_phone": to_text(
            first_available(
                row,
                columns=[
                    "personal_mobile",
                    "personal_mobilephone",
                    "root_mobile",
                ],
                raw_paths=[
                    "personal.mobile",
                    "personal.mobilePhone",
                    "mobile",
                ],
            )
        ),

        "corporate_email": to_text(
            first_available(
                row,
                columns=["root_email"],
                raw_paths=["email", "root.email", "/root/email.value"],
            )
        ),

        "personal_email": to_text(
            first_available(
                row,
                columns=["personal_email", "personal_privateemail"],
                raw_paths=["personal.email", "personal.privateEmail"],
            )
        ),

        "emergency_contact_name": to_text(
            first_available(
                row,
                columns=["personal_emergencycontactname"],
                raw_paths=[
                    "personal.emergencyContact.name",
                    "emergencyContact.name",
                ],
            )
        ),

        "emergency_contact_phone": to_text(
            first_available(
                row,
                columns=["personal_emergencycontactphone"],
                raw_paths=[
                    "personal.emergencyContact.phone",
                    "emergencyContact.phone",
                ],
            )
        ),

        # Información laboral
        "job_title_hibob_id": to_text(
            first_available(
                row,
                columns=["work_title"],
                raw_paths=["work.title", "/work/title.value"],
            )
        ),
        "job_title_hibob_name": None,
        "job_title_heinsohn_code": None,

        "payroll_code": None,

        "contract_type_hibob": to_text(
            first_available(
                row,
                columns=["work_contracttype", "employment_contracttype"],
                raw_paths=["work.contractType", "employment.contractType"],
            )
        ),
        "contract_type_heinsohn": None,
        "contract_duration": to_text(
            first_available(
                row,
                columns=["work_contractduration"],
                raw_paths=["work.contractDuration"],
            )
        ),

        "salary_type_hibob": to_text(
            first_available(
                row,
                columns=["payroll_salarytype"],
                raw_paths=["payroll.salaryType", "payroll.salary.type"],
            )
        ),
        "salary_type_heinsohn": None,

        "start_date": to_date(
            first_available(
                row,
                columns=["work_startdate"],
                raw_paths=["work.startDate", "employment.startDate"],
            )
        ),

        "functional_area_code": None,
        "organizational_unit_code": None,
        "position_code": None,
        "third_party_code": None,

        # Pagos
        "payment_method_code": None,

        "bank_hibob": to_text(
            first_available(
                row,
                columns=[
                    "financial_bankname",
                    "payroll_bankname",
                ],
                raw_paths=[
                    "financial.bankName",
                    "payroll.bankName",
                ],
            )
        ),
        "bank_heinsohn_nit": None,

        "bank_account_number": to_text(
            first_available(
                row,
                columns=[
                    "financial_accountnumber",
                    "financial_bankaccountnumber",
                ],
                raw_paths=[
                    "financial.accountNumber",
                    "financial.bankAccountNumber",
                ],
            )
        ),

        "bank_account_type_hibob": to_text(
            first_available(
                row,
                columns=[
                    "financial_bankaccounttype",
                    "financial_accounttype",
                ],
                raw_paths=[
                    "financial.bankAccountType",
                    "financial.accountType",
                ],
            )
        ),
        "bank_account_type_heinsohn": None,

        "currency_code": to_text(
            first_available(
                row,
                columns=["payroll_salary_payment_currency"],
                raw_paths=[
                    "payroll.salary.payment.currency",
                    "payroll.salary.monthlyPayment.currency",
                    "/payroll/salary/payment/currency.value",
                ],
            )
        ),

        # Conceptos
        "monthly_salary": extract_monthly_salary(row),
        "salary_concept_code": None,
        "salary_concept_name": None,
        "allowances_bonuses": [],

        # Contexto HiBob
        "site_hibob": to_text(
            first_available(
                row,
                columns=["work_site"],
                raw_paths=["work.site", "/work/site.value"],
            )
        ),

        "department_hibob_id": to_text(
            first_available(
                row,
                columns=["work_department"],
                raw_paths=["work.department", "/work/department.value"],
            )
        ),
        "department_hibob_name": None,

        "source_last_sync_at": row.get("last_sync_at"),
    }

    validation_errors = validate_employee(employee)

    employee["validation_errors"] = validation_errors
    employee["validation_status"] = "VALID" if not validation_errors else "INVALID"
    employee["is_ready_to_post"] = False
    employee["posting_status"] = "PENDING"

    return employee