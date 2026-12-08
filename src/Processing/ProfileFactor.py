from dataclasses import dataclass
from typing import AnyStr, Dict, List, Tuple

import pandas as pd

from Processing.GrafoCompetencias import GrafoCompetencias
from Processing.Processing import (
    Profile,
    get_grades_by_semester,
    get_ideal_grades_by_semester,
    get_profile_grades,
)
from Utils.general import distancia_euclidiana, norm_grade


def get_profile_vector(
    competencias: List,  # noqa: FA100
    data_base: AnyStr,
    grades_by_semester: AnyStr,
    profile: Profile = None,
) -> Tuple[List, List]:  # noqa: FA100
    """_summary_.

    :param competencias: _description_
    :param data_base: _description_
    :param grades_by_semester: _description_
    :param profile: _description_, defaults to None
    :return: _description_
    """
    columns = []
    results = []
    for compt in competencias:
        grafo = GrafoCompetencias(data_base, grades_by_semester, compt["id"], profile)
        grafo.monta_grafo_por_competencia()
        result = grafo.calcula_valor_final()

        columns.append(compt["descricao"])
        results.append(result)

    return columns, results  # noqa: DOC201


def filter_valid_competences(
    param_vector: List, student: List, columns: List,  # noqa: FA100
) -> Tuple[List, List, List]:  # noqa: FA100
    """_summary_.

    :param param_vector: _description_
    :param student: _description_
    :param columns: _description_
    :return: _description_
    """
    new_param_vector = []
    new_student = []
    new_columns = []
    for i, param in enumerate(param_vector):
        if param != 0:
            new_param_vector.append(param)
            new_student.append(student[i])
            new_columns.append(columns[i])
    return new_param_vector, new_student, new_columns  # noqa: DOC201


def process_columns_and_params_vectors(  # noqa: ANN201
    data_base: pd.DataFrame, competencias: Dict, profile: Profile,  # noqa: FA100
):
    """_summary_.

    :param data_base: _description_
    :param competencias: _description_
    :param profile: _description_
    :return: _description_
    """
    # Pega os vetores do aluno real,
    if profile == Profile.SOFTWARE:
        software_grades = get_profile_grades(Profile.SOFTWARE)
        _, param_results = get_profile_vector(
            competencias, data_base, software_grades, profile=Profile.SOFTWARE
        )
    elif profile == Profile.HARDWARE:
        hardware_grades = get_profile_grades(Profile.HARDWARE)
        _, param_results = get_profile_vector(
            competencias, data_base, hardware_grades, profile=Profile.HARDWARE
        )
    elif profile == Profile.IDEAL:
        print("Criando Aluno Ideal...")
        ideal_grades = get_ideal_grades_by_semester()
        _, param_results = get_profile_vector(competencias, data_base, ideal_grades)

    print("Criando Aluno Médio...")
    median_grades = get_ideal_grades_by_semester(norm_grade(6.2))
    cols, median_results = get_profile_vector(competencias, data_base, median_grades)

    return cols, median_results, param_results  # noqa: DOC201


@dataclass
class Comparison:
    """Full-precision result of one student-reference comparison (Eqs. 9-10)."""

    profile: str
    columns: List[str]
    competency_ids: List[int]
    student_raw: List[float]
    reference_raw: List[float]
    baseline_raw: List[float]
    scale: float  # largest component of the reference vector
    student: List[float]
    reference: List[float]
    baseline: List[float]
    d: float  # distance student-reference
    MAX: float  # distance baseline-reference
    phi: float  # 1 - d / MAX


_REFERENCE_CACHE: Dict = {}


def reference_and_baseline(data_base: pd.DataFrame, compts: List, profile: Profile):
    """Reference vector of ``profile`` and baseline vector (6.2 in every course of the full graph).

    The result depends only on the instructor records and the profile, so it is computed once.
    """
    key = (id(data_base), profile)
    if key not in _REFERENCE_CACHE:
        _REFERENCE_CACHE[key] = process_columns_and_params_vectors(data_base, compts, profile)
    return _REFERENCE_CACHE[key]


def compare_student(
    pdf_path: str, data_base: pd.DataFrame, compts: List, profile: Profile,
) -> Comparison:
    """Compare one transcript with one reference profile.

    The student graph keeps only passed courses (and, for Hardware/Software, the courses in the
    profile list). Every vector is divided by the largest component of the reference vector;
    MAX is the distance between the reference and the baseline student on that scale.
    """
    grades_by_semester = get_grades_by_semester(pdf_path)
    cols, results = get_profile_vector(
        compts, data_base, grades_by_semester,
        profile=profile if profile != Profile.IDEAL else None,
    )
    _, median_results, param_results = reference_and_baseline(data_base, compts, profile)

    scale = max(param_results)
    if scale <= 0:
        raise ValueError(f"Reference profile {profile} has no positive component.")
    student = [x / scale for x in results]
    reference = [x / scale for x in param_results]
    baseline = [x / scale for x in median_results]
    d = float(distancia_euclidiana(student, reference))
    max_d = float(distancia_euclidiana(baseline, reference))
    return Comparison(
        profile=str(profile), columns=cols, competency_ids=[c["id"] for c in compts],
        student_raw=list(map(float, results)), reference_raw=list(map(float, param_results)),
        baseline_raw=list(map(float, median_results)), scale=float(scale),
        student=student, reference=reference, baseline=baseline,
        d=d, MAX=max_d, phi=1 - d / max_d,
    )


def create_profile_vectors(
    pdf_path: str, data_base: pd.DataFrame,
    compts: Dict, profile: Profile,  # noqa: FA100
) -> Tuple[float, List, List, List]:  # noqa: FA100
    """Backward-compatible wrapper: similarity and the vectors filtered for plotting.

    Distances are computed on the full vectors before the axes are filtered for display.
    """
    c = compare_student(pdf_path, data_base, compts, profile)
    param, student, cols = filter_valid_competences(c.reference, c.student, c.columns)
    return c.phi, param, student, cols  # noqa: DOC201
