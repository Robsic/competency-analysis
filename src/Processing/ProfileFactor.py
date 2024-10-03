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


def create_profile_vectors(
    pdf_path: str, data_base: pd.DataFrame,
    compts: Dict, profile: Profile,  # noqa: FA100
) -> Tuple[float, List, List, List]:  # noqa: FA100
    """_summary_.

    :param pdf_path: path to the pdf containing the student academic history
    :param data_base: _description_
    :param compts: _description_
    :param profile: _description_
    :return: _description_
    """
    grades_by_semester = get_grades_by_semester(pdf_path)
    _, results = get_profile_vector(
        compts,
        data_base,
        grades_by_semester,
        profile=profile if profile != Profile.IDEAL else None,
    )

    cols, median_results, param_results = process_columns_and_params_vectors(
        data_base, compts, profile,
    )

    # Normaliza as Notas
    maior = max(param_results)
    norm_results = [x / maior for x in results]
    norm_param_results = [x / maior for x in param_results]
    norm_median_results = [x / maior for x in median_results]

    # Calcula a similaridade com o original
    median_euclidean = distancia_euclidiana(norm_median_results, norm_param_results)
    student_euclidean = distancia_euclidiana(norm_results, norm_param_results)
    norm_similarity = 1 - student_euclidean / median_euclidean

    param, student, cols = filter_valid_competences(
        norm_param_results, norm_results, cols,
    )

    return norm_similarity, param, student, cols  # noqa: DOC201
