# Synthetic resume evaluation corpus v1

Eight project-authored fictional resumes with independently specified canonical skill slug labels in `manifest.json`. No real resumes, personal information or external datasets are included. The `example.invalid` email and reserved fictional telephone number in the development example are synthetic.

| Split | Documents | Format | Purpose |
| --- | ---: | --- | --- |
| Development | 2 | 1 PDF, 1 DOCX | Basic integration, duplicate skills, aliases and sample profile review |
| Held-out synthetic | 6 | 3 PDF, 3 DOCX | Separately designated data science graduate, analyst, ML engineer, MLOps engineer, full stack and software developer fixtures |

The held-out set was authored in the same session as the analyzer and labelled in the generator before the successful evaluation. It is a small, curated challenge set with no independent human annotation or real-world sampling. The evaluation compares distinct `(document, canonical skill slug)` pairs and records true/false positives and false negatives; it leaves the development miss for Statistics visible. Multiple pages, a DOCX table, heading variants, missing sections, duplicate strings, short ambiguous programming terms and aliases are represented. Test-only malformed and image-only files are generated separately and excluded from successful extraction metrics.

Reproduce from `backend/` after applying migrations:

```powershell
.\.venv\Scripts\python.exe -m ml.evaluation.synthetic_resumes
$env:DJANGO_SETTINGS_MODULE='config.settings.development'
.\.venv\Scripts\python.exe -m ml.evaluation.resume_metrics ..\experiments\datasets\synthetic-resumes-v1
```

The generator defines the synthetic prose, formatting and manually selected labels. The committed PDF/DOCX bytes are the evaluated source fixtures; DOCX ZIP timestamps may differ when regenerated. Evaluation uses the active seeded taxonomy and installed parser versions. See [actual results](../../../docs/evidence/04-build/phase-4.2-resume-analyzer/evaluation-results.json). MLflow optional dependencies were not installed; metrics are reproducible JSON.
