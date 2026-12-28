from django.db import migrations
from apps.assessments.bank_v1 import seed


def publish(apps, schema_editor):
    seed(apps.get_model("assessments","Assessment"), apps.get_model("assessments","Question"), apps.get_model("skills","Skill"), schema_editor.connection.alias)


class Migration(migrations.Migration):
    dependencies = [("assessments","0001_initial"), ("skills","0005_job_taxonomy")]
    operations = [migrations.RunPython(publish, migrations.RunPython.noop)]
