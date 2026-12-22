
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from config.spreadsheet_security import sanitize_workbook

from config.pdf_style import FlotishPdf


def create_alerts_workbook(alerts):
    workbook = Workbook()

    worksheet = workbook.active
    worksheet.title = "Wymagają uwagi"

    headers = [
        "Kategoria",
        "Pojazd / kierowca",
        "Dodatkowe informacje",
        "Typ alertu",
        "Termin",
        "Status",
    ]

    worksheet.append(headers)

    for cell in worksheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    for alert in alerts:
        worksheet.append(
            [
                (
                    "Kierowca"
                    if alert["category"] == "driver"
                    else "Pojazd"
                ),
                alert["name"],
                alert["secondary"],
                alert["type"],
                alert["date"],
                alert["status"],
            ]
        )

    widths = {
        "A": 18,
        "B": 30,
        "C": 25,
        "D": 30,
        "E": 16,
        "F": 22,
    }

    for column, width in widths.items():
        worksheet.column_dimensions[column].width = width

    worksheet.freeze_panes = "A2"

    worksheet.auto_filter.ref = worksheet.dimensions

    return sanitize_workbook(workbook)


def create_alerts_pdf(alerts, filter_name):
    report = FlotishPdf(
        title="Flotish - wymagają uwagi",
        heading="TERMINY",
        subject="Wymagają uwagi",
    )
    report.details([
        ("Kategoria", filter_name),
        ("Liczba alertów", str(len(alerts))),
    ], cards=True)
    report.section("Alerty")
    if alerts:
        rows = [
            [
                "Kierowca" if alert["category"] == "driver" else "Pojazd",
                report.multiline(alert["name"], alert["secondary"]),
                alert["type"],
                alert["date"].strftime("%d.%m.%Y"),
                alert["status"],
            ]
            for alert in alerts
        ]
        report.table(["Kategoria", "Pojazd / kierowca", "Typ", "Termin", "Status"], rows,
                     [25, 54, 42, 27, 30])
    else:
        report.text("Brak terminów wymagających uwagi.")
    report.text("Raport obejmuje terminy po terminie oraz wygasające w ciągu 30 dni.")
    return report.build()
