"""Education sections in the many ways students write them."""
import io

import pymupdf
import pytest
from docx import Document

from app.ai.heuristic import HeuristicLLMClient
from app.services.extraction import extract_text

KEYS = ("institution", "degree", "field", "grade", "dates")

CASES = [   (   'Rajagiri School of Engineering & Technology, Ernakulam, Kerala | 2023 – 2027 '
        '(Full-time)\n'
        'Bachelor of Technology in Computer Science and Engineering | CGPA: 8.27\n'
        'Gulf Indian School, Kuwait — CBSE (Class XII), 83% | 2022 – 2023 (Full-time)\n'
        'Gulf Indian School, Kuwait — CBSE (Class X), 89.6% | 2020 – 2021 (Full-time)',
        [   (   'Rajagiri School of Engineering & Technology',
                'Bachelor of Technology',
                'Computer Science and Engineering',
                'CGPA 8.27',
                '2023 – 2027'),
            ('Gulf Indian School', 'CBSE (Class XII)', '', '83%', '2022 – 2023'),
            ('Gulf Indian School', 'CBSE (Class X)', '', '89.6%', '2020 – 2021')]),
    (   'B.Tech in Computer Science, CUSAT | 2022-26\n'
        'CGPA: 8.9/10\n'
        'Class XII, Kendriya Vidyalaya, Kochi | 2022\n'
        'Percentage: 92%',
        [   ('CUSAT', 'B.Tech', 'Computer Science', 'CGPA 8.9/10', '2022-26'),
            ('Kendriya Vidyalaya', 'Class XII', '', 'Percentage 92%', '2022')]),
    (   'Course | Institution | Year | CGPA/Percentage\n'
        'B.Tech (CSE) | Model Engineering College | 2021-2025 | 8.1\n'
        'Class 12 | St. Thomas Higher Secondary School | 2021 | 95.5%\n'
        'Class 10 | St. Thomas Higher Secondary School | 2019 | 98%',
        [   ('Model Engineering College', 'B.Tech', 'CSE', '8.1', '2021-2025'),
            ('St. Thomas Higher Secondary School', 'Class 12', '', '95.5%', '2021'),
            ('St. Thomas Higher Secondary School', 'Class 10', '', '98%', '2019')]),
    (   'Indian Institute of Technology, Bombay\n'
        'B.Tech. Mechanical Engineering\n'
        'Aug 2020 - May 2024\n'
        'GPA: 9.1\n'
        'Relevant coursework: Thermodynamics, Design at scale, College physics',
        [   (   'Indian Institute of Technology, Bombay',
                'B.Tech.',
                'Mechanical Engineering',
                'GPA 9.1',
                'Aug 2020 - May 2024')]),
    (   'Bachelor of Engineering (Electronics and Communication)\n'
        'Anna University, Chennai | 2019 - 2023\n'
        'Higher Secondary (HSC)\n'
        'DAV School | 2019 | 91%',
        [   (   'Anna University',
                'Bachelor of Engineering',
                'Electronics and Communication',
                '',
                '2019 - 2023'),
            ('DAV School', 'Higher Secondary (HSC)', '', '91%', '2019')]),
    (   '• BCA, Christ University, Bangalore (2021 - 2024) - 8.5 CGPA\n'
        '• Plus Two (Science), Bhavans Vidya Mandir | 2021',
        [   ('Christ University', 'BCA', '', '8.5 CGPA', '2021 - 2024'),
            ('Bhavans Vidya Mandir', 'Plus Two', 'Science', '', '2021')]),
    (   'Stanford University\n'
        'Master of Science in Computer Science | Expected June 2026\n'
        '- Member of the college coding club\n'
        '- Relevant coursework: Algorithms\n'
        'University of Delhi\n'
        'B.Sc. (Hons) Physics | 2020 - 2023',
        [   ('Stanford University', 'Master of Science', 'Computer Science', '', 'June 2026'),
            ('University of Delhi', 'B.Sc. (Hons)', 'Physics', '', '2020 - 2023')]),
    (   'MBA from Indian Institute of Management, Ahmedabad | 2022 - 2024\n'
        'B.Com, University of Mumbai | 2019 - 2022',
        [   ('Indian Institute of Management, Ahmedabad', 'MBA', '', '', '2022 - 2024'),
            ('University of Mumbai', 'B.Com', '', '', '2019 - 2022')]),
    (   'Government Engineering College, Thrissur | 2022 - 2026\n'
        'B.Tech in Information Technology, CGPA - 7.9\n'
        'SSLC, Little Flower Convent, 2020, 97%',
        [   (   'Government Engineering College, Thrissur',
                'B.Tech',
                'Information Technology',
                'CGPA 7.9',
                '2022 - 2026'),
            ('Little Flower Convent', 'SSLC', '', '97%', '2020')]),
    (   'Bachelor of Computer Applications (BCA)\n'
        "St. Joseph's College, Irinjalakuda\n"
        '2021 – 2024 | Percentage: 78.5%',
        [   (   "St. Joseph's College",
                'Bachelor of Computer Applications',
                '',
                'Percentage 78.5%',
                '2021 – 2024')]),
    (   'VIT Vellore — B.Tech CSE (Specialization in AI) | Sep 2021 – Present\nGPA: 8.66/10.0',
        [('VIT Vellore', 'B.Tech', 'CSE', 'GPA 8.66/10.0', 'Sep 2021 – Present')]),
    (   'Diploma in Mechanical Engineering | Govt. Polytechnic College, Kalamassery | 2018 - '
        '2021 | 82%\n'
        'B.E. in Mechanical Engineering | KTU | 2021 - 2024 | 7.5 CGPA',
        [   (   'Govt. Polytechnic College, Kalamassery',
                'Diploma',
                'Mechanical Engineering',
                '82%',
                '2018 - 2021'),
            ('KTU', 'B.E.', 'Mechanical Engineering', '7.5 CGPA', '2021 - 2024')]),
    (   'The University of Manchester, UK\n'
        'MSc Data Science\n'
        '2024 - 2025\n'
        'Mar Ivanios College, Trivandrum\n'
        'BSc Statistics\n'
        '2021 - 2024',
        [   ('The University of Manchester', 'MSc', 'Data Science', '', '2024 - 2025'),
            ('Mar Ivanios College', 'BSc', 'Statistics', '', '2021 - 2024')]),
    (   '12th Grade (CBSE) - Delhi Public School, Noida - 94.2% - 2022\n'
        '10th Grade (CBSE) - Delhi Public School, Noida - 96% - 2020',
        [   ('Delhi Public School', '12th Grade (CBSE)', '', '94.2%', '2022'),
            ('Delhi Public School', '10th Grade (CBSE)', '', '96%', '2020')]),
    (   'Higher Secondary Education - Computer Science\n'
        'GHSS Edappally (Kerala State Board)\n'
        '2020-2022, 1180/1200',
        [   (   'GHSS Edappally (Kerala State Board)',
                'Higher Secondary Education',
                'Computer Science',
                '1180/1200',
                '2020-2022')]),
    (   'Master of Computer Applications, Amrita Vishwa Vidyapeetham, Kochi\n'
        'June 2023 - May 2025\n'
        'CGPA 9.02',
        [   (   'Amrita Vishwa Vidyapeetham',
                'Master of Computer Applications',
                '',
                'CGPA 9.02',
                'June 2023 - May 2025')]),
    (   'Integrated M.Sc. Mathematics, IISER Pune (2020–2025)',
        [('IISER Pune', 'Integrated M.Sc.', 'Mathematics', '', '2020–2025')]),
    (   'B.Tech Electronics & Communication Engineering (ECE)\n'
        'TKM College of Engineering, Kollam\n'
        'Batch of 2026',
        [   (   'TKM College of Engineering',
                'B.Tech',
                'Electronics & Communication Engineering',
                '',
                '2026')]),
    (   'Associate in Business Administration, August 2015 — May 2017\n'
        'Westchester Community College, Valhalla\n'
        'High School Diploma, September 2011 — June 2015\n'
        'Norwell High School, Norwell',
        [   (   'Westchester Community College',
                'Associate',
                'Business Administration',
                '',
                'August 2015 — May 2017'),
            (   'Norwell High School',
                'High School Diploma',
                '',
                '',
                'September 2011 — June 2015')]),
    (   'Bachelor of Arts in Economics\n'
        'Harvard University - Cambridge, MA\n'
        'Graduated May 2020, GPA: 3.8/4.0\n'
        'Cum Laude',
        [('Harvard University', 'Bachelor of Arts', 'Economics', 'GPA 3.8/4.0', 'May 2020')]),
    (   '2016 - 2020\nUniversity of Texas at Austin\nBS in Biology',
        [('University of Texas at Austin', 'BS', 'Biology', '', '2016 - 2020')]),
    (   'September 2015 - June 2019\n'
        'B.A. English Literature\n'
        'York University, Toronto\n'
        'September 2013 - June 2015\n'
        'High School Diploma\n'
        'Lakeside High School',
        [   ('York University', 'B.A.', 'English Literature', '', 'September 2015 - June 2019'),
            (   'Lakeside High School',
                'High School Diploma',
                '',
                '',
                'September 2013 - June 2015')]),
    (   'UNIVERSITY OF LAGOS, Nigeria\nB.Sc. Economics (Second Class Upper)\n2018',
        [('UNIVERSITY OF LAGOS', 'B.Sc.', 'Economics', '', '2018')]),
    (   "Master's Degree in Public Health / Boston University\nAUG 2019 - MAY 2021",
        [('Boston University', "Master's Degree", 'Public Health', '', 'AUG 2019 - MAY 2021')])]


