"""_summary_.

:return: _description_
"""  # noqa: N999

from enum import Enum
from typing import Dict, Tuple

import pandas as pd

from API.fetch_data import (
    get_combined_viewset_from_json,
    get_competences_from_json,
)  # , get_jwt_token
from Scrapping import scrappingPDF
from Utils.general import DISCIPLINES, get_subject_by_semester, norm_grade


class Profile(str, Enum):
    """AI is creating summary for Profile.

    :param StrEnum: [description]
    """

    def __str__(self):
        return self.value

    HARDWARE = "HARDWARE"
    SOFTWARE = "SOFTWARE"
    IDEAL = "IDEAL"
    MEDIAN = "MEDIAN"


def get_data_from_stuprofile() -> Tuple[pd.DataFrame, Dict]:  # noqa: FA100
    """_summary_.

    :return: _description_
    """
    # Obter o token JWT (Quando utilizando API)
    # jwt_token = get_jwt_token()  # noqa: ERA001

    data = get_combined_viewset_from_json()
    # Usar quando estiver utilizando a API
    # competencias = get_competences_from_json(jwt_token)  # noqa: ERA001
    competencias = get_competences_from_json()

    materias = {m["id"]: m["codigo"].split(".")[0] for m in data["materias"]}
    docentes = {d["id"]: d["nome"] for d in data["docentes"]}

    # One row per stored instructor record, keeping the export order ("ordem").
    # The export lists records in storage order, so the last record of a
    # course-competency pair is the one submitted last (Section 4.2).
    rows = []
    unmatched = 0
    for ordem, bloom in enumerate(data["blooms"]):
        codigo = materias.get(bloom["materia"])
        if codigo is None:
            unmatched += 1
            continue
        rows.append(
            {
                "Codigo da Disciplina": codigo,
                "competencia": bloom["competencia"],
                "Docente": docentes.get(bloom["docente"], ""),
                "i_index": int(bloom["i_index"]),
                "j_index": int(bloom["j_index"]),
                "ordem": ordem,
            },
        )
    if unmatched:
        print(f"Aviso: {unmatched} registro(s) docente(s) sem disciplina correspondente foram ignorados.")

    # Stable sort: within a pair, records stay in storage order, so .iloc[-1] is the last one.
    row_df = pd.DataFrame(rows).sort_values(
        ["Codigo da Disciplina", "competencia", "ordem"], kind="stable",
    )
    row_df2 = row_df.set_index(["Codigo da Disciplina", "competencia"])

    return row_df2, competencias  # noqa: DOC201


def last_instructor_records(data_base: pd.DataFrame) -> pd.DataFrame:
    """Keep only the last stored record of each course-competency pair."""
    return data_base.groupby(level=[0, 1], sort=True).tail(1)


def get_grades_by_semester(pdf_path: str) -> Dict:
    """Restrict each curriculum semester to courses with a recorded pass."""
    grades = scrappingPDF.get_data_from_history_file(pdf_path)["Média"].to_dict()
    semesters = get_subject_by_semester()
    for semester, courses in semesters.items():
        semesters[semester] = {
            code: {**course, "Nota": norm_grade(grades[code])}
            for code, course in courses.items() if code in grades
        }
    return semesters


def get_ideal_grades_by_semester(default_grade: float = 1.0) -> Dict:  # noqa: FA100
    """AI is creating summary for get_ideal_grades_by_semester.

    :param default_grade: [description], defaults to 1.0
    :return: [description]
    """
    # Obtém as matérias organizadas por semestre
    subject_by_semester = get_subject_by_semester()
    all_semesters_data = []

    # Itera pelos semestres (1 a 9)
    for i in range(1, 10):
        # Obtém as matérias para o semestre atual
        new_semester_dict = subject_by_semester[i]

        # Para cada matéria no semestre
        for key in new_semester_dict:
            # Define a nota ideal como 1.0
            new_semester_dict[key]["Nota"] = default_grade

            # Adiciona os dados do semestre à lista (não utilizada)
            all_semesters_data.append(new_semester_dict)

    # Retorna o dicionário de matérias por semestre com as notas e docentes atualizados
    return subject_by_semester  # noqa: DOC201


def get_profile_grades(profile: Profile) -> Dict:  # noqa: FA100
    """_summary_.

    :param profile: _description_
    :return: _description_
    """
    # Obtém as matérias organizadas por semestre
    subject_by_semester = get_subject_by_semester()
    all_semesters_data = []

    # Itera pelos semestres (1 a 9)
    for i in range(1, 10):
        # Obtém as matérias para o semestre atual
        new_semester_dict = subject_by_semester[i]

        # Para cada matéria no semestre
        for key in new_semester_dict:
            # Define a nota ideal como 1.0
            new_semester_dict[key]["Nota"] = (
                1.0 if key in DISCIPLINES[profile] else norm_grade(6.2)
            )

            # Adiciona os dados do semestre à lista (não utilizada)
            all_semesters_data.append(new_semester_dict)

    # Retorna o dicionário de matérias por semestre com as notas e docentes atualizados
    return subject_by_semester  # noqa: DOC201
