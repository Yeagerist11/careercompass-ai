from django.core.validators import MaxLengthValidator
from django.db import models

from config.models import UUIDRecord


class JobRole(UUIDRecord):
    slug = models.SlugField(max_length=100, unique=True)
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    active = models.BooleanField(default=True, db_index=True)
    source_ref = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        ordering = ["title", "id"]
