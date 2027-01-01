import re

from app.ai.education import read_education
from app.ai.fake import FakeLLMClient
from app.ai.text_parts import (
    BULLETS,
    DATES,
    bullet_lines,
    comma_parts,
    is_place,
    tidy,
    word_set,
)

SKILL_CATALOG: dict[str, list[str]] = {
    "Programming languages": [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "PHP", "Ruby", "Kotlin",
        "Swift", "SQL", "MATLAB", "Dart", "Rust", "Bash",
    ],
    "Web and frameworks": [
        "React", "Next.js", "Vue", "Angular", "Node.js", "Express", "Django", "Flask",
        "FastAPI", "Spring Boot", "HTML", "CSS", "Tailwind", "REST", "GraphQL", "Laravel",
    ],
    "Databases": [
        "PostgreSQL", "MySQL", "MongoDB", "SQLite", "Redis", "Oracle", "Firebase", "Supabase",
    ],
    "Tools and platforms": [
        "Git", "GitHub", "Docker", "Kubernetes", "Linux", "AWS", "Azure", "GCP", "Jenkins",
        "CI/CD", "Postman", "Jira", "Figma",
    ],
    "Data and AI": [
        "Pandas", "NumPy", "TensorFlow", "PyTorch", "Scikit-learn", "Machine Learning",
        "Deep Learning", "NLP", "Power BI", "Tableau", "Excel",
    ],
    "Core concepts": [
        "Data Structures", "Algorithms", "OOP", "Object-Oriented Programming",
        "Operating Systems", "Computer Networks", "Agile", "Scrum", "Unit Testing",
        "Microservices",
    ],
}

# alternative spellings -> catalogue name
ALIASES = {
    "Postgres": "PostgreSQL", "Nodejs": "Node.js", "NodeJS": "Node.js", "ReactJS": "React",
    "JS": "JavaScript", "Mongo": "MongoDB", "K8s": "Kubernetes", "sklearn": "Scikit-learn",
    "Tailwind CSS": "Tailwind",
}

# A line is a section heading when every word is in HEADING_WORDS and at least one
# word names a section. "Certifications & Achievements" counts; "Library App" does not.
SECTION_WORDS = {
    "projects": {"project", "projects"},
    "experience": {"experience", "experiences", "internship", "internships", "employment"},
    "education": {"education", "educational", "qualification", "qualifications"},
    "other": {
        "skills", "skillset", "summary", "profile", "objective", "certification",
        "certifications", "certificates", "courses", "coursework", "achievements",
        "accomplishments", "awards", "honors", "honours", "languages", "interests", "hobbies",
        "references", "publications", "activities", "volunteering", "leadership", "positions",
        "position", "workshops", "hackathons", "declaration", "strengths", "extracurricular",
        "extracurriculars", "co-curricular",
    },
}
# Headings that only work as a whole phrase.
SECTION_PHRASES = {
    "academic background": "education", "academic details": "education", "academics": "education",
    "work history": "experience", "professional background": "experience",
}
HEADING_WORDS = set().union(*SECTION_WORDS.values()) | {
    "a", "academic", "additional", "and", "area", "areas", "background", "career", "competencies",
    "contact", "core", "details", "extra", "extra-curricular", "history", "industrial", "key",
    "major", "mini", "of", "other", "personal", "professional", "relevant", "responsibility",
    "responsibilities", "selected", "soft", "technical", "training", "volunteer", "work",
}

