"""Approved privacy-preserving feature representation independent of Django."""

import re
from dataclasses import dataclass
from datetime import date

from ml.skills.extraction import extract_skills

PROJECTION_VERSION = "career-projection-v1"
ROLE_TERMS = {
    "data-science": ("data scientist", "data science", "statistical modeling", "statistical modelling"),
    "data-analysis": ("data analyst", "data analytics", "data analysis", "reporting analyst"),
    "ml-engineering": ("machine learning engineer", "ml engineer", "ml engineering", "machine learning engineering"),
    "mlops": ("mlops engineer", "mlops", "machine learning operations", "model operations"),
    "backend": (
        "backend developer",
        "backend engineer",
        "backend development",
        "back-end developer",
        "back end developer",
        "backend",
    ),
    "frontend": (
        "frontend developer",
        "frontend engineer",
        "frontend development",
        "front-end developer",
        "front end developer",
        "frontend",
    ),
    "full-stack": (
        "full stack developer",
        "full stack engineering",
        "full-stack developer",
        "full stack development",
        "full stack",
    ),
    "software": (
        "software engineer",
        "software developer",
        "software development",
        "software engineering",
        "application developer",
    ),
    "business-analysis": ("business analyst", "business analysis", "business requirements"),
    "data-engineering": ("data engineer", "data engineering", "data pipelines"),
}

# Fixed output vocabulary; never copy words from names, contact, employer, location, or unrecognized prose.
ACTIONS = {
    "build": r"build|builds|building|built|develop(?:s|ed|ing)?|implement(?:s|ed|ing)?|creat(?:e|es|ed|ing)",
    "analyze": r"analy[sz](?:e|es|ed|ing)|explor(?:e|es|ed|ing)|investigat(?:e|es|ed|ing)",
    "clean": r"clean(?:s|ed|ing)?|preprocess(?:es|ed|ing)?|transform(?:s|ed|ing)?",
    "evaluate": r"evaluat(?:e|es|ed|ing)|validat(?:e|es|ed|ing)|measure(?:s|d|ment)?",
    "train": r"train(?:s|ed|ing)?|fit(?:s|ted|ting)?",
    "deploy": r"deploy(?:s|ed|ing)?|releas(?:e|es|ed|ing)|publish(?:es|ed|ing)?",
    "monitor": r"monitor(?:s|ed|ing)?|observ(?:e|es|ed|ing)|track(?:s|ed|ing)?",
    "design": r"design(?:s|ed|ing)?|architect(?:s|ed|ing)?|prototyp(?:e|es|ed|ing)",
    "optimize": r"optimi[sz](?:e|es|ed|ing)|improv(?:e|es|ed|ing)|tun(?:e|es|ed|ing)",
    "test": r"test(?:s|ed|ing)?|verif(?:y|ies|ied|ying)|debug(?:s|ged|ging)?",
    "document": r"document(?:s|ed|ing)?|writ(?:e|es|ten|ing)|wrote",
    "gather": r"gather(?:s|ed|ing)?|elicit(?:s|ed|ing)?|collect(?:s|ed|ing)?",
    "maintain": r"maintain(?:s|ed|ing)?|support(?:s|ed|ing)?|manag(?:e|es|ed|ing)",
}
OBJECTS = {
    "predictive models": r"(?:predictive |classification |regression |forecasting |statistical )?models?",
    "datasets": r"data ?sets?|data records?|structured data",
    "data pipelines": r"(?:data |training |processing )?pipelines?",
    "dashboards": r"dashboards?|reports?|visualizations?",
    "web interfaces": r"(?:web |user |responsive )?interfaces?|web pages?|components?",
    "backend services": r"(?:backend |back-end |web )?services?|server applications?|endpoints?",
    "database queries": r"(?:database |data )?quer(?:y|ies)|data retrieval",
    "software releases": r"releases?|deployments?|builds?",
    "system performance": r"(?:system |application |model )?performance|latency|throughput",
    "test cases": r"tests?|test cases?|regression suites?",
    "business requirements": r"(?:business |product |functional )?requirements|user stories",
    "process workflows": r"(?:business |process |technical )?workflows?|processes|procedures",
    "data quality": r"data quality|missing values?|data integrity",
    "model metrics": r"model metrics|model accuracy|evaluation metrics|validation metrics",
    "experiments": r"experiments?|benchmarks?",
    "infrastructure": r"infrastructure|containers?|environments?|clusters?",
    "stakeholder feedback": r"stakeholder feedback|user feedback|customer feedback",
    "technical documentation": r"documentation|technical guides?|specifications",
}
NEGATION = re.compile(r"\b(?:not|never|no|without|lack(?:ing|s)?|learning to|would like to)\b", re.I)


