"""Reads the education section into one entry per school or college."""
import re

from app.ai.text_parts import DATES, bullet_lines, comma_parts, is_place, tidy, word_set

MISSING_INSTITUTION = "Add the institution name"

INSTITUTION_WORDS = {
    "academy", "campus", "college", "convent", "ghss", "gurukul", "gvhss", "hss", "iiit", "iim", "iit", "institute",
    "institution", "nit", "polytechnic", "school", "university", "vidyalaya", "vidyapeetham",
    "vidyapeeth", "vidyamandir", "vidya",
}
BOARD_WORDS = {"board", "cbse", "cisce", "icse", "igcse", "isc", "nios"}
FIELD_WORDS = {
    "accounting", "administration", "ai", "applications", "architecture", "arts", "biology",
    "biotechnology", "business", "chemistry", "civil", "commerce", "communication", "computer",
    "computing", "cs", "cse", "cyber", "cybersecurity", "data", "design", "ece", "economics",
    "eee", "electrical", "electronics", "engineering", "english", "finance", "humanities",
    "information", "intelligence", "journalism", "law", "management", "marketing", "mathematics",
    "maths", "mechanical", "medicine", "nursing", "pcb", "pcm", "pcmb", "pharmacy", "physics",
    "psychology", "robotics", "science", "sciences", "software", "statistics", "stream",
    "technology",
}
# Names that are only complete with their place: "College of Engineering, Trivandrum".
NEEDS_PLACE = re.compile(
    r"^(?:indian|national|international) institute\b|^college of \w+$|^(?:govt|government)\b"
    r"|^(?:iit|nit|iiit|iim)$",
    re.IGNORECASE,
)

_NUMBER = r"\d{1,3}(?:\.\d+)?"
GRADE = re.compile(
    rf"\b(?:CGPA|SGPA|GPA|CPI|percentage|score|marks|aggregate)\b\s*[:\-–]?\s*(?:of\s+)?"
    rf"{_NUMBER}(?:\s*/\s*{_NUMBER})?\s*%?"
    rf"|{_NUMBER}(?:\s*/\s*{_NUMBER})?\s*(?:CGPA|SGPA|GPA|CPI)\b"
    rf"|{_NUMBER}\s*(?:%|percent\b)|\bgrade\s*:\s*[A-F][+-]?(?![a-z])",
    re.IGNORECASE,
)
# A table cell that holds only a mark, such as "8.27" or "9.1/10".
BARE_MARK = re.compile(rf"\d{{3,4}}\s*/\s*\d{{3,4}}|\d\.\d+|\d{{2}}\.\d+|{_NUMBER}\s*/\s*{_NUMBER}")
SHORT_RANGE = re.compile(r"[(\[]?\b(?:19|20)\d{2}\s*[-–]\s*\d{2}\b(?![/\d])[)\]]?")
NOISE = re.compile(
    r"\(?\b(?:full|part)[- ]time\b\)?|\b(?:expected(?: graduation)?|graduat(?:ing|ed)(?: in)?|pursuing"
    r"|currently|batch(?: of)?|year of (?:passing|completion)|passed(?: out)?(?: in)?)\b\s*:?",
    re.IGNORECASE,
)