ROLE_WORDS = {
    "accountant", "administrator", "advisor", "agent", "ambassador", "analyst", "apprentice",
    "architect", "assistant", "associate", "barista", "captain", "cashier", "ceo", "chairperson",
    "clerk", "co-founder", "consultant", "contractor", "contributor", "coordinator", "crew", "cto",
    "designer", "developer", "director", "editor", "engineer", "executive", "fellow", "founder",
    "freelancer", "head", "instructor", "intern", "internship", "lead", "lecturer", "manager",
    "member", "mentor", "nurse", "officer", "operator", "organiser", "organizer", "owner",
    "photographer", "president", "professor", "programmer", "receptionist", "representative",
    "researcher", "scientist", "sde", "secretary", "simulation", "specialist", "staff",
    "supervisor", "swe", "teacher", "technician", "tester", "trainee", "trainer", "treasurer",
    "tutor", "volunteer", "writer",
}
COMPANY_WORDS = {
    "academy", "agency", "bank", "college", "company", "corp", "corporation", "foundation",
    "group", "hospital", "inc", "industries", "institute", "labs", "limited", "llc", "llp", "ltd",
    "private", "pvt", "school", "services", "solutions", "startup", "studio", "systems",
    "technologies", "university",
}
# "Role: Intern" and "Company: Acme" name their own field.
ROLE_LABEL = re.compile(r"(?:role|position|designation|job title|title)\s*:\s*", re.IGNORECASE)
COMPANY_LABEL = re.compile(
    r"(?:company|organi[sz]ation|employer|firm)(?: name)?\s*:\s*", re.IGNORECASE
)
# A line that starts with one of these says what was done, so it is never a company or a role.
ACTION_WORDS = {
    "achieved", "analysed", "analyzed", "assisted", "automated", "built", "collaborated",
    "conducted", "configured", "contributed", "coordinated", "created", "debugged", "delivered",
    "deployed", "designed", "developed", "documented", "engineered", "enhanced", "explored",
    "gained", "helped", "implemented", "improved", "integrated", "learned", "learnt", "led",
    "maintained", "managed", "optimised", "optimized", "organised", "organized", "participated",
    "performed", "prepared", "programmed", "reduced", "researched", "responsible", "studied",
    "supported", "tested", "trained", "used", "utilised", "utilized", "worked", "wrote",
}
DETAIL_LABEL = re.compile(
    r"(?:tech(?:nolog(?:y|ies))?(?: stack| used)?|tools?(?: used)?|stack|role|team size|duration"
    r"|description|features|links?|github|demo)\s*[:\-–]|\[link\]",
    re.IGNORECASE,
)
DATE_TAIL = re.compile(
    r"[\s,|(–—-]*((?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+)?(?:19|20)\d{2}"
    r"(?:\s*(?:-|–|—|to)\s*(?:(?:[a-z]{3,9}\.?,?\s+)?(?:19|20)\d{2}|present|current|ongoing))?)\)?$",
    re.IGNORECASE,
)


def _pattern(name: str) -> re.Pattern:
    return re.compile(rf"(?<![A-Za-z0-9+#]){re.escape(name)}(?![A-Za-z0-9+#])")


_CATEGORY = {n: c for c, names in SKILL_CATALOG.items() for n in names}
_PATTERNS: list[tuple[str, str, re.Pattern]] = [
    (canonical, _CATEGORY[canonical], _pattern(canonical)) for canonical in _CATEGORY
] + [(canonical, _CATEGORY[canonical], _pattern(alias)) for alias, canonical in ALIASES.items()]


def _find_skills(text: str) -> list[tuple[str, str, str]]:
    found: dict[str, tuple[str, str]] = {}
    lines = text.splitlines()
    for name, category, pattern in _PATTERNS:
        if name in found or not pattern.search(text):
            continue
        evidence = next((ln.strip() for ln in lines if pattern.search(ln)), "")
        found[name] = (category, evidence[:200])
    return [(n, c, e) for n, (c, e) in found.items()]


def _heading_key(line: str) -> str | None:
    text = re.sub(r"^\d{1,2}[.)]\s+", "", line.strip())  # "1. Experience"
    if text.startswith(BULLETS) and text.isupper():  # "■ EXPERIENCE"
        text = text[1:].strip()
    if text.startswith(BULLETS) or any(ch.isdigit() for ch in text):
        return None
    if re.fullmatch(r"(?:[A-Za-z&] +)+[A-Za-z&]", text):  # "P R O J E C T S"
        text = text.replace(" ", "")
    words = re.findall(r"[a-z]+(?:-[a-z]+)*", text.lower())
    if " ".join(words) in SECTION_PHRASES:
        return SECTION_PHRASES[" ".join(words)]
    if not words or len(words) > 6 or not set(words) <= HEADING_WORDS:
        return None
    for key, names in SECTION_WORDS.items():
        if names & set(words):
            return key
    return None


def _split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"projects": [], "experience": [], "education": []}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        key = _heading_key(line)
        if key is not None:
            current = key if key in sections else None
            continue
        if current:
            sections[current].append(line)
    return sections


def _starts_a_name(previous: str, text: str, has_clue: bool) -> bool:
    """A capitalised line with a clue (such as bullets under it) is a name, unless the line
    before it is unfinished."""
    unfinished = previous.endswith((",", "&", "-", "(", "/")) or previous.lower().split()[-1] in {
        "a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "using",
        "via", "with",
    }
    return has_clue and not unfinished and not text[0].islower()


def _is_wrapped(previous: str, text: str, width: int) -> bool:
    """True when text only continues a sentence that was too long for one line."""
    if text[0].islower() or previous.endswith((",", "&", "-", "(", "/")):
        return True
    return not previous.endswith((".", "!", "?")) and len(previous) >= 0.75 * width


