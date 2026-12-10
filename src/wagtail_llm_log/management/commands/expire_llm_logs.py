from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from wagtail_llm_log.models import LLMLog, LLMLogSettings


class Command(BaseCommand):
    help = "Deletes LLM logs older than the retention period (Settings → LLM logging). A period of 0 keeps logs forever."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Count what would be deleted; delete nothing.",
        )

    def handle(self, *args, dry_run=False, **options):
        days = LLMLogSettings.load().retention_days
        if days == 0:
            self.stdout.write(
                "nothing deleted: logs are kept forever (the retention period is 0)"
            )
            return
        expired = LLMLog.objects.filter(
            called_at__lt=timezone.now() - timedelta(days=days)
        )
        count = expired.count() if dry_run else expired.delete()[0]
        self.stdout.write(
            f"{'would delete' if dry_run else 'deleted'}: llm_logs={count}"
        )
