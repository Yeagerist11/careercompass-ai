"""Section-aware, review-first job analysis. All source text is untrusted data."""

import re
from decimal import Decimal

from ml.preprocessing.resume import normalize_text
from ml.skills.extraction import extract_skills

VERSION = "job-rules-v1"
HEADINGS = {
    "required": (
        "required skills",
        "required qualifications",
        "required",
        "minimum qualifications",
        "minimum requirements",
        "must have",
        "must-have",
        "essential skills",
        "requirements",
    ),
    "preferred": (
        "preferred skills",
        "preferred qualifications",
        "preferred",
        "nice to have",
        "nice-to-have",
        "bonus",
        "desirable skills",
    ),
    "responsibilities": (
        "responsibilities",
        "job responsibilities",
        "duties",
        "what you will do",
        "what you'll do",
        "your role",
    ),
    "education": ("education", "educational requirements", "education requirements"),
    "certifications": ("certifications", "certification requirements", "certificates"),
    "experience": ("experience", "experience requirements", "minimum experience"),
    "title": ("job title", "position", "role"),
    "unspecified": (
        "skills",
        "technical skills",
        "about the role",
        "about us",
        "about the company",
        "benefits",
        "qualifications",
    ),
}
SECTION = {heading: kind for kind, headings in HEADINGS.items() for heading in headings}
PREFERRED = re.compile(r"\b(?:preferred|optional|desirable|nice[- ]to[- ]have|bonus|a plus)\b", re.I)
REQUIRED = re.compile(r"\b(?:required|must[- ]have|must|minimum|essential|mandatory)\b", re.I)
NEGATED = re.compile(r"\b(?:not required|no (?:prior )?experience|no need|not necessary|without experience)\b", re.I)
DURATION = re.compile(r"\b(\d{1,3}(?:\.\d+)?)\s*(?:\+|(?:[-–—]|to)\s*\d{1,3})?\s*(years?|yrs?|months?|mos?)\b", re.I)
EDUCATION = re.compile(r"\b(?:degree|bachelor|master|doctorate|phd|diploma|bsc|msc|btech|mtech)\b", re.I)
CERTIFICATION = re.compile(r"\b(?:certification|certified|certificate|credentials)\b", re.I)


def classify(line, section):
    preferred = bool(PREFERRED.search(line))
    required = bool(REQUIRED.search(line))
    if preferred and required:
        return "unspecified"
    if preferred:
        return "preferred"
    if required:
        return "required"
    return section if section in {"required", "preferred"} else "unspecified"


def analyze_job(body, taxonomy):
    from ml.matching.representation import ROLE_TERMS, career_tags

    current = "unspecified"
    requirements = {}
    warnings = []
    responsibilities, education, certifications, durations = [], [], [], []
    title = ""
    first_line = True
    for raw in normalize_text(body).splitlines():
        line = raw.lstrip("•*-–▪ ").strip()
        if not line:
            continue
        if first_line and line.casefold() in {alias for aliases in ROLE_TERMS.values() for alias in aliases}:
            title = line[:160]
            first_line = False
            continue
        first_line = False
        header, separator, rest = line.partition(":")
        kind = SECTION.get(header.strip().casefold())
        if kind and (separator or header == line):
            current = kind
            line = rest.strip()
            if not line:
                continue
        if current == "title":
            title = title or line[:160]
            current = "unspecified"
            continue
        if current == "responsibilities":
            responsibilities.append(line)
        if current == "education" or EDUCATION.search(line):
            education.append(line)
        if current == "certifications" or CERTIFICATION.search(line):
            certifications.append(line)
        if current in {"education", "certifications"}:
            continue
        for clause in re.split(r"\s*;\s*|(?<=[.!?])\s+(?=[A-Z])", line):
            if NEGATED.search(clause):
                warnings.append("A negated requirement was omitted; review the description.")
                continue
            priority = classify(clause, current)
            # Explicit duration in required/experience context; preferred duration stays informational.
            if priority != "preferred" and (
                current in {"required", "experience"} or re.search(r"\bexperience\b", clause, re.I)
            ):
                for match in DURATION.finditer(clause):
                    value = Decimal(match.group(1)) * (12 if match.group(2).lower().startswith(("y",)) else 1)
                    if 0 <= value <= 600 and value == value.to_integral_value():
                        durations.append((int(value), clause))
            section = "skills" if priority in {"required", "preferred"} else "experience"
            for hit in extract_skills({section: [clause]}, taxonomy):
                previous = requirements.get(hit["skill_id"])
                order = {"unspecified": 0, "preferred": 1, "required": 2}
                if previous is None or order[priority] > order[previous["priority"]]:
                    requirements[hit["skill_id"]] = {
                        "skill_id": hit["skill_id"],
                        "priority": priority,
                        "source_excerpt": clause[:300],
                    }
    if any(item["priority"] == "unspecified" for item in requirements.values()):
        warnings.append("Classify or remove skill mentions with unclear requirement priority.")
    if not requirements:
        warnings.append("No supported canonical requirements identified. Add and review requirements manually.")
    distinct_durations = sorted({value for value, _ in durations})
    minimum = distinct_durations[0] if len(distinct_durations) == 1 else None
    context = durations[0][1][:4000] if minimum is not None else ""
    if len(distinct_durations) > 1:
        warnings.append("Multiple duration requirements found; select the relevant minimum during review.")
    if minimum is not None:
        warnings.append("Review the detected duration and specify its relevant work context.")
    texts = {"responsibilities": responsibilities, "education": education, "certifications": certifications}
    fields = {key: "\n".join(dict.fromkeys(lines))[:4000] for key, lines in texts.items()}
    if any(len("\n".join(lines)) > 4000 for lines in texts.values()):
        warnings.append("A long section was shortened for review; consult the original description.")
    return {
        "requirements": list(requirements.values()),
        "min_experience_months": minimum,
        "experience_context": context,
        "extracted_title": title,
        "domain_keywords": sorted(career_tags(body)),
        "extraction_warnings": list(dict.fromkeys(warnings)),
        "extractor_version": VERSION,
        **fields,
    }
