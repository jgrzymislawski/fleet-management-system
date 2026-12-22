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

    stripped_value = value.lstrip()

    if stripped_value.startswith(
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


def format_date(value):
    if not value:
        return "-"

    return value.strftime("%d.%m.%Y")


def get_category_name(category):
    if category == "vehicle":
        return "Pojazd"

    if category == "driver":
        return "Kierowca"

    return category


def calculate_alert_summary(alerts):
    expired = 0
    within_7_days = 0
    within_30_days = 0

    for alert in alerts:
        days_left = alert["days_left"]

        if days_left < 0:
            expired += 1

        elif days_left <= 7:
            within_7_days += 1

        elif days_left <= 30:
            within_30_days += 1

    return {
        "total": len(alerts),
        "expired": expired,
        "within_7_days": within_7_days,
        "within_30_days": within_30_days,
    }


def create_alerts_report_workbook(
    alerts,
    filters,
):
    summary = calculate_alert_summary(
        alerts
    )

    workbook = Workbook()

    summary_sheet = workbook.active
    summary_sheet.title = "Podsumowanie"

    summary_sheet.append(
        [
            "Raport terminów i alertów",
            "",
        ]
    )

    summary_sheet["A1"].font = Font(
        bold=True,
        size=16,
    )

    summary_sheet.append([])

    summary_sheet.append(
        [
            "Kategoria",
            sanitize_spreadsheet_value(
                filters.get("category_name")
                or "Wszystkie"
            ),
        ]
    )

    summary_sheet.append(
        [
            "Pilność",
            sanitize_spreadsheet_value(
                filters.get("status_name")
                or "Wszystkie"
            ),
        ]
    )

    summary_sheet.append(
        [
            "Spółka",
            sanitize_spreadsheet_value(
                filters.get("company_name")
                or "Wszystkie"
            ),
        ]
    )

    summary_sheet.append(
        [
            "Oddział",
            sanitize_spreadsheet_value(
                filters.get("branch")
                or "Wszystkie"
            ),
        ]
    )

    summary_sheet.append(
        [
            "Pojazd",
            sanitize_spreadsheet_value(
                filters.get("vehicle_name")
                or "Wszystkie"
            ),
        ]
    )

    summary_sheet.append([])

    summary_sheet.append(
        [
            "Wszystkie alerty",
            summary["total"],
        ]
    )

    summary_sheet.append(
        [
            "Po terminie",
            summary["expired"],
        ]
    )

    summary_sheet.append(
        [
            "Wygasa w ciągu 7 dni",
            summary["within_7_days"],
        ]
    )

    summary_sheet.append(
        [
            "Wygasa za 8-30 dni",
            summary["within_30_days"],
        ]
    )

    summary_sheet.column_dimensions[
        "A"
    ].width = 32

    summary_sheet.column_dimensions[
        "B"
    ].width = 45

    details_sheet = workbook.create_sheet(
        "Alerty"
    )

    headers = [
        "Kategoria",
        "Obiekt",
        "Dodatkowe informacje",
        "Typ alertu",
        "Termin",
        "Pozostało / po terminie",
        "Status",
        "Spółka",
        "Oddział",
    ]

    details_sheet.append(
        headers
    )

    for cell in details_sheet[1]:
        cell.font = Font(
            bold=True
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    for alert in alerts:
        details_sheet.append(
            [
                get_category_name(
                    alert["category"]
                ),
                sanitize_spreadsheet_value(
                    alert["name"]
                ),
                sanitize_spreadsheet_value(
                    alert["secondary"]
                ),
                sanitize_spreadsheet_value(
                    alert["type"]
                ),
                alert["date"],
                sanitize_spreadsheet_value(
                    alert["days_text"]
                ),
                sanitize_spreadsheet_value(
                    alert["status"]
                ),
                sanitize_spreadsheet_value(
                    alert.get(
                        "company_name"
                    ) or ""
                ),
                sanitize_spreadsheet_value(
                    alert.get(
                        "branch"
                    ) or ""
                ),
            ]
        )

    widths = {
        "A": 16,
        "B": 28,
        "C": 24,
        "D": 30,
        "E": 16,
        "F": 24,
        "G": 22,
        "H": 28,
        "I": 22,
    }

    for (
        column,
        width,
    ) in widths.items():
        details_sheet.column_dimensions[
            column
        ].width = width

    details_sheet.freeze_panes = (
        "A2"
    )

    if details_sheet.max_row >= 1:
        details_sheet.auto_filter.ref = (
            details_sheet.dimensions
        )

    return sanitize_workbook(workbook)


def create_alerts_report_pdf(alerts, filters):
    summary = calculate_alert_summary(alerts)
    report = FlotishPdf(
        title="Flotish - raport terminów i alertów",
        heading="TERMINY I ALERTY",
        subject="Raport terminów i alertów",
        pagesize=landscape(A4),
    )
    report.section("Wybrane filtry")
    report.details([
        ("Kategoria", filters.get("category_name") or "Wszystkie"),
        ("Pilność", filters.get("status_name") or "Wszystkie"),
        ("Spółka", filters.get("company_name") or "Wszystkie"),
        ("Oddział", filters.get("branch") or "Wszystkie"),
        ("Pojazd", filters.get("vehicle_name") or "Wszystkie"),
    ])
    report.section("Podsumowanie")
    report.details([
        ("Wszystkie", str(summary["total"])),
        ("Po terminie", str(summary["expired"])),
        ("Do 7 dni", str(summary["within_7_days"])),
        ("8-30 dni", str(summary["within_30_days"])),
    ], cards=True)
    report.section("Alerty")
    if alerts:
        rows = [
            [
                get_category_name(alert["category"]),
                report.multiline(alert["name"], alert["secondary"]),
                alert["type"],
                format_date(alert["date"]),
                alert["days_text"],
                alert.get("company_name") or "-",
                alert.get("branch") or "-",
            ]
            for alert in alerts
        ]
        report.table(["Kategoria", "Obiekt", "Typ", "Termin", "Pozostało", "Spółka", "Oddział"],
                     rows, [24, 48, 48, 27, 38, 46, 36])
    else:
        report.text("Brak alertów spełniających wybrane kryteria.")
    return report.build()
