"""Small pieces shared by the rules that read resume sections."""
import re

BULLETS = (
    "-", "•", "*", "–", "—", "·", "▪", "▫", "●", "○", "◦", "■", "□", "►", "▸", "➢", "➤", "✓",
    "❖", "◆", "\uf0b7", "\uf0a7", "\uf0d8",  # the last three are Word and PDF symbol-font bullets
)
_MONTH_YEAR = (
    r"(?:(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?|summer|winter|spring)\s+"
    r"|\d{1,2}/)?(?:(?:19|20)(?:\d{2}|XX)|['’]\d{2})\b"
)
DATES = re.compile(
    rf"[(\[]?(?<![\w/])(?:{_MONTH_YEAR}|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)"
    rf"\s*(?:-|–|—|to)\s*(?:{_MONTH_YEAR}|present|current|ongoing|now)\b[)\]]?"
    rf"|[(\[]?(?<![\w/]){_MONTH_YEAR}[)\]]?",
    re.IGNORECASE,
)
PLACE_WORDS = {
    "ahmedabad", "bangalore", "bengaluru", "chennai", "cochin", "delhi", "dubai", "ernakulam",
    "gurgaon", "gurugram", "hybrid", "hyderabad", "india", "karnataka", "kerala", "kochi",
    "kolkata", "maharashtra", "mumbai", "new", "nadu", "noida", "office", "on-site", "online",
    "onsite", "pune", "remote", "tamil", "telangana", "thiruvananthapuram", "thrissur",
    "trivandrum", "uae", "uk", "usa", "abu", "alappuzha", "amritsar", "andhra", "arabia",
    "bahrain", "bhopal", "canada", "chandigarh", "coimbatore", "dhabi", "doha", "goa", "gujarat",
    "haryana", "idukki", "indore", "jaipur", "kannur", "kasaragod", "kollam", "kottayam",
    "kozhikode", "kuwait", "lucknow", "madurai", "malappuram", "mangalore", "manipal", "muscat",
    "mysore", "mysuru", "nagpur", "oman", "palakkad", "pathanamthitta", "patna", "pradesh",
    "punjab", "qatar", "rajasthan", "riyadh", "salem", "saudi", "sharjah", "singapore",
    "thiruvalla", "tiruchirappalli", "trichy", "uttar", "vellore", "visakhapatnam", "warangal",
    "wayanad",
}


def bullet_lines(lines: list[str]) -> list[tuple[str, str]]:
    """(bullet, text) for each line. A bullet sitting alone joins the line after it."""
    out: list[tuple[str, str]] = []
    waiting = ""
    for line in lines:
        bullet = line[0] if line.startswith(BULLETS) else ""
        text = line[1:].strip() if bullet else line
        if bullet and not text:
            waiting = bullet
            continue
        out.append((bullet or waiting, text))
        waiting = ""
    return out


def word_set(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+(?:-[a-z]+)*", text.lower()))


def comma_parts(text: str) -> list[str]:
    """Splits on commas but keeps "Acme, Inc." in one piece."""
    return [p.strip() for p in re.split(r",\s*(?!(?:inc|ltd|llc|llp|pvt)\b)", text, flags=re.I) if p.strip()]


def is_place(text: str) -> bool:
    return bool(word_set(text)) and word_set(text) <= PLACE_WORDS


def tidy(text: str) -> str:
    text = text.strip(" |,;:–—-")
    if text.count("(") != text.count(")"):
        text = text.strip("() ")
    return text
