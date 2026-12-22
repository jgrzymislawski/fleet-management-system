"""Regression tests for the six PDF exporters (no database required)."""
import re
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase

from drivers.pdf_utils import create_driver_card_pdf
from reports.alerts_utils import create_alerts_report_pdf
from reports.export_utils import create_service_costs_pdf
from vehicles.alerts_export_utils import create_alerts_pdf
from vehicles.pdf_utils import create_vehicle_card_pdf
from vehicles.statistics_pdf_utils import create_statistics_pdf


class PdfLayoutTests(TestCase):
    def setUp(self):
        day = date(2026, 12, 20)
        self.driver = SimpleNamespace(
            first_name="Jan", last_name="Kowalski", phone_number="500600700",
            hired_at=day, license_number="ABC123", license_categories=["B", "C"],
            license_expiry_date=day, medical_exam_expiry_date=day,
        )
        self.vehicle = SimpleNamespace(
            id=1, brand="Fiat & Syn", model="Panda <test>", registration_number="DW 123AB",
            vin="ZFA00000000012345", year=2025, fuel_type="petrol", mileage=42850,
            get_vehicle_type_display=lambda: "Samochód osobowy",
            get_fuel_type_display=lambda: "Benzyna", get_status_display=lambda: "Aktywny",
            branch="Wrocław", company=SimpleNamespace(name="Firma & Spółka"),
            driver=self.driver, driver_name="", inspection_expiry_date=day,
            insurance_expiry_date=day,
        )
        self.assignment = SimpleNamespace(
            driver=self.driver, driver_name="", vehicle=self.vehicle, vehicle_id=1,
            start_date=day, end_date=None, is_active=True,
            notes="Uwagi <b>tekst</b> & dalsza część",
        )
        self.record = SimpleNamespace(
            vehicle=self.vehicle, vehicle_id=1, title="Naprawa <b>test</b>",
            description="Wymiana oleju & filtrów\nDrugi wiersz",
            service_date=day, mileage=41200, cost=Decimal("650.00"),
        )
        self.document = SimpleNamespace(
            get_document_type_display=lambda: "Polisa OC",
            document_number="OC/2026/123", issue_date=day, expiry_date=day,
            cost=Decimal("890.00"), notes="A < B & C",
        )
        self.alert = {
            "category": "vehicle", "name": "Fiat <Panda>", "secondary": "DW 123AB",
            "type": "Polisa OC", "date": day, "status": "Po terminie", "days_left": -1,
            "days_text": "2 dni po terminie", "company_name": "Firma & Spółka",
            "branch": "Wrocław",
        }

    def assert_pdf(self, stream, minimum_pages=1):
        self.assertEqual(stream.tell(), 0)
        data = stream.getvalue()
        self.assertTrue(data.startswith(b"%PDF-"))
        self.assertGreaterEqual(len(re.findall(rb"/Type\s*/Page\b", data)), minimum_pages)

    def test_all_six_reports_with_data_and_empty_lists(self):
        for populated in (True, False):
            records = [self.record] if populated else []
            documents = [self.document] if populated else []
            assignments = [self.assignment] if populated else []
            alerts = [self.alert] if populated else []
            vehicles = [self.vehicle] if populated else []
            generators = (
                ("vehicle", lambda: create_vehicle_card_pdf(self.vehicle, records, documents, assignments)),
                ("driver", lambda: create_driver_card_pdf(self.driver, assignments)),
                ("statistics", lambda: create_statistics_pdf(vehicles, records)),
                ("alerts", lambda: create_alerts_pdf(alerts, "Wszystkie")),
                ("alert_report", lambda: create_alerts_report_pdf(alerts, {})),
                ("service_costs", lambda: create_service_costs_pdf(records, {})),
            )
            for name, generate in generators:
                with self.subTest(report=name, populated=populated):
                    self.assert_pdf(generate())

    def test_long_tables_span_multiple_pages(self):
        records = [self.record] * 100
        alerts = [self.alert] * 100
        self.assert_pdf(create_vehicle_card_pdf(self.vehicle, records, [], []), 2)
        self.assert_pdf(create_statistics_pdf([self.vehicle], records), 2)
        self.assert_pdf(create_service_costs_pdf(records, {}), 2)
        self.assert_pdf(create_alerts_pdf(alerts, "Wszystkie"), 2)
        self.assert_pdf(create_alerts_report_pdf(alerts, {}), 2)
        self.assert_pdf(create_driver_card_pdf(self.driver, [self.assignment] * 100), 2)

    def test_restricted_exports_do_not_read_private_fields(self):
        # If the renderer reads these attributes despite the access flags, it raises.
        del self.driver.medical_exam_expiry_date
        self.assert_pdf(create_driver_card_pdf(self.driver, [], include_medical=False))
        del self.vehicle.driver
        del self.vehicle.driver_name
        self.assert_pdf(create_vehicle_card_pdf(
            self.vehicle, [], [], [object()], include_drivers=False,
        ))

    def test_long_text_is_wrapped_and_can_split_across_pages(self):
        self.record.description = "Długi opis naprawy <i>tekst</i> " * 400
        self.assert_pdf(create_vehicle_card_pdf(self.vehicle, [self.record], [], []), 2)
