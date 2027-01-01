import io

import pymupdf
import pytest
from docx import Document

from app.ai.heuristic import HeuristicLLMClient, _heading_key
from app.core.errors import AppError
from app.schemas.resume import SkillItem
from app.services.extraction import extract_text
from app.services.file_validation import validate_upload
from app.services.redaction import redact


def make_pdf(text: str = "Hello world") -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def make_docx(text: str) -> bytes:
    doc = Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_valid_pdf_and_docx_are_accepted():
    assert validate_upload("cv.pdf", make_pdf()) == "pdf"
    assert validate_upload("cv.docx", make_docx("hello")) == "docx"


def test_disguised_executable_is_rejected():
    with pytest.raises(AppError) as exc:
        validate_upload("resume.pdf", b"MZ\x90\x00 not a pdf")
    assert exc.value.code == "INVALID_FILE"


def test_wrong_extension_is_rejected():
    with pytest.raises(AppError) as exc:
        validate_upload("resume.exe", b"anything")
    assert exc.value.code == "UNSUPPORTED_FILE_TYPE"


def test_empty_and_oversized_files_are_rejected():
    with pytest.raises(AppError) as exc:
        validate_upload("cv.pdf", b"")
    assert exc.value.code == "EMPTY_FILE"
    with pytest.raises(AppError) as exc:
        validate_upload("cv.pdf", b"%PDF-" + b"0" * (5 * 1024 * 1024 + 1))
    assert exc.value.code == "FILE_TOO_LARGE"


def test_redaction_hides_contacts_but_keeps_date_ranges():
    out = redact("Mail jane@example.com or call +965 5555 1234. Worked 2019 - 2023. github.com/jane")
    assert "jane@example.com" not in out
    assert "5555" not in out
    assert "github.com/jane" not in out
    assert "2019 - 2023" in out


def test_docx_extraction_and_little_text_warning():
    text, warnings = extract_text(make_docx("Python developer " * 30), "docx")
    assert "Python developer" in text
    assert warnings == []
    _, short_warnings = extract_text(make_docx("hi"), "docx")
    assert "little_text_found" in short_warnings


def test_heuristic_reader_finds_skills_and_sections():
    text = (
        "Jane Doe\nSKILLS\nPython, SQL, Docker\nPROJECTS\nLibrary App\n"
        "- Built a library system using Python and PostgreSQL\n"
        "EDUCATION\nBSc Computer Science, Example University\n"
    )
    result = HeuristicLLMClient().extract_resume(text)
    names = {s["name"] for s in result["skills"]}
    assert {"Python", "SQL", "Docker", "PostgreSQL"} <= names
    assert result["projects"][0]["name"] == "Library App"
    assert "PostgreSQL" in result["projects"][0]["technologies"]
    assert result["education"] and result["education"][0]["degree"] == "BSc"


def read_projects(section: str) -> list[dict]:
    return HeuristicLLMClient().extract_resume(f"Jane Doe\n{section}")["projects"]


def test_project_lines_stay_together_and_stop_at_the_next_section():
    projects = read_projects(
        "ACADEMIC PROJECTS\n"
        "Water Tracker | React, FastAPI | Jan 2025 - Mar 2025\n"
        "•\nBuilt a live map that shows every ferry on the network and updates the position\n"
        "of each boat every few seconds.\n"
        "• Designed the database\n"
        "Webcam Abuse Detector\n"
        "• Detects apps that open the camera without asking\n"
        "Technologies used: Python\n"
        "CERTIFICATIONS & ACHIEVEMENTS\n"
        "Won a college hackathon\n"
    )
    assert [p["name"] for p in projects] == ["Water Tracker", "Webcam Abuse Detector"]
    assert "of each boat every few seconds." in projects[0]["description"]
    assert "Jan 2025 - Mar 2025" in projects[0]["description"]
    assert "Python" in projects[1]["technologies"]
    assert "hackathon" not in projects[1]["description"]


