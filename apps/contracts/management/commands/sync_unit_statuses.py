from django.core.management.base import BaseCommand

from apps.contracts.services import sync_unit_statuses


class Command(BaseCommand):
    help = (
        "Recalculate every unit's status from its contracts. "
        "Schedule daily (e.g. cron at 00:05) so units flip when contracts start or end."
    )

    def handle(self, *args, **options):
        updated = sync_unit_statuses()
        self.stdout.write(self.style.SUCCESS(f"Updated {updated} unit(s)."))
