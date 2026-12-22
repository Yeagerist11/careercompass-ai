from django.db import migrations


def seed_skills(apps, schema_editor):
    skill = apps.get_model("skills", "Skill")
    entries = [
        ("python", "Python", "language", []), ("javascript", "JavaScript", "language", ["JS"]),
        ("typescript", "TypeScript", "language", ["TS"]), ("java", "Java", "language", []),
        ("cpp", "C++", "language", ["CPP"]), ("c", "C", "language", []), ("go", "Go", "language", ["Golang"]),
        ("sql", "SQL", "language", []), ("html", "HTML", "language", []), ("css", "CSS", "language", []),
        ("react", "React", "framework", ["React.js", "ReactJS"]), ("django", "Django", "framework", []),
        ("fastapi", "FastAPI", "framework", []), ("nodejs", "Node.js", "framework", ["NodeJS"]),
        ("spring-boot", "Spring Boot", "framework", []), ("tailwind-css", "Tailwind CSS", "framework", []),
        ("postgresql", "PostgreSQL", "database", ["Postgres"]), ("mysql", "MySQL", "database", []),
        ("mongodb", "MongoDB", "database", []), ("sqlite", "SQLite", "database", []),
        ("git", "Git", "tool", []), ("docker", "Docker", "tool", []), ("kubernetes", "Kubernetes", "tool", ["K8s"]),
        ("excel", "Microsoft Excel", "tool", ["Excel"]), ("power-bi", "Power BI", "tool", []),
        ("tableau", "Tableau", "tool", []), ("pandas", "pandas", "tool", []), ("numpy", "NumPy", "tool", []),
        ("scikit-learn", "scikit-learn", "framework", ["sklearn"]), ("pytorch", "PyTorch", "framework", []),
        ("tensorflow", "TensorFlow", "framework", []), ("aws", "AWS", "cloud", ["Amazon Web Services"]),
        ("azure", "Microsoft Azure", "cloud", ["Azure"]), ("gcp", "Google Cloud", "cloud", ["GCP"]),
        ("machine-learning", "Machine Learning", "method", ["ML"]), ("statistics", "Statistics", "method", []),
        ("data-analysis", "Data Analysis", "method", []), ("rest-api", "REST API Design", "method", ["REST"]),
        ("testing", "Automated Testing", "method", []), ("ci-cd", "CI/CD", "method", []),
        ("mlops", "MLOps", "domain", []), ("business-analysis", "Business Analysis", "domain", []),
        ("communication", "Communication", "soft", []), ("teamwork", "Teamwork", "soft", []),
    ]
    for slug, name, category, aliases in entries:
        skill.objects.get_or_create(slug=slug, defaults={"name": name, "category": category, "aliases": aliases,
                                                       "taxonomy_version": "phase-4.1-v1"})


class Migration(migrations.Migration):
    dependencies = [("skills", "0001_initial")]
    operations = [migrations.RunPython(seed_skills, migrations.RunPython.noop)]