def test_bulleted_project_names():
    projects = read_projects(
        "Projects:\n"
        "• Water Tracker: shows ferries on a live map using React and keeps\n"
        "the timetable up to date.\n"
        "• Webcam Detector: warns when an app opens the camera.\n"
        "Co-curricular Activities\n"
        "• Member of the coding club\n"
    )
    assert [p["name"] for p in projects] == ["Water Tracker", "Webcam Detector"]
    assert projects[0]["description"].endswith("the timetable up to date.")


def test_projects_with_plain_paragraphs():
    projects = read_projects(
        "PROJECTS\n"
        "Water Tracker (2025)\n"
        "A website that shows ferries on a live map and lets people plan their trip by\n"
        "Station or by time.\n"
        "RISC-V Processor\n"
        "A processor with extra instructions for AI.\n"
        "P O S I T I O N S\n"
        "Class representative\n"
    )
    assert [p["name"] for p in projects] == ["Water Tracker", "RISC-V Processor"]


@pytest.mark.parametrize("line", ["Library App", "Project Management System", "Skills: Python"])
def test_ordinary_lines_are_not_section_headings(line):
    assert _heading_key(line) is None


def test_no_projects_section_gives_no_projects():
    assert read_projects("SKILLS\nPython") == []


def test_academic_background_is_education():
    assert _heading_key("Academic Background") == "education"


def make_bulleted_pdf(rows: list[tuple[str, str]]) -> bytes:
    """Names sit at the left margin; bullet text and its wrapped lines are indented."""
    doc = pymupdf.open()
    page = doc.new_page()
    y = 60
    for kind, text in rows:
        if kind == "bullet":
            page.insert_text((54, y), "\u00b7", fontsize=9)
        page.insert_text((36 if kind == "name" else 72, y), text, fontsize=9)
        y += 13
    data = doc.tobytes()
    doc.close()
    return data


def test_project_name_after_a_long_bullet_starts_a_new_project():
    rows = [
        ("name", "PROJECTS"),
        ("name", "Live Water Metro Tracking System (Internship at Kochi Metro Rail Limited)"),
        ("bullet", "Engineered scalable FastAPI REST endpoints and MongoDB schemas to stream live telemetry for 19+ ferries across 12+"),
        ("wrap", "terminal stations to thousands of users"),
        ("bullet", "Programmed Leaflet.js / OpenStreetMap visualizations that updated vessel positions in real time with Google"),
        ("wrap", "Maps links and zero UI lag in every browser that we tested during the whole internship at the company office"),
        ("name", "ML-Webcam Access Abuse Detection System"),
        ("bullet", "Built a Python anomaly-detection pipeline (Isolation Forest) to flag suspicious webcam access beyond standard"),
        ("wrap", "permission controls"),
        ("bullet", "Implemented real-time behavioral analysis, data preprocessing, and alerting for a privacy-focused monitoring tool"),
        ("name", "EDUCATION"),
    ]
    text, _ = extract_text(make_bulleted_pdf(rows), "pdf")
    projects = HeuristicLLMClient().extract_resume(text)["projects"]
    assert [p["name"] for p in projects] == [
        "Live Water Metro Tracking System (Internship at Kochi Metro Rail Limited)",
        "ML-Webcam Access Abuse Detection System",
    ]
    assert "with Google Maps links" in projects[0]["description"]
    assert projects[1]["description"].endswith("monitoring tool")
    assert projects[1]["technologies"] == "Python"


def read_jobs(section: str) -> list[tuple[str, str]]:
    jobs = HeuristicLLMClient().extract_resume(f"Jane Doe\n{section}")["experiences"]
    return [(j["company"], j["role"]) for j in jobs]


