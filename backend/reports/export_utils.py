from decimal import Decimal
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from config.spreadsheet_security import sanitize_workbook

from config.pdf_style import FlotishPdf
from reportlab.lib.pagesizes import A4, landscape


DANGEROUS_FORMULA_PREFIXES = (
    "=",
    "+",
    "-",
    "@",
)


def sanitize_spreadsheet_value(value):
    if not isinstance(
        value,
        str,
    ):
        return value

    if value.lstrip().startswith(
        DANGEROUS_FORMULA_PREFIXES
    ):
        return f"'{value}"

    return value


def safe_pdf_text(value):
    if value is None:
        return ""

    return escape(
        str(value)
    )


def format_money(value):
    value = value or Decimal("0.00")

    return f"{value:.2f} zł"


def format_date(value):
    if not value:
        return "-"

    return value.strftime("%d.%m.%Y")


def calculate_service_summary(records):
    records = list(records)

    total_cost = sum(
        (
            record.cost or Decimal("0.00")
            for record in records
        ),
        Decimal("0.00"),
    )

    record_count = len(records)

    average_cost = (
        total_cost / record_count
        if record_count
        else Decimal("0.00")
    )

    most_expensive = None

    if records:
        most_expensive = max(
            records,
            key=lambda record: (
                record.cost or Decimal("0.00")
            ),
        )

    return {
        "records": records,
        "total_cost": total_cost,
        "record_count": record_count,
        "average_cost": average_cost,
        "most_expensive": most_expensive,
    }


def create_service_costs_workbook(
    service_records,
    filters,
):
    summary = calculate_service_summary(
        service_records
    )

    workbook = Workbook()

    summary_sheet = workbook.active
    summary_sheet.title = "Podsumowanie"

    summary_sheet.append(
        [
            "Raport kosztów serwisowych",
            "",
        ]
    )

    summary_sheet["A1"].font = Font(
        bold=True,
        size=16,
    )

    summary_sheet.append(
        [
            "Data od",
            sanitize_spreadsheet_value(filters.get("date_from") or "Wszystkie"),
        ]
    )

    summary_sheet.append(
        [
            "Data do",
            sanitize_spreadsheet_value(filters.get("date_to") or "Wszystkie"),
        ]
    )

    summary_sheet.append(
        [
            "Spółka",
            sanitize_spreadsheet_value(filters.get("company_name") or "Wszystkie"),
        ]
    )

    summary_sheet.append(
        [
            "Oddział",
            sanitize_spreadsheet_value(filters.get("branch") or "Wszystkie"),
        ]
    )

    summary_sheet.append(
        [
            "Pojazd",
            sanitize_spreadsheet_value(filters.get("vehicle_name") or "Wszystkie"),
        ]
    )

    summary_sheet.append([])

    summary_sheet.append(
        [
            "Liczba wpisów serwisowych",
            summary["record_count"],
        ]
    )

    summary_sheet.append(
        [
            "Łączny koszt",
            float(summary["total_cost"]),
        ]
    )

    summary_sheet.append(
        [
            "Średni koszt",
            float(summary["average_cost"]),
        ]
    )

    if summary["most_expensive"]:
        most_expensive = (
            summary["most_expensive"]
        )

        summary_sheet.append(
            [
                "Najdroższy wpis",
                (
                    f"{sanitize_spreadsheet_value(most_expensive.title)} - "
                    f"{most_expensive.cost:.2f} zł"
                ),
            ]
        )

    summary_sheet.column_dimensions["A"].width = 32
    summary_sheet.column_dimensions["B"].width = 45

    details_sheet = workbook.create_sheet(
        "Historia serwisowa"
    )

    headers = [
        "Data",
        "Pojazd",
        "Numer rejestracyjny",
        "Spółka",
        "Oddział",
        "Tytuł",
        "Opis",
        "Przebieg [km]",
        "Koszt [zł]",
    ]

    details_sheet.append(headers)

    for cell in details_sheet[1]:
        cell.font = Font(bold=True)

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    for record in summary["records"]:
        vehicle = record.vehicle

        details_sheet.append(
            [
                record.service_date,
                sanitize_spreadsheet_value(
                    f"{vehicle.brand} {vehicle.model}"
                ),
                sanitize_spreadsheet_value(
                    vehicle.registration_number
                ),
                (
                    sanitize_spreadsheet_value(
                        vehicle.company.name
                    )
                    if vehicle.company
                    else ""
                ),
                sanitize_spreadsheet_value(
                    vehicle.branch or ""
                ),
                sanitize_spreadsheet_value(
                    record.title
                ),
                sanitize_spreadsheet_value(
                    record.description or ""
                ),
                record.mileage,
                float(
                    record.cost
                    or Decimal("0.00")
                ),
            ]
        )

    widths = {
        "A": 15,
        "B": 28,
        "C": 20,
        "D": 28,
        "E": 22,
        "F": 30,
        "G": 45,
        "H": 18,
        "I": 18,
    }

    for column, width in widths.items():
        details_sheet.column_dimensions[
            column
        ].width = width

    details_sheet.freeze_panes = "A2"

    if details_sheet.max_row >= 1:
        details_sheet.auto_filter.ref = (
            details_sheet.dimensions
        )

    return sanitize_workbook(workbook)


def create_service_costs_pdf(service_records, filters):
    summary = calculate_service_summary(service_records)
    report = FlotishPdf(
        title="Flotish - raport kosztów serwisowych",
        heading="KOSZTY SERWISOWE",
        subject="Raport kosztów serwisowych",
        pagesize=landscape(A4),
    )
    report.section("Wybrane filtry")
    report.details([
        ("Zakres dat", f"{filters.get('date_from') or 'bez ograniczenia'} - "
         f"{filters.get('date_to') or 'bez ograniczenia'}"),
        ("Spółka", filters.get("company_name") or "Wszystkie"),
        ("Oddział", filters.get("branch") or "Wszystkie"),
        ("Pojazd", filters.get("vehicle_name") or "Wszystkie"),
    ])
    most_expensive = summary["most_expensive"]
    report.section("Podsumowanie")
    report.details([
        ("Liczba wpisów", str(summary["record_count"])),
        ("Łączny koszt", format_money(summary["total_cost"])),
        ("Średni koszt", format_money(summary["average_cost"])),
        ("Najdroższy wpis", f"{most_expensive.title} ({format_money(most_expensive.cost)})"
         if most_expensive else "Brak"),
    ], cards=True)
    report.section("Historia serwisowa")
    if summary["records"]:
        rows = []
        for record in summary["records"]:
            vehicle = record.vehicle
            rows.append([
                format_date(record.service_date),
                f"{vehicle.brand} {vehicle.model}",
                vehicle.registration_number,
                vehicle.company.name if vehicle.company else "-",
                vehicle.branch or "-",
                record.title,
                f"{record.mileage} km" if record.mileage is not None else "-",
                format_money(record.cost),
            ])
        report.table(["Data", "Pojazd", "Rejestracja", "Spółka", "Oddział", "Naprawa / serwis",
                      "Przebieg", "Koszt"], rows, [25, 39, 30, 43, 34, 54, 27, 28],
                     right_columns=(6, 7))
    else:
        report.text("Brak wpisów serwisowych spełniających wybrane kryteria.")
    return report.build()