def read(text: str) -> list[tuple[str, ...]]:
    education = HeuristicLLMClient().extract_resume(text)["education"]
    return [tuple(e[k] for k in KEYS) for e in education]


def pdf_text(pieces: list[tuple[float, float, str]]) -> str:
    doc = pymupdf.open()
    page = doc.new_page()
    for x, y, text in pieces:
        page.insert_text((x, y), text, fontsize=9)
    data = doc.tobytes()
    doc.close()
    return extract_text(data, "pdf")[0]


def docx_table_text(rows: list[list[str]]) -> str:
    doc = Document()
    doc.add_paragraph("EDUCATION")
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            table.cell(r, c).text = text
    buf = io.BytesIO()
    doc.save(buf)
    return extract_text(buf.getvalue(), "docx")[0]


@pytest.mark.parametrize(("section", "expected"), CASES)
def test_education_layouts(section, expected):
    assert read(f"EDUCATION\n{section}\nSKILLS\nPython") == expected


def test_missing_school_name_asks_the_student_to_add_it():
    assert read("EDUCATION\nB.Tech in Civil Engineering, 2024")[0][:2] == (
        "Add the institution name", "B.Tech",
    )


def test_two_degrees_side_by_side_in_a_pdf():
    text = pdf_text([
        (36, 50, "EDUCATION"),
        (42, 63, "B.S. General Education  - Graduated 2020"),
        (320, 63, "A.A. Mass Communication - Graduated 2018"),
        (42, 76, "University of Illinois, Chicago, IL"),
        (320, 76, "Harper College, Palatine, IL"),
        (36, 103, "SKILLS"),
    ])
    assert read(text) == [
        ("University of Illinois", "B.S.", "General Education", "", "2020"),
        ("Harper College", "A.A.", "Mass Communication", "", "2018"),
    ]


