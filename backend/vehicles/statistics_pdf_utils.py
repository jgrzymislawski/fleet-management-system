from decimal import Decimal

from config.pdf_style import FlotishPdf, register_fonts


def format_money(value):
    value = Decimal(value or 0)

    formatted = f"{value:,.2f}".replace(",", " ")

    return f"{formatted} zł"


def format_date(value):
    if not value:
        return "Nie podano"

    return value.strftime("%d.%m.%Y")


def create_statistics_pdf(vehicles, service_records):
    vehicles = list(vehicles)
    service_records = list(service_records)
    total_cost = sum((record.cost for record in service_records), Decimal("0"))
    record_count = len(service_records)
    average_cost = total_cost / record_count if record_count else Decimal("0")
    most_expensive = max(service_records, key=lambda record: record.cost) if service_records else None

    report = FlotishPdf(
        title="Flotish - raport statystyczny",
        heading="STATYSTYKI",
        subject="Raport statystyczny",
    )
    report.section("Podsumowanie")
    report.details([
        ("Liczba pojazdów", str(len(vehicles))),
        ("Liczba napraw / serwisów", str(record_count)),
        ("Łączny koszt serwisów", format_money(total_cost)),
        ("Średni koszt serwisu", format_money(average_cost)),
        ("Najdroższa naprawa",
         f"{most_expensive.title} - {format_money(most_expensive.cost)}" if most_expensive else "Brak danych"),
    ], cards=True)
    report.section("Statystyki według pojazdów")
    rows = []
    for vehicle in vehicles:
        vehicle_records = [record for record in service_records if record.vehicle_id == vehicle.id]
        vehicle_cost = sum((record.cost for record in vehicle_records), Decimal("0"))
        rows.append([
            f"{vehicle.brand} {vehicle.model}", vehicle.registration_number,
            str(len(vehicle_records)), format_money(vehicle_cost),
        ])
    if rows:
        report.table(["Pojazd", "Rejestracja", "Liczba napraw", "Łączny koszt"], rows,
                     [62, 40, 35, 40], right_columns=(2, 3))
    else:
        report.text("Brak pojazdów w raporcie.")

    report.section("Historia napraw uwzględniona w raporcie")
    if service_records:
        rows = [
            [f"{record.vehicle.brand} {record.vehicle.model}", record.title,
             format_date(record.service_date), format_money(record.cost)]
            for record in service_records
        ]
        report.table(["Pojazd", "Naprawa", "Data", "Koszt"], rows, [55, 67, 28, 28],
                     right_columns=(3,))
    else:
        report.text("Brak historii napraw dla wybranych pojazdów.")
    return report.build()
