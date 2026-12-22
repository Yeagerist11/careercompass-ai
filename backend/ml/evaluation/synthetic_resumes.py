"""Reproducible, entirely synthetic PDF/DOCX fixture corpus and manual labels."""

import json
from pathlib import Path

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def make_pdf(path, pages):
    writer = PdfWriter()
    for lines in pages:
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        commands = ["BT /F1 11 Tf 48 748 Td 15 TL"]
        for line in lines:
            escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.append(f"({escaped}) Tj T*")
        commands.append("ET")
        stream = DecodedStreamObject()
        stream.set_data("\n".join(commands).encode("ascii"))
        page.replace_contents(stream)
    writer.write(path)


def make_docx(path, lines, table=None):
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    if table:
        rows = doc.add_table(rows=0, cols=2)
        for left, right in table:
            cells = rows.add_row().cells
            cells[0].text, cells[1].text = left, right
    doc.save(path)


DEMO = [
    "Synthetic Candidate",
    "candidate@example.invalid | +1 202 555 0100",
    "Professional Summary",
    "Graduate exploring practical data workflows and clear statistical communication.",
    "Technical Skills",
    "Python, pandas, sklearn, Postgres, Python",
    "Education",
    "BSc Statistics | Synthetic Institute",
    "Projects",
    "Traffic model | Built a model with Python to reduce processing time by 20%.",
    "Certifications",
    "Example Course | Synthetic Learning Center",
]

CORPUS = [
    (
        "dev-data-science",
        "development",
        "docx",
        DEMO,
        ["python", "pandas", "scikit-learn", "postgresql", "communication", "statistics"],
        None,
    ),
    (
        "dev-full-stack",
        "development",
        "pdf",
        [
            "Synthetic Developer",
            "Skills: ReactJS, JS, Node.js, C#, .NET, SQL",
            "Projects",
            "Portal | Built a sample interface.",
        ],
        ["react", "javascript", "nodejs", "csharp", "dotnet", "sql"],
        None,
    ),
    (
        "graduate",
        "held_out_synthetic",
        "pdf",
        [
            "Synthetic Graduate",
            "Summary",
            "I build statistical models for practice.",
            "Technical Skills",
            "Python, NumPy, pandas, sklearn, ML, R",
            "Education",
            "BSc Mathematics | Sample University",
            "Projects",
            "Forecast | Improved a synthetic forecast by 8%.",
        ],
        ["python", "numpy", "pandas", "scikit-learn", "machine-learning", "r"],
        None,
    ),
    (
        "analyst",
        "held_out_synthetic",
        "docx",
        [
            "Synthetic Analyst",
            "SUMMARY",
            "I create clear reports for sample data.",
            "Technical Skills",
            "SQL; Postgres; Excel; Power BI; SQL",
            "Projects",
            "Dashboard | Summarized 500 records.",
        ],
        ["sql", "postgresql", "excel", "power-bi"],
        None,
    ),
    (
        "ml-engineer",
        "held_out_synthetic",
        "pdf",
        [
            "Synthetic ML Engineer",
            "Skills",
            "PyTorch, TensorFlow, Python, NLP, MLflow",
            "Work Experience",
            "ML Intern | Fictional Studio",
            "- Implemented models using Python.",
            "Projects",
            "Classifier | Reduced model error by 12%.",
        ],
        ["pytorch", "tensorflow", "python", "nlp", "mlflow"],
        None,
    ),
    (
        "mlops-engineer",
        "held_out_synthetic",
        "docx",
        ["Synthetic MLOps Engineer", "Professional summary", "Managed synthetic training workloads.", "Skills"],
        ["docker", "kubernetes", "aws", "terraform", "ci-cd", "mlops"],
        [("Docker, K8s", "AWS, Terraform"), ("CI/CD", "MLOps")],
    ),
    (
        "full-stack",
        "held_out_synthetic",
        "pdf",
        [
            "Synthetic Full Stack",
            "Skills: ReactJS, JS, DRF, Django, NodeJS, PostgreSQL",
            "Projects",
            "Web app | Developed a JavaScript interface.",
            "- Go to market planning was out of scope. R&D was separate.",
        ],
        ["react", "javascript", "drf", "django", "nodejs", "postgresql"],
        None,
    ),
    (
        "software-developer",
        "held_out_synthetic",
        "docx",
        [
            "Synthetic Software Developer",
            "Skills",
            "C++, C#, .NET, JavaScript, Git, Go",
            "Experience",
            "Developer | Synthetic Lab",
            "- Built tools using Go. Ordinary R&D and NoSQL were discussed.",
        ],
        ["cpp", "csharp", "dotnet", "javascript", "git", "go"],
        None,
    ),
]


def generate(root):
    root.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, split, extension, lines, labels, table in CORPUS:
        path = root / f"{name}.{extension}"
        if extension == "pdf":
            pages = [lines[:7], lines[7:]] if len(lines) > 7 else [lines]
            make_pdf(path, pages)
        else:
            make_docx(path, lines, table)
        manifest.append({"file": path.name, "split": split, "skills": sorted(labels)})
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    generate(Path(__file__).resolve().parents[3] / "experiments" / "datasets" / "synthetic-resumes-v1")