def _project_entry(title: str, details: list[str], bulleted: bool) -> tuple[str, str]:
    name, rest = title, ""
    separators = (" | ", ": ", " – ", " — ", " - ") if bulleted or len(title) > 100 else (" | ",)
    for sep in separators:
        if sep in title:
            name, rest = title.split(sep, 1)
            break
    date = DATE_TAIL.search(name)
    if date and date.start() > 0:
        rest = f"{date.group(1)} {rest}".strip()
        name = name[: date.start()]
    return name.strip(" :|"), " ".join([rest, *details]).strip()


def _projects(lines: list[str]) -> list[tuple[str, str]]:
    """Groups the lines of the projects section into one (name, description) per project."""
    items = bullet_lines(lines)
    if not items:
        return []
    width = max(len(text) for _, text in items)
    title_bullet = items[0][0]  # "" when project names have no bullet in front of them
    found: list[tuple[str, list[str]]] = []
    previous = ""

    for i, (bullet, text) in enumerate(items):
        next_bullet = items[i + 1][0] if i + 1 < len(items) else ""
        if not found:
            is_title = True
        elif title_bullet or bullet:
            is_title = bullet == title_bullet
        else:
            # Plain line: the line right after a name describes it, and so does a wrapped line.
            is_title = (
                bool(found[-1][1])
                and (
                    _starts_a_name(previous, text, bool(next_bullet))
                    or not _is_wrapped(previous, text, width)
                )
                and len(text) <= 100
                and not text.endswith(".")
                and not DETAIL_LABEL.match(text)
            )
        if is_title:
            found.append((text, []))
        elif title_bullet and not bullet and not found[-1][1] and _is_wrapped(previous, text, width):
            found[-1] = (f"{found[-1][0]} {text}", [])  # a bulleted name that wrapped
        else:
            found[-1][1].append(text)
        previous = text

    return [_project_entry(title, details, bool(title_bullet)) for title, details in found]


def _is_job_header(text: str) -> bool:
    """True for a line that can hold a company, role, place or date rather than a description."""
    if ROLE_LABEL.match(text) or COMPANY_LABEL.match(text):
        return True
    first = re.match(r"[a-z]+", text.lower())
    return (
        len(text) <= 120
        and not text[0].islower()
        and not (first and first.group(0) in ACTION_WORDS)
        and not (text.endswith(".") and not word_set(text) & COMPANY_WORDS)
        and not DETAIL_LABEL.match(text)
    )


def _job_groups(lines: list[str]) -> list[tuple[list[str], list[str]]]:
    """Splits the experience section into (header lines, description lines) per job."""
    items = bullet_lines(lines)
    if not items:
        return []
    width = max(len(text) for _, text in items)
    bulleted_headers = bool(items[0][0])  # "• Intern, Acme (2024)" with no plain line above it
    groups: list[tuple[list[str], list[str]]] = []
    previous = ""

    for i, (bullet, text) in enumerate(items):
        if not groups:
            new_job = True
        elif bullet:
            new_job = (
                bulleted_headers
                and _is_job_header(text)
                and bool(DATES.search(text) or word_set(text) & (ROLE_WORDS | COMPANY_WORDS))
            )
        else:
            # The next bullet may come after a few header lines (company, role, dates).
            following = next((b for b, _ in items[i + 1 : i + 4] if b), "")
            names_a_job = bool(DATES.search(text) or word_set(text) & (ROLE_WORDS | COMPANY_WORDS))
            new_job = (
                bool(groups[-1][1])
                and _is_job_header(text)
                and (
                    _starts_a_name(previous, text, bool(following) or names_a_job)
                    or not _is_wrapped(previous, text, width)
                )
            )
        if new_job:
            groups.append(([text], []))
        elif not bullet and not groups[-1][1] and len(groups[-1][0]) < 4 and _is_job_header(text):
            groups[-1][0].append(text)
        else:
            groups[-1][1].append(text)
        previous = text
    return groups


def _role_score(text: str) -> int:
    """How much a text looks like a job title. "Systems Engineer" beats "Lead Square"."""
    words = re.findall(r"[a-z]+(?:-[a-z]+)*", re.sub(r"\(.*?\)", "", text.lower()))
    if not words:
        return 0
    if words[-1] in ROLE_WORDS:
        return 3
    if words[-1] in COMPANY_WORDS:
        return 0
    return 2 if words[0] in ROLE_WORDS else 1 if ROLE_WORDS & set(words) else 0


