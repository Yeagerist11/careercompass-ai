"""Canonical, boundary-aware taxonomy matching with contextual short aliases."""

import re


def extract_skills(parts, taxonomy):
    hits = {}
    for section, lines in parts.items():
        if section not in {"skills", "summary", "experience", "projects", "certifications"}:
            continue
        for line in lines:
            for skill in taxonomy:
                if skill["slug"] in hits:
                    continue
                aliases = sorted({skill["name"], *skill["aliases"]}, key=len, reverse=True)
                for alias in aliases:
                    if alias in {"C", "R", "Go"}:
                        listed = section == "skills" and bool(
                            re.search(r"(?:^|[,;|•:/])\s*" + re.escape(alias) + r"\s*(?=$|[,;|•/])", line)
                        )
                        contextual = bool(
                            re.search(
                                r"\b(?:using|written in|coded in|programming in|developed in)\s+"
                                + re.escape(alias)
                                + r"\b(?!\s+to\b|[+#&])|\b"
                                + re.escape(alias)
                                + r"\s+(?:programming|language)\b",
                                line,
                            )
                        )
                        if not (listed or contextual):
                            continue
                    if alias in {"C", "R", "Go", "JS", "TS", "ML"}:
                        context = section == "skills" or bool(
                            re.search(
                                r"\b(?:programming|language|coded|developed|implemented|using|with|model|framework)\b",
                                line,
                                re.I,
                            )
                        )
                        if not context:
                            continue
                        flags = 0
                    else:
                        flags = re.I
                    # Technical punctuation is significant; C must not match C++ or C#.
                    pattern = r"(?<![\w.+#])" + re.escape(alias) + r"(?![\w+#]|\.\w)"
                    if re.search(pattern, line, flags):
                        hits[skill["slug"]] = {
                            "skill_id": str(skill["id"]),
                            "name": skill["name"],
                            "category": skill["category"],
                            "source_excerpt": line[:500],
                            "confidence_label": "contextual" if len(alias) <= 2 else "taxonomy_match",
                        }
                        break
    return sorted(hits.values(), key=lambda item: item["name"].casefold())
