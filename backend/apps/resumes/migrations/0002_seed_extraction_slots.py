from django.db import migrations


def seed_slots(apps, schema_editor):
    slot = apps.get_model("resumes", "ExtractionSlot")
    for pk in (1, 2):
        slot.objects.get_or_create(pk=pk)


class Migration(migrations.Migration):
    dependencies = [("resumes", "0001_initial")]
    operations = [migrations.RunPython(seed_slots, migrations.RunPython.noop)]
