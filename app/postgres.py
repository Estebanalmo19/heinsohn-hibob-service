import json
import os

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
            cur.execute("SELECT current_database(), current_user;")
            return cur.fetchone()
    finally:
        conn.close()


def upsert_hibob_employee(conn, employee: dict):
    hibob_id = employee.get("id")

    if not hibob_id:
        raise ValueError("Employee does not have HiBob id")

    work = employee.get("work", {})
    address = employee.get("address", {})
    payroll_salary = employee.get("payroll", {}).get("salary", {})
    monthly_payment = payroll_salary.get("monthlyPayment", {})

    sql = """
        INSERT INTO heinsohn.hibob_master (
            hibob_id,
            root_firstname,
            root_surname,
            root_email,
            work_employeeidincompany,
            work_title,
            work_department,
            work_site,
            work_startdate,
            address_city,
            payroll_salary_monthlypayment,
            payroll_salary_payment_currency,
            raw_json,
            sync_status,
            last_sync_at,
            updated_at
        )
        VALUES (
            %(hibob_id)s,
            %(first_name)s,
            %(surname)s,
            %(email)s,
            %(employee_id_in_company)s,
            %(work_title)s,
            %(work_department)s,
            %(work_site)s,
            %(work_start_date)s,
            %(address_city)s,
            %(salary_value)s,
            %(salary_currency)s,
            %(raw_json)s,
            'SYNCED',
            CURRENT_TIMESTAMP,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (hibob_id)
        DO UPDATE SET
            root_firstname = EXCLUDED.root_firstname,
            root_surname = EXCLUDED.root_surname,
            root_email = EXCLUDED.root_email,
            work_employeeidincompany = EXCLUDED.work_employeeidincompany,
            work_title = EXCLUDED.work_title,
            work_department = EXCLUDED.work_department,
            work_site = EXCLUDED.work_site,
            work_startdate = EXCLUDED.work_startdate,
            address_city = EXCLUDED.address_city,
            payroll_salary_monthlypayment = EXCLUDED.payroll_salary_monthlypayment,
            payroll_salary_payment_currency = EXCLUDED.payroll_salary_payment_currency,
            raw_json = EXCLUDED.raw_json,
            sync_status = 'SYNCED',
            last_sync_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP;
    """

    params = {
        "hibob_id": hibob_id,
        "first_name": employee.get("firstName"),
        "surname": employee.get("surname"),
        "email": employee.get("email"),
        "employee_id_in_company": work.get("employeeIdInCompany"),
        "work_title": work.get("title"),
        "work_department": work.get("department"),
        "work_site": work.get("site"),
        "work_start_date": work.get("startDate"),
        "address_city": address.get("city"),
        "salary_value": json.dumps(monthly_payment, ensure_ascii=False),
        "salary_currency": monthly_payment.get("currency"),
        "raw_json": json.dumps(employee, ensure_ascii=False),
    }

    with conn.cursor() as cur:
        cur.execute(sql, params)