def test_job_from_pdf_keeps_bullets_in_the_description():
    rows = [
        ("name", "EXPERIENCE"),
        ("name", "Kochi Metro Rail Ltd., Ernakulam, India - Intern"),
        ("name", "May 2025 - Jul 2025"),
        ("bullet", "Developed a Water Metro Schedule & Live Tracking website for passengers that shows each ferry on a map"),
        ("wrap", "of Kochi"),
        ("bullet", "Designed the database and the API"),
        ("name", "Acme Technologies Pvt. Ltd. - Web Developer"),
        ("bullet", "Built the company website"),
        ("name", "EDUCATION"),
    ]
    text, _ = extract_text(make_bulleted_pdf(rows), "pdf")
    jobs = HeuristicLLMClient().extract_resume(text)["experiences"]
    assert [(j["company"], j["role"]) for j in jobs] == [
        ("Kochi Metro Rail Ltd.", "Intern"),
        ("Acme Technologies Pvt. Ltd.", "Web Developer"),
    ]
    assert [j["dates"] for j in jobs] == ["May 2025 - Jul 2025", ""]
    assert jobs[0]["description"].startswith("Developed a Water Metro")
    assert jobs[0]["description"].endswith("Designed the database and the API")


@pytest.mark.parametrize(
    "header",
    [
        "Software Intern at Google\nJun 2024 - Aug 2024",
        "Google\nSoftware Intern | Bengaluru, India | 2024",
        "Software Intern, Google, Bengaluru (Jun 2024 – Present)",
        "Google, Bengaluru\nJun 2024 - Aug 2024\nSoftware Intern",
        "Software Intern | Remote\nGoogle",
        "Google — Software Intern",
    ],
)
def test_common_job_header_layouts(header):
    section = f"WORK EXPERIENCE\n{header}\n• Built an internal tool\n• Fixed bugs\n"
    assert read_jobs(section) == [("Google", "Software Intern")]


def test_jobs_without_bullet_characters():
    section = (
        "INTERNSHIPS\nAcme Ltd - Data Analyst Intern\nDeveloped a sales dashboard\n"
        "Worked with the finance team\nRed Hat - Trainee\nTested the installer\n"
    )
    assert read_jobs(section) == [("Acme Ltd", "Data Analyst Intern"), ("Red Hat", "Trainee")]


def test_jobs_written_as_bullets():
    section = "EXPERIENCE\n• Intern, Acme Ltd (2024): built the website\n• Volunteer, Red Cross (2023)\n"
    assert read_jobs(section) == [("Acme Ltd", "Intern"), ("Red Cross", "Volunteer")]


