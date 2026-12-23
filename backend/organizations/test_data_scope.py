from datetime import date
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import override_settings
from openpyxl import load_workbook
from rest_framework.test import APITestCase
from config.jwt_sessions import SessionRefreshToken

from drivers.models import Driver
from organizations.models import Company, CompanyAccess, Organization, OrganizationMembership
from vehicles.models import Vehicle


@override_settings(SECURE_SSL_REDIRECT=False)
class DataScopeTests(APITestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Scope test")
        self.company = Company.objects.create(organization=self.organization, name="Scope company")
        self.user = User.objects.create_user(username="scope_member", password="ScopeTestPassword123!")
        self.membership = OrganizationMembership.objects.create(
            user=self.user, organization=self.organization, role="member", driver_access="vehicles",
        )
        CompanyAccess.objects.create(membership=self.membership, company=self.company, role="editor")
        self.driver = Driver.objects.create(
            organization=self.organization, first_name="Sensitive", last_name="Driver",
            medical_exam_expiry_date=date(2028, 1, 2),
        )
        self.vehicle = Vehicle.objects.create(
            organization=self.organization, company=self.company, brand="Ford", model="Focus",
            registration_number="SCOPE123", year=2020, driver=self.driver,
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {SessionRefreshToken.for_user(self.user).access_token}")
        self.vehicle_url = f"/api/vehicles/{self.vehicle.pk}/"
        self.driver_url = f"/api/drivers/{self.driver.pk}/"

    def set_scope(self, scope, medical=False):
        self.membership.driver_access = scope
        self.membership.can_view_medical_dates = medical
        self.membership.save(update_fields=["driver_access", "can_view_medical_dates"])

    def test_vehicle_only_denies_driver_endpoints(self):
        for path in ["/api/drivers/", self.driver_url, self.driver_url + "card-pdf/", "/api/driver-assignments/", "/api/drivers/import-template/"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)
        for path in ["/api/drivers/export/", "/api/drivers/import/", "/api/drivers/bulk-update/", "/api/driver-assignments/"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.post(path, {}, format="json").status_code, 403)

    def test_vehicle_only_cannot_read_or_change_assignment(self):
        response = self.client.get(self.vehicle_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("driver", response.data)
        self.assertNotIn("driver_name", response.data)
        response = self.client.patch(self.vehicle_url, {"driver": None}, format="json")
        self.assertEqual(response.status_code, 403)
        response = self.client.patch(self.vehicle_url, {"mileage": 200}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.driver_id, self.driver.pk)
        self.assertEqual(self.vehicle.mileage, 200)

    def test_vehicle_export_does_not_expose_driver(self):
        response = self.client.post("/api/vehicles/export/", {"vehicle_ids": [self.vehicle.pk]}, format="json")
        self.assertEqual(response.status_code, 200)
        sheet = load_workbook(BytesIO(response.content)).active
        self.assertNotIn("Sensitive Driver", str(list(sheet.values)))
        self.assertIsNone(sheet["L2"].value)

    @patch("vehicles.views.create_vehicle_card_pdf", return_value=BytesIO(b"test pdf"))
    def test_vehicle_pdf_redaction_arguments(self, create_pdf):
        response = self.client.get(self.vehicle_url + "card-pdf/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(create_pdf.call_args.kwargs["include_drivers"])
        self.assertEqual(create_pdf.call_args.kwargs["assignments"], [])

    def test_driver_scope_without_medical_access(self):
        self.set_scope("all")
        response = self.client.get(self.driver_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("medical_exam_expiry_date", response.data)
        self.assertEqual(self.client.get("/api/drivers/?ordering=medical_exam_expiry_date").status_code, 403)
        response = self.client.post("/api/drivers/export/", {"driver_ids": [self.driver.pk]}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(load_workbook(BytesIO(response.content)).active["F2"].value)

    @patch("drivers.views.create_driver_card_pdf", return_value=BytesIO(b"test pdf"))
    def test_driver_pdf_redaction_arguments(self, create_pdf):
        self.set_scope("all")
        response = self.client.get(self.driver_url + "card-pdf/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(create_pdf.call_args.kwargs["include_medical"])

    def test_scope_revocation_works_with_same_token(self):
        self.set_scope("all", True)
        response = self.client.get(self.driver_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["medical_exam_expiry_date"], "2028-01-02")
        self.set_scope("vehicles", False)
        self.assertEqual(self.client.get(self.driver_url).status_code, 403)
        self.assertEqual(self.client.get(self.vehicle_url).status_code, 200)

    def test_inactive_organization_rejects_existing_token(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])
        for path in ["/api/auth/me/", self.vehicle_url, self.driver_url, "/api/driver-assignments/", "/api/alerts/"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)

    def test_admin_has_full_access_even_if_scope_values_are_false(self):
        self.membership.role = "admin"
        self.membership.save(update_fields=["role"])
        response = self.client.get(self.driver_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["medical_exam_expiry_date"], "2028-01-02")

    def test_admin_can_change_scope_and_medical_flag(self):
        from rest_framework.test import APIClient
        administrator = User.objects.create_user(username="scope_admin", password="ScopeAdminPassword123!")
        OrganizationMembership.objects.create(user=administrator, organization=self.organization, role="admin")
        admin_client = APIClient()
        admin_client.credentials(HTTP_AUTHORIZATION=f"Bearer {SessionRefreshToken.for_user(administrator).access_token}")
        url = f"/api/admin/users/{self.membership.pk}/"
        response = admin_client.patch(url, {"driver_access": "all", "can_view_medical_dates": True}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.driver_access, "all")
        self.assertTrue(self.membership.can_view_medical_dates)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["driver_access"], "all")
        self.assertTrue(response.data["can_view_medical_dates"])
        response = admin_client.patch(url, {"driver_access": "vehicles", "can_view_medical_dates": True}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.membership.refresh_from_db()
        self.assertFalse(self.membership.can_view_medical_dates)

    def test_new_member_defaults_to_vehicle_scope(self):
        another_user = User.objects.create_user(username="scope_new_member")
        membership = OrganizationMembership.objects.create(user=another_user, organization=self.organization)
        self.assertEqual(membership.driver_access, "vehicles")
        self.assertFalse(membership.can_view_medical_dates)