def career_tags(text):
    normalized = re.sub(r"\s+", " ", text.casefold())
    return {
        key
        for key, aliases in ROLE_TERMS.items()
        if any(re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", normalized) for alias in aliases)
    }


def safe_projection(texts, excluded_skills, taxonomy):
    phrases = set()
    blocked = [skill for skill in taxonomy if str(skill["id"]) in excluded_skills]
    for text in texts:
        for sentence in re.split(r"[\n;]+|(?<=[.!?])\s+", text.casefold()):
            if NEGATION.search(sentence):
                continue
            for action, pattern in ACTIONS.items():
                for match in re.finditer(r"\b(?:" + pattern + r")\b", sentence):
                    # Recognize reviewed action/object pairs within a short local context.
                    following = " ".join(sentence[match.end() :].split()[:8])
                    for obj, expression in OBJECTS.items():
                        if re.search(r"\b(?:" + expression + r")\b", following):
                            phrase = f"{action} {obj}"
                            if not extract_skills({"skills": [phrase]}, blocked):
                                phrases.add(phrase)
    return tuple(sorted(phrases))


def context_tags(text, taxonomy):
    lines = [line for line in re.split(r"[\n;]+|(?<=[.!?])\s+", text) if not NEGATION.search(line)]
    return career_tags(" ".join(lines)) | {
        f"skill:{item['skill_id']}" for item in extract_skills({"skills": lines}, taxonomy)
    }


@dataclass(frozen=True)
class Evidence:
    skill_id: str
    strength: float
    sources: tuple[str, ...]


@dataclass(frozen=True)
class Work:
    title: str
    description: str
    start: date | None
    end: date | None
    current: bool = False


@dataclass(frozen=True)
class Candidate:
    evidence: tuple[Evidence, ...] = ()
    work: tuple[Work, ...] = ()
    experience_known: bool = False
    summary: str = ""
    projects: tuple[str, ...] = ()
    education: tuple[str, ...] = ()
    certifications: tuple[str, ...] = ()

    def projection_texts(self):
        return (self.summary, *self.projects, *(work.description for work in self.work))


@dataclass(frozen=True)
class Requirement:
    skill_id: str
    name: str
    priority: str


@dataclass(frozen=True)
class Job:
    requirements: tuple[Requirement, ...]
    minimum_months: int | None = None
    context: str = ""
    responsibilities: str = ""
    role: str = ""
    education: str = ""
    certifications: str = ""


def merge_evidence(rows):
    values = {}
    for item in rows:
        previous = values.get(item.skill_id, Evidence(item.skill_id, 0, ()))
        values[item.skill_id] = Evidence(
            item.skill_id,
            max(previous.strength, item.strength),
            tuple(sorted(set(previous.sources) | set(item.sources))),
        )
    return values


def canonical_requirements(rows):
    values = {}
    for requirement in rows:
        if requirement.priority not in {"required", "preferred"}:
            raise ValueError("Resolve unspecified requirements before matching.")
        if requirement.skill_id not in values or requirement.priority == "required":
            values[requirement.skill_id] = requirement
    return sorted(values.values(), key=lambda item: (item.priority != "required", item.name.casefold(), item.skill_id))


def month_number(value):
    return value.year * 12 + value.month - 1


def experience_alignment(candidate, job, as_of_month, taxonomy):
    minimum = job.minimum_months
    if not minimum:
        return {
            "value": None,
            "required_months": minimum,
            "known_months": None,
            "reason": "no_experience_requirement",
            "incomplete": False,
        }
    context = context_tags(job.context, taxonomy)
    months = set()
    incomplete = not candidate.experience_known
    if not context:
        return {
            "value": 0.0,
            "required_months": minimum,
            "known_months": None,
            "reason": "experience_context_unknown",
            "incomplete": True,
        }
    for work in candidate.work:
        tags = context_tags(f"{work.title}\n{work.description}", taxonomy)
        if not tags:
            incomplete = True
        if not (tags & context):
            continue
        end = as_of_month if work.current else work.end
        if not work.start or not end:
            incomplete = True
            continue
        stop = min(month_number(end), month_number(as_of_month) - 1)
        start = month_number(work.start)
        months.update(range(start, max(start, stop + 1)))
    known = len(months)
    if not candidate.experience_known and not known:
        reason = "experience_unknown"
        incomplete = True
    elif incomplete:
        reason = "experience_incomplete"
    elif not known:
        reason = "known_zero_relevant_experience"
    else:
        reason = "recorded_relevant_experience"
    return {
        "value": min(1.0, known / minimum),
        "required_months": minimum,
        "known_months": None if reason == "experience_unknown" else known,
        "reason": reason,
        "incomplete": incomplete,
    }