SHORT_DEGREE = (
    r"(?:Integrated |Dual Degree )?(?:[BM]\.?\s?(?:Tech|TECH|tech|Sc|SC|Com|COM|Arch|Des|Pharm|Ed|Phil|Voc|Plan)"
    r"|[BM]\.?C\.?A|[BM]\.?B\.?A|[BM]\.?[EAS]|A\.?A\.?S|A\.?[AS]|MBBS|BDS|LL\.?[BM]|Ph\.?\s?D)\.?(?![A-Za-z])"
)
LONG_DEGREE = (
    r"(?:(?:Integrated|Post[- ]?Graduate|PG|Advanced) )?"
    r"(?:Bachelor|Master|Doctor|Associate|Diploma|Degree|BTech|MTech)(?:['’]?s)?\b"
)
DEGREE = re.compile(rf"(?:{SHORT_DEGREE}|(?i:{LONG_DEGREE}))")
CLASS = re.compile(
    r"\b(?:class|grade|std\.?|standard)\s*[:-]?\s*(?:XII|XI|X|12|11|10)(?:th)?\b"
    r"|\b(?:XII|XI|X|12|11|10)(?:th|st)?\s+(?:class|grade|standard|std)\b|\b1[02]th\b|\b10\s?\+\s?2\b"
    r"|\bplus (?:two|one)\b|\b(?:higher|senior|upper) secondary\b|\bsecondary (?:school|education)\b"
    r"|\bmatriculation\b|\bintermediate\b|\bhigh school (?:diploma|certificate)\b"
    r"|\b(?:SSLC|HSC|HSE|SSC|AISSCE|AISSE|SSCE|THSLC)\b",
    re.IGNORECASE,
)
GENERIC_SCHOOL = re.compile(
    r"(?:(?:higher|senior|upper) )?(?:secondary|high) school(?: (?:certificate|examination|leaving certificate))?",
    re.IGNORECASE,
)
# Extra lines under an entry that are not a school, degree or grade.
DETAIL = re.compile(
    r"(?:relevant )?(?:course ?work|courses|subjects|activities|achievements|awards|honou?rs|thesis"
    r"|project|minor|speciali[sz]ation|electives|(?:summa |magna )?cum laude|first class|distinction|dean|scholarship|gold medal|member|president|secured|ranked|won|recipient)\b",
    re.IGNORECASE,
)
TABLE_HEADINGS = {
    "board", "cgpa", "class", "course", "college", "degree", "examination", "exam", "grade",
    "institute", "institution", "marks", "name", "of", "passing", "percentage", "qualification",
    "school", "score", "university", "year", "or", "and", "gpa", "duration", "the", "stream",
}
LABEL = re.compile(
    r"(?:degree|course|qualification|institut(?:e|ion)|college|school|university|board|year|duration"
    r"|period|stream|field of study)(?: name)?\s*:\s*",
    re.IGNORECASE,
)
# Also short for a US state, as in "Cambridge, MA".
STATE_OR_DEGREE = {"MA", "ME", "MS"}
KEYS = ("institution", "degree", "field", "grade", "dates")


def read_education(lines: list[str]) -> list[dict]:
    items = bullet_lines(_join_wrapped_dates(lines))
    entries: list[dict] = []
    for bullet, text in items:
        is_detail = bool(DETAIL.match(text)) or (bool(bullet) and not items[0][0])
        if _is_table_heading(text):
            continue
        found = _read_line(text, details_only=is_detail)
        unknown = found.pop("unknown")
        if not entries or _starts_new_entry(entries[-1], found, unknown):
            if not any(found.values()) and not unknown:
                continue
            entries.append(dict.fromkeys(KEYS, ""))
        entry = entries[-1]
        for key, value in found.items():
            if value and not entry[key]:
                entry[key] = value
        for text_part in unknown:
            if not entry["institution"]:
                entry["institution"] = text_part

    limits = {"institution": 150, "degree": 150, "field": 150, "grade": 60, "dates": 60}
    return [
        {k: (e[k] or (MISSING_INSTITUTION if k == "institution" else ""))[:n] for k, n in limits.items()}
        for e in entries
        if e["institution"] or e["degree"]
    ]


def _join_wrapped_dates(lines: list[str]) -> list[str]:
    """Narrow columns can break a date: "August 2015 —" and then "May 2017"."""
    out: list[str] = []
    for line in lines:
        unfinished = out and re.search(rf"(?:{DATES.pattern})\s*[-–—]$|\d{{4}} to$", out[-1], re.I)
        if unfinished and DATES.match(line):
            out[-1] = f"{out[-1]} {line}"
        else:
            out.append(line)
    return out


def _starts_new_entry(entry: dict, found: dict, unknown: list[str]) -> bool:
    if any(found[key] and entry[key] for key in ("institution", "degree")):
        return True
    only_dates = bool(found["dates"]) and not unknown and not any(
        found[key] for key in ("institution", "degree", "field", "grade")
    )
    if only_dates and entry["dates"]:  # dates written above the next school
        return True
    # A short name we do not recognise, such as "RSET", after an entry that is already complete.
    return bool(unknown) and bool(entry["institution"] and entry["degree"])


def _is_table_heading(text: str) -> bool:
    found = word_set(text)
    return "|" in text and len(found) > 1 and found <= TABLE_HEADINGS


def _read_line(text: str, details_only: bool) -> dict:
    found: dict = {**dict.fromkeys(KEYS, ""), "unknown": []}

    def take(pattern: re.Pattern, source: str) -> tuple[list[str], str]:
        return [m.group(0) for m in pattern.finditer(source)], pattern.sub(" | ", source)

    grades, text = take(GRADE, text)
    short, text = take(SHORT_RANGE, text)
    dates, text = take(DATES, text)
    found["dates"] = ", ".join(d.strip("()[] ") for d in [*short, *dates])
    if grades:
        found["grade"] = re.sub(r"\s*[:–-]\s*", " ", grades[0], count=1).strip()
    if details_only:
        return found

    text = NOISE.sub(" ", text)
    for part in re.split(r"\s*[|–—•·;]+\s*|\s+[-/]+\s+", text):
        part = LABEL.sub("", tidy(part), count=1)
        if DEGREE.match(part) or CLASS.match(part):  # "MBA from Acme College"
            for piece in re.split(r"\s+(?:from|at)\s+", part):
                _read_part(tidy(piece), found)
        else:
            _read_part(part, found)
    return found


