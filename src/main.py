from pathlib import Path

from Processing.Plot import bar_plot, spider_plot
from Processing.Processing import (
    Profile,
    get_data_from_stuprofile,
)
from Processing.ProfileFactor import create_profile_vectors

current_path = Path(__file__).parent


if __name__ == "__main__":
    pefil = Profile.IDEAL

    # Path to the PDF file
    pdf_path = [
        rf"{current_path}\History\historico_2019008642.pdf",
        rf"{current_path}\History\historico_2019006156.pdf",
        rf"{current_path}\History\historico_2019002925.pdf",
    ]

    similarity_list = []
    student_list = []
    compt_cols = []
    param_list = []
    alunos_nome = []

    ALUNO_NUMERO = 1

    print("Recuperando dados via API...")
    data_base, competencias = get_data_from_stuprofile()

    for path in pdf_path:
        similarity, param, student, cols = create_profile_vectors(
            path, data_base, competencias, pefil,
        )
        similarity_list.append(similarity)
        student_list.append(student)
        alunos_nome.append(f"Auno {ALUNO_NUMERO}")

        ALUNO_NUMERO += 1

        if not compt_cols:
            param_list = param
            compt_cols = cols

        print(f"Similaridade Aluno 1: {similarity}")

    spider_plot(
        compt_cols,
        [*alunos_nome, f"Aluno {pefil}"],
        [*student_list, param_list],
        file_name="src/Img/TESTE__Alunos_Ideal.html",
    )
    bar_plot(
        compt_cols,
        [*alunos_nome, f"Aluno {pefil}"],
        [*student_list, param_list],
        file_name="src/Img/TESTE_bar_Alunos_Ideal.html",
    )
