"""Run only via fixture.cjs, in the isolated local backend container."""
import os
import re
import json

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
from organizations.models import Organization, Company, OrganizationMembership, CompanyAccess
from vehicles.models import Vehicle, VehicleDocument
from drivers.models import Driver


def main():
    if not settings.DEBUG:
        raise RuntimeError("E2E fixtures require DEBUG=True")
    if settings.EMAIL_BACKEND != "django.core.mail.backends.console.EmailBackend":
        raise RuntimeError("E2E fixtures require the console email backend")
    if settings.DATABASES["default"]["HOST"] != "db":
        raise RuntimeError("E2E fixtures require the local Compose database")

    # payload is set by the host-side fixture helper before this script runs.
    run_id = payload["runId"]
    if not re.fullmatch(r"[a-f0-9]{24}", run_id):
        raise ValueError("Invalid fixture identifier")
    org_a_name = f"Flotish E2E {run_id} A"
    org_b_name = f"Flotish E2E {run_id} B"
    admin_name = f"pw-{run_id}-admin"
    member_name = f"pw-{run_id}-member"
    User = get_user_model()
    if payload["action"] == "cleanup":
        with transaction.atomic():
            users = User.objects.filter(
                username__in=[admin_name, member_name],
                organization_membership__organization__name=org_a_name,
            )
            OutstandingToken.objects.filter(user_id__in=users.values("pk")).delete()
            users.delete()
            Organization.objects.filter(name__in=[org_a_name, org_b_name]).delete()
        # A document record can be removed while its uploaded file remains in storage.
        # Delete only the exact synthetic file reserved by this random test run.
        upload_name = f"vehicle_documents/flotish-pw-{run_id}.png"
        storage = VehicleDocument._meta.get_field("file").storage
        if not VehicleDocument.objects.filter(file=upload_name).exists():
            if storage.exists(upload_name):
                storage.delete(upload_name)
        print("E2E_FIXTURE:" + json.dumps({"cleaned": True}))
        return

    if payload["action"] != "setup":
        raise ValueError("Invalid fixture action")
    with transaction.atomic():
        if Organization.objects.filter(name__in=[org_a_name, org_b_name]).exists():
            raise RuntimeError("Fixture collision")
        if User.objects.filter(username__in=[admin_name, member_name]).exists():
            raise RuntimeError("Fixture user collision")
        org_a = Organization.objects.create(name=org_a_name)
        org_b = Organization.objects.create(name=org_b_name)
        company_a = Company.objects.create(organization=org_a, name="E2E Company A")
        company_b = Company.objects.create(organization=org_b, name="E2E Company B")
        admin = User.objects.create_user(
            username=admin_name,
            email=f"{admin_name}@example.invalid",
            password=payload["adminPassword"],
        )
        member = User.objects.create_user(
            username=member_name,
            email=f"{member_name}@example.invalid",
            password=payload["memberPassword"],
        )
        OrganizationMembership.objects.create(
            user=admin, organization=org_a, role="admin"
        )
        membership = OrganizationMembership.objects.create(
            user=member, organization=org_a, role="member",
            driver_access="vehicles", can_view_medical_dates=False,
        )
        CompanyAccess.objects.create(membership=membership, company=company_a, role="viewer")
        driver = Driver.objects.create(
            organization=org_a, first_name="E2E", last_name="Driver",
        )
        own_vehicle = Vehicle.objects.create(
            organization=org_a, company=company_a,
            brand="Ford", model="Focus", year=2020,
            registration_number=f"E2EA{run_id[:8].upper()}",
            driver=driver,
        )
        foreign_vehicle = Vehicle.objects.create(
            organization=org_b, company=company_b,
            brand="Toyota", model="Corolla", year=2021,
            registration_number=f"E2EB{run_id[:8].upper()}",
        )
    print("E2E_FIXTURE:" + json.dumps({
        "organization": org_a_name,
        "admin": admin_name,
        "member": member_name,
        "ownVehicleId": own_vehicle.pk,
        "ownRegistration": own_vehicle.registration_number,
        "foreignVehicleId": foreign_vehicle.pk,
        "foreignRegistration": foreign_vehicle.registration_number,
    }))


main()
