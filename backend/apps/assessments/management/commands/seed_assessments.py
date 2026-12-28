from django.core.management.base import BaseCommand
from django.db import transaction

from apps.assessments.bank_v1 import seed
from apps.assessments.models import Assessment, Question
from apps.skills.models import Skill


class Command(BaseCommand):
    help = "Seed missing version-one assessments without changing existing versions."

    @transaction.atomic
    def handle(self, *args, **options):
        seed(Assessment, Question, Skill)
        self.stdout.write("Assessment banks seeded.")
