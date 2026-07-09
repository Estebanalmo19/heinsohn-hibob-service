import os
import sys
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.postgres import get_connection


OUTPUT_FILE = "output/hibob_colombia_review.xlsx"


def main():
    conn = get_connection()

    query = """
        SELECT
            hibob_id,
            work_employeeidincompany AS employee_id,
            root_firstname AS first_name,
            root_surname AS surname,
            root_email AS email,
            work_site,
            work_department,
            work_title,
            work_startdate,
            address_city,
            payroll_salary_payment_currency,
            sync_status,
            last_sync_at
        FROM heinsohn.hibob_master
        ORDER BY root_firstname, root_surname;
    """

    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        headers = [desc[0] for desc in cur.description]

    conn.close()

    review_headers = [
        "post_to_heinsohn",
        "hr_validation_status",
        "hr_comments",
    ]

    wb = Workbook()
    ws = wb.active
    ws.title = "HR Review"

    final_headers = review_headers + headers
    ws.append(final_headers)

    for row in rows:
        ws.append(["", "Pending Review", ""] + list(row))

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.freeze_panes = "A2"

    validation_yes_no = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True)
    validation_status = DataValidation(
        type="list",
        formula1='"Pending Review,Approved,Rejected,Needs Correction"',
        allow_blank=False,
    )

    ws.add_data_validation(validation_yes_no)
    ws.add_data_validation(validation_status)

    max_row = ws.max_row

    validation_yes_no.add(f"A2:A{max_row}")
    validation_status.add(f"B2:B{max_row}")

    table_ref = f"A1:{ws.cell(row=1, column=ws.max_column).column_letter}{max_row}"
    table = Table(displayName="HibobColombiaReview", ref=table_ref)

    style = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )

    table.tableStyleInfo = style
    ws.add_table(table)

    widths = {
        "A": 18,
        "B": 22,
        "C": 35,
        "D": 26,
        "E": 14,
        "F": 22,
        "G": 22,
        "H": 35,
        "I": 24,
        "J": 18,
        "K": 18,
        "L": 18,
        "M": 18,
        "N": 18,
        "O": 18,
        "P": 22,
    }

    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    os.makedirs("output", exist_ok=True)
    wb.save(OUTPUT_FILE)

    print(f"Excel generado: {OUTPUT_FILE}")
    print(f"Registros exportados: {len(rows)}")


if __name__ == "__main__":
    main()