@pytest.mark.parametrize(
    ("header", "company", "role"),
    [
        ("Kochi Metro Rail Ltd., Ernakulam, India — Intern | June 2025", "Kochi Metro Rail Ltd.", "Intern"),
        ("Infosys | Systems Engineer | Mysore, India | Jul 2023 – Present", "Infosys", "Systems Engineer"),
        ("Systems Engineer | Jul 2023 – Present\nInfosys, Mysore", "Infosys", "Systems Engineer"),
        ("Tata Consultancy Services\nJan 2024 - Apr 2024\nAssistant Systems Engineer", "Tata Consultancy Services", "Assistant Systems Engineer"),
        ("Frontend Developer Intern, Zoho Corporation | 05/2024 - 07/2024", "Zoho Corporation", "Frontend Developer Intern"),
        ("Intern - Web Development | May 2024\nCodeClause", "CodeClause", "Intern - Web Development"),
        ("CodeAlpha (Remote)\nPython Programming Intern | Aug 2024 – Sep 2024", "CodeAlpha", "Python Programming Intern"),
        ("SDE Intern @ Amazon, Bangalore | May '24 - Jul '24", 'Amazon', 'SDE Intern'),
        ("Indian Space Research Organisation (ISRO), Trivandrum\nProject Trainee | 2024", "Indian Space Research Organisation (ISRO)", "Project Trainee"),
        ("Teaching Assistant\nRajagiri School of Engineering & Technology | 2024", "Rajagiri School of Engineering & Technology", "Teaching Assistant"),
        ("Campus Ambassador, IIT Bombay | 2023", "IIT Bombay", "Campus Ambassador"),
        ("Software Engineering Intern\nEngineering Solutions Pvt. Ltd., Kochi | Jun 2024 - Aug 2024", "Engineering Solutions Pvt. Ltd.", "Software Engineering Intern"),
        ("Lead Square — Product Intern | 2024", "Lead Square", "Product Intern"),
        ("Oasis Infobyte | Virtual Internship | 1 month", "Oasis Infobyte", "Virtual Internship"),
        ("Web Developer (Freelance) | 2023 - Present", "Freelance", "Web Developer"),
        ("NTT Data: Cloud Intern | June 2024", "NTT Data", "Cloud Intern"),
        ("Deloitte Australia (Forage)\nData Analytics Job Simulation | June 2025", "Deloitte Australia (Forage)", "Data Analytics Job Simulation"),
        ("Role: ML Intern\nCompany: Acme AI\nDuration: 2 months", "Acme AI", "ML Intern"),
        ("Barista, Starbucks, London | 2022 - 2023", "Starbucks", "Barista"),
        ("Member Technical Staff | Oracle | Hyderabad", "Oracle", "Member Technical Staff"),
        ("Wipro Limited, Chennai\nProject Engineer | Aug 2022 - Jul 2023", "Wipro Limited", "Project Engineer"),
        ("Android Developer Intern at Byju's | Jan 2023 - Mar 2023", "Byju's", 'Android Developer Intern'),
        ("Google Developer Student Clubs, MEC\nCore Team Member | 2023 - 2024", "Google Developer Student Clubs", "Core Team Member"),
        ("Internshala Trainings | Web Development Trainee | Dec 2022", "Internshala Trainings", "Web Development Trainee"),
        ("KSEB, Kozhikode — Industrial Visit Intern | June 2024", "KSEB", "Industrial Visit Intern"),
        ("Research Intern, National Institute of Technology Calicut | Summer 2024", "National Institute of Technology Calicut", "Research Intern"),
        ("Software Developer\nUST Global, Trivandrum, Kerala\n2023 - Present", "UST Global", "Software Developer"),
        ("AICTE Edunet Foundation — AI & ML Intern | Jan 2025 - Feb 2025", "AICTE Edunet Foundation", "AI & ML Intern"),
        ("Bharat Electronics Limited (BEL) | Graduate Apprentice | 2024", "Bharat Electronics Limited (BEL)", "Graduate Apprentice"),
        ("Graphic Designer, Freelance | 2022 - Present", "Freelance", "Graphic Designer"),
        ("Cybersecurity Intern | Palo Alto Networks | AICTE | 2024", "Palo Alto Networks", "Cybersecurity Intern"),
        ("Machine Learning Engineer\nSwiggy · Full-time · Bengaluru | Mar 2024 - Present", "Swiggy", "Machine Learning Engineer"),
        ("Summer Intern (Data Science), Reliance Jio | May 2024", "Reliance Jio", "Summer Intern (Data Science)"),
        ("PwC India | Associate Consultant | Kolkata", "PwC India", "Associate Consultant"),
        ("Milma Dairy, Ernakulam\nMarketing | 2021", "Milma Dairy", "Marketing"),
    ],
)
def test_job_lines_students_write(header, company, role):
    section = f"EXPERIENCE\n{header}\n• Built an internal tool\n• Fixed bugs in the API\nSKILLS\nSQL"
    assert read_jobs(section) == [(company, role)]


def make_placed_pdf(pages: list[list[tuple[float, float, str]]]) -> bytes:
    doc = pymupdf.open()
    for pieces in pages:
        page = doc.new_page()
        for x, y, text in pieces:
            page.insert_text((x, y), text, fontsize=9)
    data = doc.tobytes()
    doc.close()
    return data


def read_resume(data: bytes, file_type: str) -> dict:
    text, _ = extract_text(data, file_type)
    return HeuristicLLMClient().extract_resume(text)


def jobs_in(result: dict) -> list[tuple[str, str]]:
    return [(j["company"], j["role"]) for j in result["experiences"]]


