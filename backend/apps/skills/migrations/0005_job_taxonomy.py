from django.db import migrations


def seed(apps, schema_editor):
    skill = apps.get_model("skills", "Skill")
    entries = [
        ("react-native", "React Native", "framework", []),
        ("nextjs", "Next.js", "framework", ["NextJS"]),
        ("sql-server", "SQL Server", "database", ["Microsoft SQL Server", "MSSQL"]),
        ("power-query", "Power Query", "tool", []),
        ("dbt", "dbt", "tool", ["data build tool"]),
        ("kafka", "Apache Kafka", "tool", ["Kafka"]),
        ("jira", "Jira", "tool", []),
        ("bpmn", "BPMN", "method", ["Business Process Model and Notation"]),
        ("requirements-analysis", "Requirements Analysis", "method", ["requirements gathering"]),
        ("a-b-testing", "A/B Testing", "method", ["AB testing"]),
        ("graphql", "GraphQL", "method", []),
        ("pytest", "pytest", "tool", []),
        ("prometheus", "Prometheus", "tool", []),
        ("grafana", "Grafana", "tool", []),
    ]
    for slug, name, category, aliases in entries:
        skill.objects.get_or_create(
            slug=slug,
            defaults={"name": name, "category": category, "aliases": aliases, "taxonomy_version": "phase-4.3-v1"},
        )


class Migration(migrations.Migration):
    dependencies = [("skills", "0004_resume_taxonomy")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
