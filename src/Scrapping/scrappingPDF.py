"""Read completed SIGAA course records using Poppler's layout-preserving output."""

import re
import subprocess

import pandas as pd


PERIOD = re.compile(r"(\d{4})[./](\d+)")
COURSE = re.compile(r"[A-Z]+\d+(?:\.\d+)?")


def passing_courses(text):
    """Use final average and official status from the same academic record.

    A course can be taken again only after failed attempts, so a transcript holds at most one
    passing record per course. Failed attempts are discarded and the passing record is kept; a
    second passing record for the same course is reported as an inconsistent transcript.
    """
    records = {}
    recognized = False
    previous = ""
    for line in text.splitlines():
        fields = line.split()
        if not fields:
            previous = ""
            continue
        term = PERIOD.fullmatch(fields[0])
        if term and len(fields) >= 4:
            recognized = True
            if fields[-1] in {"APR", "APRN"}:
                # SIGAA may place a curriculum marker before the course code.
                code_index = 2 if fields[1] in {"*", "@", "#"} else 1
                code = fields[code_index]
                average = fields[-2].replace(",", ".")
                if COURSE.fullmatch(code) and re.fullmatch(r"\d+(?:\.\d+)?", average):
                    grade = float(average)
                    period = tuple(map(int, term.groups()))
                    if 6 <= grade <= 10:
                        if code in records:
                            raise ValueError(f"Course {code} has more than one passing record.")
                        instructor = previous if re.search(r"\(\d+\s*h\)", previous) else ""
                        records[code] = (period, instructor, grade)
        previous = line.strip()

    if not recognized:
        raise ValueError("No SIGAA transcript rows found. Check the PDF text layout.")
    rows = [(code, teacher, grade) for code, (_, teacher, grade) in records.items()]
    return pd.DataFrame(rows, columns=["Componente Curricular", "Docente", "Média"]).set_index(
        "Componente Curricular"
    )


def get_data_from_history_file(pdf_path, save_csv=False):
    text = subprocess.check_output(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf_path), "-"], encoding="utf-8"
    )
    result = passing_courses(text)
    if save_csv:
        result.to_csv("disciplinas_concatenadas.csv", encoding="utf-8")
    return result