def test_dates_lined_up_on_the_right_are_not_a_second_entry():
    text = pdf_text([
        (36, 50, "EDUCATION"),
        (36, 63, "Anna University"), (330, 63, "2019 - 2023"),
        (36, 76, "B.E. in Civil Engineering"), (330, 76, "CGPA: 8.1"),
    ])
    assert read(text) == [
        ("Anna University", "B.E.", "Civil Engineering", "CGPA 8.1", "2019 - 2023")
    ]


def test_word_tables():
    marks = [["Course", "Institute", "Year", "Marks"], ["B.Tech CSE", "CUSAT", "2024", "8.2"]]
    labels = [["Degree", "B.Tech in CSE"], ["Institution", "CUSAT"], ["Duration", "2020 - 2024"]]
    assert read(docx_table_text(marks)) == [("CUSAT", "B.Tech", "CSE", "8.2", "2024")]
    assert read(docx_table_text(labels)) == [("CUSAT", "B.Tech", "CSE", "", "2020 - 2024")]


# Text placed at (x, y) on a page, because where it sits decides what belongs together.
PLACED = {   'your cv': (   [   (36, 50, 'EDUCATION'),
                       (   36,
                           63,
                           'Rajagiri School of Engineering & Technology, Ernakulam, Kerala'),
                       (467, 63, '2023 – 2027 (Full-time)'),
                       (   36,
                           76,
                           'Bachelor of Technology in Computer Science and Engineering | CGPA: '
                           '8.27'),
                       (36, 89, 'Gulf Indian School, Kuwait — CBSE (Class XII), 83%'),
                       (467, 89, '2022 – 2023 (Full-time)'),
                       (36, 102, 'Gulf Indian School, Kuwait — CBSE (Class X), 89.6%'),
                       (467, 102, '2020 – 2021 (Full-time)'),
                       (36, 120, 'SKILLS')],
                   [   (   'Rajagiri School of Engineering & Technology',
                           'Bachelor of Technology',
                           'Computer Science and Engineering',
                           'CGPA 8.27',
                           '2023 – 2027'),
                       ('Gulf Indian School', 'CBSE (Class XII)', '', '83%', '2022 – 2023'),
                       ('Gulf Indian School', 'CBSE (Class X)', '', '89.6%', '2020 – 2021')]),
    'green template': (   [   (36, 50, 'Education'),
                              (   36,
                                  68,
                                  'Associate in Business Administration, August 2015 — May '
                                  '2017'),
                              (36, 80, 'Westchester Community College, Valhalla'),
                              (36, 98, 'High School Diploma, September 2011 — June 2015'),
                              (36, 110, 'Norwell High School, Norwell'),
                              (36, 130, 'Skills')],
                          [   (   'Westchester Community College',
                                  'Associate',
                                  'Business Administration',
                                  '',
                                  'August 2015 — May 2017'),
                              (   'Norwell High School',
                                  'High School Diploma',
                                  '',
                                  '',
                                  'September 2011 — June 2015')]),
    'side by side': (   [   (36, 50, 'EDUCATION'),
                            (40, 70, 'B.S. General Education  - Graduated 20XX'),
                            (320, 70, 'A.A. Mass Communication – Graduated 20XX'),
                            (40, 82, 'University of Illinois, Chicago, IL'),
                            (320, 82, 'University of Illinois, Chicago, IL'),
                            (36, 110, 'SKILLS'),
                            (36, 122, 'Python')],
                        [   ('University of Illinois', 'B.S.', 'General Education', '', '20XX'),
                            (   'University of Illinois',
                                'A.A.',
                                'Mass Communication',
                                '',
                                '20XX')]),
    'side, uneven': (   [   (36, 50, 'EDUCATION'),
                            (40, 70, 'B.S. General Education  - Graduated 20XX'),
                            (320, 70, 'A.A. Mass Communication – Graduated 20XX'),
                            (40, 82, 'University of Illinois, Chicago, IL'),
                            (320, 82, 'University of Illinois, Chicago, IL'),
                            (40, 94, 'GPA: 3.8'),
                            (36, 110, 'SKILLS'),
                            (36, 122, 'Python')],
                        [   ('University of Illinois', 'B.S.', 'General Education', '', '20XX'),
                            (   'University of Illinois',
                                'A.A.',
                                'Mass Communication',
                                'GPA 3.8',
                                '20XX')]),
    'jakes latex': (   [   (36, 50, 'EDUCATION'),
                           (36, 63, 'Southwestern University'),
                           (440, 63, 'Georgetown, TX'),
                           (36, 76, 'Bachelor of Arts in Computer Science, Minor in Business'),
                           (440, 76, 'Aug. 2018 -- May 2021'),
                           (36, 89, 'Blinn College'),
                           (440, 89, 'Bryan, TX'),
                           (36, 102, "Associate's in Liberal Arts"),
                           (440, 102, 'Aug. 2014 -- May 2018'),
                           (36, 200, 'SKILLS')],
                       [   (   'Southwestern University',
                               'Bachelor of Arts',
                               'Computer Science',
                               '',
                               'Aug. 2018 – May 2021'),
                           (   'Blinn College',
                               "Associate's",
                               'Liberal Arts',
                               '',
                               'Aug. 2014 – May 2018')]),
    'aligned grades': (   [   (36, 50, 'EDUCATION'),
                              (36, 63, 'B.Tech in CSE, Rajagiri School of Engineering'),
                              (440, 63, 'CGPA: 8.27'),
                              (36, 76, 'Class XII, Gulf Indian School'),
                              (440, 76, 'Marks: 83%'),
                              (36, 200, 'SKILLS')],
                          [   (   'Rajagiri School of Engineering',
                                  'B.Tech',
                                  'CSE',
                                  'CGPA 8.27',
                                  ''),
                              ('Gulf Indian School', 'Class XII', '', 'Marks 83%', '')]),
    'aligned full-time': (   [   (36, 50, 'EDUCATION'),
                                 (36, 63, 'Gulf Indian School, Kuwait — CBSE (Class XII), 83%'),
                                 (440, 63, '2022 – 2023 (Full-time)'),
                                 (36, 76, 'Gulf Indian School, Kuwait — CBSE (Class X), 89.6%'),
                                 (440, 76, '2020 – 2021 (Full-time)'),
                                 (36, 200, 'SKILLS')],
                             [   (   'Gulf Indian School',
                                     'CBSE (Class XII)',
                                     '',
                                     '83%',
                                     '2022 – 2023'),
                                 (   'Gulf Indian School',
                                     'CBSE (Class X)',
                                     '',
                                     '89.6%',
                                     '2020 – 2021')]),
    'side by side, three rows': (   [   (36, 50, 'EDUCATION'),
                                        (36, 63, 'B.Tech in Civil Engineering'),
                                        (320, 63, 'Higher Secondary (Science)'),
                                        (36, 76, 'Anna University, Chennai'),
                                        (320, 76, 'DAV School, Chennai'),
                                        (36, 89, '2020 - 2024'),
                                        (320, 89, '2018 - 2020'),
                                        (36, 200, 'SKILLS')],
                                    [   (   'Anna University',
                                            'B.Tech',
                                            'Civil Engineering',
                                            '',
                                            '2020 - 2024'),
                                        (   'DAV School',
                                            'Higher Secondary',
                                            'Science',
                                            '',
                                            '2018 - 2020')]),
    'green, date wraps': (   [   (36, 50, 'Education'),
                                 (   36,
                                     63,
                                     'Associate in Business Administration, August 2015 —'),
                                 (36, 76, 'May 2017'),
                                 (36, 89, 'Westchester Community College, Valhalla'),
                                 (36, 200, 'SKILLS')],
                             [   (   'Westchester Community College',
                                     'Associate',
                                     'Business Administration',
                                     '',
                                     'August 2015 — May 2017')])}


@pytest.mark.parametrize("name", PLACED)
def test_education_page_layouts(name):
    pieces, expected = PLACED[name]
    doc = pymupdf.open()
    page = doc.new_page()
    writer = pymupdf.TextWriter(page.rect)
    for x, y, text in pieces:
        writer.append((x, y), text, font=pymupdf.Font("helv"), fontsize=8)
    writer.write_text(page)
    text, _ = extract_text(doc.tobytes(), "pdf")
    result = HeuristicLLMClient().extract_resume(text)
    assert [tuple(e[k] for k in KEYS) for e in result["education"]] == expected
