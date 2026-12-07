from datetime import timedelta

from auditlog.models import LogEntry
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone


RETENTION_DAYS = 30


class Command(BaseCommand):
    help = "Remove organization activity audit entries older than 30 days. Dry run by default."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Actually delete expired entries.")

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=RETENTION_DAYS)
        # Only the models shown by OrganizationActivityView. Do not purge other
        # security logs or unrelated auditlog models that might be added later.
        scope = (
            Q(content_type__app_label="organizations", content_type__model__in=(
                "organization", "company", "organizationmembership", "companyaccess"))
            | Q(content_type__app_label="vehicles", content_type__model__in=(
                "vehicle", "servicerecord", "vehicledocument"))
            | Q(content_type__app_label="drivers", content_type__model__in=(
                "driver", "drivervehicleassignment"))
            | Q(content_type__app_label="auth", content_type__model="user")
        )
        expired = LogEntry.objects.filter(scope, timestamp__lt=cutoff)
        self.stdout.write(f"ACTIVITY_CUTOFF: {cutoff.isoformat()}")
        self.stdout.write(f"ACTIVITY_EXPIRED: {expired.count()}")
        if not options["apply"]:
            self.stdout.write("ACTIVITY_DRY_RUN_OK")
            return
        with transaction.atomic():
            _, counts = expired.delete()
        self.stdout.write(f"ACTIVITY_DELETED: {counts.get(LogEntry._meta.label, 0)}")
        self.stdout.write(self.style.SUCCESS("ACTIVITY_RETENTION_OK"))
