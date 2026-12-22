from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.resumes.models import Resume, ResumeStatus
from apps.resumes.services import finish_account_delete, finish_resume_delete, recover_expired


class Command(BaseCommand):
    help = "Recover expired extraction leases and retry pending private-file deletion."

    def handle(self, *args, **options):
        with transaction.atomic():
            recover_expired()
        resumes = sum(finish_resume_delete(resume) for resume in Resume.objects.filter(status=ResumeStatus.DELETING))
        accounts = sum(
            finish_account_delete(pk)
            for pk in get_user_model().objects.filter(deletion_pending=True).values_list("pk", flat=True)
        )
        self.stdout.write(f"Completed pending cleanup: {resumes} resumes, {accounts} accounts.")
