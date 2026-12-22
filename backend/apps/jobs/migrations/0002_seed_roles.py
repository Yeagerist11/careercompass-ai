from django.db import migrations


def seed_roles(apps, schema_editor):
    role = apps.get_model("jobs", "JobRole")
    titles = ["Data Scientist", "Data Analyst", "Machine Learning Engineer", "MLOps Engineer",
              "Software Developer", "Full Stack Developer", "Business Analyst", "Frontend Developer",
              "Backend Developer", "Data Engineer", "DevOps Engineer", "QA Engineer"]
    for title in titles:
        role.objects.get_or_create(slug=title.lower().replace(" ", "-"), defaults={"title": title})


class Migration(migrations.Migration):
    dependencies = [("jobs", "0001_initial")]
    operations = [migrations.RunPython(seed_roles, migrations.RunPython.noop)]
