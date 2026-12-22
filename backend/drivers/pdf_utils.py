from config.pdf_style import FlotishPdf, register_fonts


def format_date(value):
    if not value:
        return "Nie podano"

    return value.strftime("%d.%m.%Y")


def get_categories(driver):
    categories = driver.license_categories or []

    if not categories:
        return "Nie podano"

    return ", ".join(categories)


def get_vehicle_name(assignment):
    vehicle = assignment.vehicle

    return (
        f"{vehicle.brand} {vehicle.model}"
    )


def create_driver_card_pdf(driver, assignments, *, include_medical=True):
    assignments = list(assignments)
    active_assignments = [assignment for assignment in assignments if assignment.is_active]
    historical_assignments = [assignment for assignment in assignments if not assignment.is_active]
    unique_vehicle_ids = {assignment.vehicle_id for assignment in assignments}
    name = f"{driver.first_name} {driver.last_name}"
    report = FlotishPdf(
        title=f"Karta kierowcy - {name}",
        heading="KARTA KIEROWCY",
        subject=name,
    )
    report.section("Dane kierowcy")
    report.details([
        ("Imię", driver.first_name),
        ("Nazwisko", driver.last_name),
        ("Numer telefonu", driver.phone_number or "Nie podano"),
        ("Data zatrudnienia", format_date(driver.hired_at)),
        ("Numer prawa jazdy", driver.license_number or "Nie podano"),
        ("Kategorie", get_categories(driver)),
    ])
    report.section("Terminy")
    report.details([
        ("Prawo jazdy ważne do", format_date(driver.license_expiry_date)),
        ("Badania ważne do",
         format_date(driver.medical_exam_expiry_date) if include_medical else "Brak uprawnień"),
    ], cards=True)
    report.section("Podsumowanie")
    report.details([
        ("Aktualnie przypisane pojazdy", str(len(active_assignments))),
        ("Pojazdy w historii", str(len(unique_vehicle_ids))),
        ("Zakończone przypisania", str(len(historical_assignments))),
    ], cards=True)
    report.section("Aktualnie przypisane pojazdy")
    if active_assignments:
        rows = [
            [get_vehicle_name(assignment), assignment.vehicle.registration_number,
             format_date(assignment.start_date)]
            for assignment in active_assignments
        ]
        report.table(["Pojazd", "Numer rejestracyjny", "Od"], rows, [70, 58, 48])
    else:
        report.text("Kierowca nie ma aktualnie przypisanego pojazdu.")

    report.section("Historia pojazdów")
    if assignments:
        rows = [
            [get_vehicle_name(assignment), assignment.vehicle.registration_number,
             format_date(assignment.start_date),
             format_date(assignment.end_date) if assignment.end_date else "Obecnie",
             assignment.notes or ""]
            for assignment in assignments
        ]
        report.table(["Pojazd", "Rejestracja", "Od", "Do", "Uwagi"], rows, [42, 34, 26, 26, 48])
    else:
        report.text("Brak historii przypisań pojazdów.")
    return report.build()
