"""Deterministic, versioned section and contact extraction for review."""

import re
import unicodedata

VERSION = "resume-rules-v1"
SECTION_NAMES = {
    "summary": ("summary", "professional summary", "profile", "objective", "about me"),
    "skills": ("skills", "technical skills", "technologies", "technical competencies", "tools"),
    "education": ("education", "academic background", "qualifications"),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "internships",
        "internship",
    ),
    "projects": ("projects", "personal projects", "academic projects", "selected projects"),
    "certifications": ("certifications", "certificates", "licenses and certifications"),
    "achievements": ("achievements", "awards", "accomplishments"),
}
HEADINGS = {heading: key for key, values in SECTION_NAMES.items() for heading in values}
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(?\d{2,4}\)?[ .-]?){2,4}\d{2,4}(?!\w)")


def normalize_text(text):
    text = unicodedata.normalize("NFKC", text).replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(char for char in text if char in "\n\t" or unicodedata.category(char)[0] != "C")
    return "\n".join(re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines())


def sections(text):
    result = {key: [] for key in ("header", *SECTION_NAMES)}
    current = "header"
    for line in normalize_text(text).splitlines():
        if not line:
            continue
        heading, separator, rest = line.partition(":")
        key = HEADINGS.get(heading.strip().casefold())
        if key and (separator or heading == line):
            current = key
            if rest.strip():
                result[current].append(rest.strip())
        else:
            result[current].append(line)
    return result


def personal_details(header):
    text = "\n".join(header)
    email = EMAIL.search(text)
    phone = next(
        (match.group() for match in PHONE.finditer(text) if 7 <= len(re.sub(r"\D", "", match.group())) <= 15), ""
    )
    name = ""
    if header:
        first = header[0]
        if 2 <= len(first.split()) <= 6 and len(first) <= 160 and all(c.isalpha() or c in " .'-" for c in first):
            name = first
    return {
        "name": name,
        "email": email.group()[:254] if email else "",
        "phone": phone[:40],
        "confidence_label": "review_required",
    }


def record_blocks(lines):
    """Keep each title plus subsequent bullet lines; do not invent unknown fields."""
    items = []
    for line in lines[:150]:
        if line.startswith(("•", "- ", "* ", "– ", "▪")) and items:
            items[-1][1].append(line.lstrip("•*-–▪ "))
        elif line not in [item[0] for item in items]:
            items.append((line, []))
    return items[:30]


def split_title(line):
    parts = re.split(r"\s+\|\s+|\s+[–—-]\s+", line, maxsplit=1)
    return parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""


def structured_sections(parts):
    education, experience, projects, certifications = [], [], [], []
    for line, bullets in record_blocks(parts["education"]):
        qualification, institution = split_title(line)
        education.append(
            {
                "qualification": qualification[:160],
                "institution": institution[:200],
                "field": "",
                "start_date": None,
                "end_date": None,
            }
        )
    for line, bullets in record_blocks(parts["experience"]):
        title, organization = split_title(line)
        experience.append(
            {
                "title": title[:160],
                "organization": organization[:200],
                "description": "\n".join(bullets)[:4000],
                "start_date": None,
                "end_date": None,
                "is_current": False,
            }
        )
    for line, bullets in record_blocks(parts["projects"]):
        title, description = split_title(line)
        projects.append(
            {
                "title": title[:160],
                "description": "\n".join(filter(None, [description, *bullets]))[:4000],
                "url": None,
                "start_date": None,
                "end_date": None,
            }
        )
    for line, _ in record_blocks(parts["certifications"]):
        name, issuer = split_title(line)
        certifications.append(
            {"name": name[:160], "issuer": issuer[:160], "issued_on": None, "expires_on": None, "credential_url": None}
        )
    return {"education": education, "experience": experience, "projects": projects, "certifications": certifications}


def quality(parts, draft):
    descriptions = [item.get("description", "") for kind in ("projects", "experience") for item in draft[kind]]
    career_lines = parts["experience"] + parts["projects"] + parts["achievements"]
    normalized = [line.casefold() for line in career_lines if len(line) > 20]
    checks = [
        (
            "sections",
            "Important sections",
            bool(draft["skills"] and (draft["education"] or draft["experience"] or draft["projects"])),
            "Add truthful skills and relevant education, experience or projects.",
        ),
        (
            "summary",
            "Professional summary",
            8 <= len(draft["summary"].split()) <= 100,
            "Write a concise summary of your real background and career focus.",
        ),
        (
            "contact",
            "Contact information",
            bool(draft["personal"]["email"] and draft["personal"]["phone"]),
            "Check that your preferred contact details are present and correct.",
        ),
        (
            "skills",
            "Skill organization",
            bool(parts["skills"] and draft["skills"]),
            "Group relevant technical skills under a clear skills heading.",
        ),
        (
            "projects",
            "Project descriptions",
            bool(draft["projects"] and all(len(x.get("description", "").split()) >= 5 for x in draft["projects"])),
            "If you have projects, explain your contribution, tools and outcome.",
        ),
        (
            "experience",
            "Experience descriptions",
            bool(draft["experience"] and all(len(x.get("description", "").split()) >= 5 for x in draft["experience"])),
            "Where applicable, describe actual responsibilities or internship contributions.",
        ),
        (
            "education",
            "Education information",
            bool(draft["education"] and all(x["institution"] and x["qualification"] for x in draft["education"])),
            "Clarify qualification and institution where applicable.",
        ),
        (
            "redundancy",
            "Repeated content",
            len(normalized) == len(set(normalized)),
            "Remove repeated descriptions and retain distinct contributions.",
        ),
        (
            "outcomes",
            "Measurable outcomes",
            any(
                re.search(
                    r"\b\d+(?:\.\d+)?\s*(?:%|percent|hours?|users?|records?|seconds?|ms|requests?)\b|\d+%", line, re.I
                )
                for line in descriptions + career_lines
            ),
            "If you have measured outcomes, describe them with accurate numbers.",
        ),
    ]
    return [
        {"key": key, "label": label, "passed": passed, "suggestion": "" if passed else advice}
        for key, label, passed, advice in checks
    ]


def analyze(text, taxonomy, warnings=()):
    from ml.skills.extraction import extract_skills

    parts = sections(text)
    draft = {
        "personal": personal_details(parts["header"]),
        "summary": "\n".join(parts["summary"])[:4000],
        **structured_sections(parts),
        "skills": extract_skills(parts, taxonomy),
        "missing_sections": [key for key in SECTION_NAMES if not parts[key]],
        "sections": {key: len(lines) for key, lines in parts.items() if key != "header"},
        "warnings": [
            *warnings,
            "Review section boundaries and incomplete fields. Dates are left blank unless entered during review.",
        ],
        "methodology": VERSION,
    }
    draft["quality"] = quality(parts, draft)
    if any(
        len(parts[kind]) > 150 or len(record_blocks(parts[kind])) >= 30
        for kind in ("education", "experience", "projects", "certifications")
    ):
        draft["warnings"].append(
            "A section reached the review-entry limit. Review the original document for omitted entries."
        )
    draft["suggestions"] = [check["suggestion"] for check in draft["quality"] if not check["passed"]]
    return draft