def _best_role(parts: list[str]) -> str:
    best = max(parts, key=_role_score, default="")
    return best if _role_score(best) else ""


def _split_header(line: str) -> list[str]:
    """Splits "Acme - Intern | Kochi" on its separators, but not inside brackets."""
    line = re.sub(r"\(([^()]*)\)", lambda m: "" if is_place(m.group(1)) else m.group(0), line)
    separators = r"\s*[|—–•·]+\s*|\s+-+\s+|\s+@\s*|\s+at\s+"
    parts = [tidy(p) for p in re.split(separators, f" {line} ")]
    out: list[str] = []
    for part in parts:
        before, colon, after = part.partition(": ")
        if colon and (_role_score(before) or _role_score(after)):  # "NTT Data: Cloud Intern"
            out += [before, after]
        else:
            out.append(part)
    return [p for p in out if p]


def _take_piece(parts: list[str], i: int, wanted: str) -> None:
    """Removes wanted from the comma-separated parts[i] and leaves the rest in place."""
    pieces = comma_parts(parts[i])
    pieces.remove(wanted)
    parts[i : i + 1] = [", ".join(pieces)] if pieces else []


def _job_entry(header: list[str], details: list[str]) -> tuple[str, str, str, str]:
    """(company, role, dates, description). Places are left out."""
    dates: list[str] = []
    parts: list[str] = []
    company = role = ""
    for i, line in enumerate(header):
        dates += [d.strip("()[] ") for d in DATES.findall(line)]
        line = DATES.sub(" | ", line)
        if i == 0 and len(header) == 1 and not details and ": " in line:
            line, rest = line.split(": ", 1)  # "Intern, Acme (2024): built the website"
            details = [rest]
        if ROLE_LABEL.match(line):
            role = tidy(ROLE_LABEL.sub("", line, count=1))
        elif COMPANY_LABEL.match(line):
            company = tidy(COMPANY_LABEL.sub("", line, count=1))
        else:
            line_parts = _split_header(line)
            # "Intern - Web Development" with the company on another line is one role.
            if (
                len(header) > 1
                and len(line_parts) == 2
                and line_parts[0].lower() in {"intern", "internship", "trainee"}
                and not word_set(line_parts[1]) & COMPANY_WORDS
                and not is_place(line_parts[1])
                and any(_split_header(DATES.sub("", x)) for x in header if x != header[i])
            ):
                line_parts = [" - ".join(line_parts)]
            parts += line_parts

    if not role:
        role = _best_role([piece for part in parts for piece in comma_parts(part)])
        for i, part in enumerate(parts):
            if role and role in comma_parts(part):
                _take_piece(parts, i, role)
                break

    parts = [p for p in parts if not all(is_place(piece) for piece in comma_parts(p))]
    if not company and parts:
        whole = next((p for p in parts if word_set(p) & COMPANY_WORDS), parts[0])
        pieces = comma_parts(whole)
        company = next((p for p in pieces if word_set(p) & COMPANY_WORDS), pieces[0])
        _take_piece(parts, parts.index(whole), company)
        parts = [p for p in parts if not all(is_place(piece) for piece in comma_parts(p))]
    if not role and parts:
        role = parts.pop(0)
    if not company and re.search(r"freelanc", role, re.IGNORECASE):
        company, role = "Freelance", tidy(re.sub(r"\(freelanc\w*\)", "", role, flags=re.I))
    if not company:  # the form needs a company, so show what was found and let the student fix it
        company, role = role, ""
    return company, role, ", ".join(dates), " ".join([*parts, *details]).strip()


class HeuristicLLMClient(FakeLLMClient):
    """Free, rule-based resume reader. Replace with a real model later."""

    def extract_resume(self, resume_text: str) -> dict:
        skills = [
            {"name": n, "category": c, "evidence": e} for n, c, e in _find_skills(resume_text)
        ][:60]
        sections = _split_sections(resume_text)

        projects = []
        for title, desc in _projects(sections["projects"])[:15]:
            tech = ", ".join(n for n, _, _ in _find_skills(f"{title} {desc}"))
            projects.append(
                {"name": title[:150], "description": desc[:1500], "technologies": tech[:300]}
            )

        experiences = []
        for header, details in _job_groups(sections["experience"])[:15]:
            company, role, dates, desc = _job_entry(header, details)
            experiences.append(
                {
                    "company": company[:150],
                    "role": role[:150],
                    "dates": dates[:60],
                    "description": desc[:1500],
                }
            )

        return {
            "skills": skills,
            "projects": projects,
            "experiences": experiences,
            "education": read_education(sections["education"])[:10],
        }