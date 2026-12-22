from config.pdf_style import FlotishPdf, register_fonts


def format_date(value):
    if not value:
        return "Nie podano"

    return value.strftime("%d.%m.%Y")


def format_money(value):
    if value is None:
        return "Nie podano"

    return f"{value:.2f} zł"


def format_mileage(value):
    if value is None:
        return "Nie podano"

    return f"{value:,}".replace(",", " ") + " km"


def get_driver_name(vehicle):
    if vehicle.driver:
        return (
            f"{vehicle.driver.first_name} "
            f"{vehicle.driver.last_name}"
        )

    if vehicle.driver_name:
        return vehicle.driver_name

    return "Brak przypisanego kierowcy"


def get_assignment_driver_name(assignment):
    if assignment.driver:
        return (
            f"{assignment.driver.first_name} "
            f"{assignment.driver.last_name}"
        )

    if assignment.driver_name:
        return assignment.driver_name

    return "Nieznany kierowca"


def create_vehicle_card_pdf(
    vehicle,
    service_records,
    documents,
    assignments,
    *,
    include_drivers=True,
):
    report = FlotishPdf(
        title=f"Karta pojazdu - {vehicle.registration_number}",
        heading="KARTA POJAZDU",
        subject=f"{vehicle.brand} {vehicle.model}",
        subtitle=vehicle.registration_number,
    )
    report.section("Dane pojazdu")
    report.details([
        ("Marka", vehicle.brand),
        ("Model", vehicle.model),
        ("VIN", vehicle.vin or "Nie podano"),
        ("Rok produkcji", str(vehicle.year)),
        ("Typ pojazdu", vehicle.get_vehicle_type_display()),
        ("Rodzaj paliwa", vehicle.get_fuel_type_display() if vehicle.fuel_type else "Nie podano"),
        ("Przebieg", format_mileage(vehicle.mileage)),
        ("Status", vehicle.get_status_display()),
        ("Oddział", vehicle.branch or "Nie podano"),
        ("Spółka", vehicle.company.name if vehicle.company else "Bez przypisanej spółki"),
        ("Kierowca", get_driver_name(vehicle) if include_drivers else "Brak uprawnień"),
    ])
    report.section("Terminy")
    report.details([
        ("Przegląd techniczny", format_date(vehicle.inspection_expiry_date)),
        ("Polisa OC", format_date(vehicle.insurance_expiry_date)),
    ], cards=True)

    report.section("Historia przypisań kierowców")
    if not include_drivers:
        report.text("Brak uprawnień do historii przypisań.")
    elif assignments:
        rows = [
            [
                get_assignment_driver_name(assignment),
                format_date(assignment.start_date),
                format_date(assignment.end_date) if assignment.end_date else "Obecnie",
                assignment.notes or "",
            ]
            for assignment in assignments
        ]
        report.table(["Kierowca", "Od", "Do", "Uwagi"], rows, [45, 27, 27, 77])
    else:
        report.text("Brak historii przypisań kierowców.")

    report.section("Historia napraw")
    if service_records:
        rows = []
        total_service_cost = 0
        for record in service_records:
            total_service_cost += record.cost
            title = (
                report.multiline(record.title, record.description)
                if record.description else record.title
            )
            rows.append([
                format_date(record.service_date),
                title,
                format_mileage(record.mileage),
                format_money(record.cost),
            ])
        report.table(["Data", "Naprawa", "Przebieg", "Koszt"], rows, [27, 91, 32, 28],
                     right_columns=(2, 3))
        report.text(
            f"Łączny koszt napraw i serwisów: {format_money(total_service_cost)}",
            bold=True, right=True,
        )
    else:
        report.text("Brak wpisów w historii napraw.")

    report.section("Dokumenty pojazdu")
    if documents:
        rows = [
            [
                item.get_document_type_display(),
                item.document_number or "Brak",
                format_date(item.issue_date),
                format_date(item.expiry_date),
                format_money(item.cost) if item.cost is not None else "Brak",
            ]
            for item in documents
        ]
        report.table(["Typ", "Numer", "Wystawiono", "Ważny do", "Koszt"], rows,
                     [42, 45, 31, 31, 29], right_columns=(4,))
        for item in documents:
            if item.notes:
                report.text(f"{item.get_document_type_display()} - notatki: {item.notes}")
    else:
        report.text("Brak dokumentów dla tego pojazdu.")

    return report.build()