def test_date_on_the_right_edge_joins_its_own_job():
    # The date is stored last in the file, as many resume builders do.
    result = read_resume(
        make_placed_pdf([[
            (36, 50, "EXPERIENCE"),
            (36, 63, "Kochi Metro Rail Ltd., Ernakulam, India - Intern"),
            (54, 76, "\u00b7"), (72, 76, "Built a live-tracking web application"),
            (36, 89, "PROJECTS"),
            (36, 102, "Chat App"),
            (54, 115, "\u00b7"), (72, 115, "Made in React"),
            (520, 63, "June 2025"),
        ]]),
        "pdf",
    )
    assert jobs_in(result) == [("Kochi Metro Rail Ltd.", "Intern")]
    assert result["experiences"][0]["dates"] == "June 2025"
    assert result["experiences"][0]["description"] == "Built a live-tracking web application"
    assert [p["name"] for p in result["projects"]] == ["Chat App"]


def test_two_column_pdf_is_read_one_column_at_a_time():
    side = ["SKILLS", "Python", "SQL", "Docker", "LANGUAGES", "English", "Hindi", "INTERESTS", "Chess"]
    main = [
        "EXPERIENCE", "Software Intern", "Acme Technologies Pvt Ltd | Jun 2025 - Aug 2025",
        "- Built the billing page for the customer portal", "- Fixed bugs in the API",
        "QA Tester", "Beta Labs | Jan 2025", "- Tested the release", "PROJECTS", "Chat App",
        "- Made a chat app in React",
    ]
    pieces = [(36, 60 + 13 * i, t) for i, t in enumerate(side)]
    pieces += [(220, 60 + 13 * i, t) for i, t in enumerate(main)]
    result = read_resume(make_placed_pdf([sorted(pieces, key=lambda p: p[1])]), "pdf")
    assert jobs_in(result) == [
        ("Acme Technologies Pvt Ltd", "Software Intern"), ("Beta Labs", "QA Tester"),
    ]
    assert [p["name"] for p in result["projects"]] == ["Chat App"]


def test_job_that_continues_on_the_next_page():
    result = read_resume(
        make_placed_pdf([
            [
                (36, 700, "EXPERIENCE"), (36, 713, "Acme Ltd - Backend Developer"),
                (54, 726, "\u00b7"), (72, 726, "Built services for every customer and the"),
                (280, 820, "Page 1 of 2"),
            ],
            [(72, 50, "Regional partners"), (54, 63, "\u00b7"), (72, 63, "Wrote tests")],
        ]),
        "pdf",
    )
    assert jobs_in(result) == [("Acme Ltd", "Backend Developer")]
    assert result["experiences"][0]["description"] == (
        "Built services for every customer and the Regional partners Wrote tests"
    )


def test_word_lists_and_tables_stay_in_order():
    doc = Document()
    doc.add_paragraph("EXPERIENCE")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Acme Ltd - Web Intern"
    table.cell(0, 1).text = "June 2025"
    table.cell(1, 0).merge(table.cell(1, 1)).text = "Built the site"
    doc.add_paragraph("PROJECTS")
    for name, detail in (("Chat App", "Made in React"), ("Maze Solver", "Made in Java")):
        doc.add_paragraph(name)
        doc.add_paragraph(detail, style="List Bullet")
    buf = io.BytesIO()
    doc.save(buf)
    result = read_resume(buf.getvalue(), "docx")
    assert jobs_in(result) == [("Acme Ltd", "Web Intern")]
    assert result["experiences"][0]["description"] == "Built the site"
    assert result["experiences"][0]["dates"] == "June 2025"
    assert [p["name"] for p in result["projects"]] == ["Chat App", "Maze Solver"]


def test_skills_use_the_fixed_category_names():
    skills = HeuristicLLMClient().extract_resume("SKILLS\nPython, FastAPI, MongoDB, Git, OOP")["skills"]
    assert {s["name"]: s["category"] for s in skills} == {
        "Python": "Programming languages",
        "FastAPI": "Web and frameworks",
        "MongoDB": "Databases",
        "Git": "Tools and platforms",
        "OOP": "Core concepts",
    }


def test_old_category_names_are_updated_and_typed_ones_are_kept():
    assert SkillItem(name="Java", category="language").category == "Programming languages"
    assert SkillItem(name="Welding", category="Workshop").category == "Workshop"