def _read_part(part: str, found: dict) -> None:
    """Sorts one piece of a line, such as "Gulf Indian School, Kuwait", into found."""
    pieces = [tidy(p) for p in comma_parts(part)]
    for i, piece in enumerate(pieces):
        if not piece or not re.search(r"[A-Za-z0-9]", piece):
            continue
        if word_set(piece) and word_set(piece) <= TABLE_HEADINGS and not re.search(r"\d", piece):
            continue  # a label, such as "Institution"
        if piece in STATE_OR_DEGREE and i > 0 and not _may_hold_degree_next(pieces[i - 1]):
            continue
        if BARE_MARK.fullmatch(piece):
            found["grade"] = found["grade"] or piece
        elif _is_institution(piece):
            _add_institution(piece, pieces[i + 1 : i + 2], found)
        elif DEGREE.match(piece):
            _add_degree(piece, found)
        elif CLASS.search(piece) or word_set(piece) & BOARD_WORDS:
            _add_class(piece, found)
        elif is_place(piece):
            continue
        elif word_set(piece) & FIELD_WORDS:
            found["field"] = found["field"] or piece.strip("()")
        elif (i == 0 or not found["institution"]) and len(piece) <= 80 and not piece.endswith("."):
            found["unknown"].append(piece)


def _may_hold_degree_next(before: str) -> bool:
    return _is_institution(before) or is_place(before)


def _is_institution(piece: str) -> bool:
    bare = re.sub(r"\(.*?\)", "", piece).strip()
    if GENERIC_SCHOOL.fullmatch(bare) or DEGREE.match(bare):
        return False
    return bool(word_set(bare) & INSTITUTION_WORDS) and not re.search(
        r"\b(?:certificate|examination|diploma)\b", bare, re.IGNORECASE
    )


def _can_be_place(piece: str) -> bool:
    known = is_place(piece)
    one_word = bool(re.fullmatch(r"[A-Z][a-z]+", piece)) and not word_set(piece) & FIELD_WORDS
    return known or one_word


def _add_institution(piece: str, following: list[str], found: dict) -> None:
    inside = re.search(r"\(([^()]*)\)", piece)
    if inside and CLASS.search(inside.group(1)):  # "Gulf Indian School (Class XII)"
        _add_class(inside.group(1), found)
        piece = tidy(piece.replace(inside.group(0), ""))
    if following and NEEDS_PLACE.search(piece) and _can_be_place(following[0]):
        piece = f"{piece}, {following[0]}"
    # "School of Engineering, Cochin University" is one institution in two pieces.
    found["institution"] = f"{found['institution']}, {piece}" if found["institution"] else piece


def _add_degree(piece: str, found: dict) -> None:
    short = re.match(SHORT_DEGREE, piece)
    inside = [tidy(x) for x in re.findall(r"\(([^()]*)\)", piece)]
    bare = tidy(re.sub(r"\([^()]*\)", " ", piece))
    honours = next((x for x in inside if re.fullmatch(r"hon(?:ou?r)?s?\.?", x, re.I)), "")
    name, _, field = re.sub(r"\s+", " ", bare).partition(" in ")
    if short:
        rest = name[len(short.group(0)) :].strip(" :-")
        name, field = short.group(0).strip(), field or rest
    if honours:
        name = f"{name} ({honours})"
    if not field:
        field = next((x for x in inside if x != honours and not DEGREE.match(x)), "")
    if found["degree"]:
        return
    found["degree"] = name
    found["field"] = tidy(field) or found["field"]


def _add_class(piece: str, found: dict) -> None:
    for inside in re.findall(r"\(([^()]*)\)", piece):  # "Class XII (Science)"
        if word_set(inside) & FIELD_WORDS and not CLASS.search(inside):
            found["field"] = found["field"] or tidy(inside)
            piece = tidy(piece.replace(f"({inside})", ""))
    # The board and the class can be two pieces: "CBSE, Class XII".
    found["degree"] = f"{found['degree']}, {piece}" if found["degree"] else piece
