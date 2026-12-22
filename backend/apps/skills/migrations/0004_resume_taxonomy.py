from django.db import migrations


def seed(apps, schema_editor):
    skill = apps.get_model("skills", "Skill")
    rows = [
        ("csharp", "C#", "language", ["C Sharp"]), ("r", "R", "language", ["R language"]),
        ("dotnet", ".NET", "framework", ["dotnet"]), ("drf", "Django REST Framework", "framework", ["DRF"]),
        ("flask", "Flask", "framework", []), ("express", "Express.js", "framework", ["ExpressJS"]),
        ("angular", "Angular", "framework", []), ("vue", "Vue.js", "framework", ["VueJS"]),
        ("redis", "Redis", "database", []), ("snowflake", "Snowflake", "database", []),
        ("linux", "Linux", "tool", []), ("terraform", "Terraform", "tool", []),
        ("jenkins", "Jenkins", "tool", []), ("github-actions", "GitHub Actions", "tool", []),
        ("mlflow", "MLflow", "tool", []), ("airflow", "Apache Airflow", "tool", ["Airflow"]),
        ("spark", "Apache Spark", "tool", ["PySpark"]), ("matplotlib", "Matplotlib", "tool", []),
        ("seaborn", "Seaborn", "tool", []), ("jupyter", "Jupyter", "tool", []),
        ("nlp", "Natural Language Processing", "method", ["NLP"]),
        ("deep-learning", "Deep Learning", "method", []), ("data-science", "Data Science", "domain", []),
        ("data-visualization", "Data Visualization", "method", []),
        ("software-engineering", "Software Engineering", "domain", []),
        ("data-engineering", "Data Engineering", "domain", []),
        ("unit-testing", "Unit Testing", "method", []), ("gitops", "GitOps", "method", []),
    ]
    for slug, name, category, aliases in rows:
        skill.objects.get_or_create(slug=slug, defaults={"name": name, "category": category,
                                    "aliases": aliases, "taxonomy_version": "phase-4.2-v1"})


class Migration(migrations.Migration):
    dependencies = [("skills", "0003_remove_candidateskill_skill_manual_evidence_only_and_more")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
