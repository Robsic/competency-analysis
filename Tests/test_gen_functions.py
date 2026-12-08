from pathlib import Path

from src.Utils.general import (
    create_matrix,
    distancia_euclidiana,
    load_excel_as_dict,
    norm_grade,
    same_name,
)


def test_create_matrix() -> None:
    """_summary_."""
    # Teste para verificar a matriz e o valor acumulado
    index = (2, 3)
    b, acumulado = create_matrix(index)

    # Verifica se o shape da matriz está correto
    assert b.shape == (index[0] + 1, index[1] + 1)  # noqa: S101

    # Verifica se o valor acumulado está correto
    valor_esperado = int(b[index[0], index[1]])
    assert acumulado == valor_esperado  # noqa: S101

    # Teste adicional para valores específicos
    expected = 42.0
    assert b[2, 3] == expected  # noqa: S101


def test_norm_grade() -> None:
    """_summary_."""
    # Teste para verificar se o valor normalizado está entre 0 e 1
    grade = 8.0
    valor_normalizado = norm_grade(grade)

    # Verifica se o valor está entre 0 e 1
    assert 0.0 <= valor_normalizado <= 1.0  # noqa: S101

    # Teste com diferentes valores de nota
    grade_menor = 6.0
    grade_maior = 10.0
    assert norm_grade(grade_menor) < norm_grade(grade_maior)  # noqa: S101


def test_distancia_euclidiana() -> None:
    """Testa a funcao 'distancia_euclidiana' do pacote `Utils.general`."""
    vetor_1 = [3, 2, 1]
    vetor_2 = [1, 2, 3]
    esperado = 2.828427
    tolerancia = 1e-5
    resultado = distancia_euclidiana(vetor_1, vetor_2)
    assert abs(resultado - esperado) < tolerancia  # noqa: S101


def test_same_name() -> None:
    """_summary_."""
    a = "Levi Magny"
    b = "Levi_Magny"
    assert same_name(a, b)
    c = "Levi Magny"
    d = "-Levi_Magny"
    assert not same_name(c, d)


def test_load_excel_as_dict() -> None:
    """_summary_."""
    file_path = Path(__file__).parent / "auxfiles" / "aux_sheet.xlsx"
    esperado = {
        1: {
            "ECOI01": {"Materia": "INTRODUÇÃO À ENGENHARIA DE COMPUTAÇÃO"},
            "ECOI02": {"Materia": "LÓGICA DE PROGRAMAÇÃO"},
        },
        2: {
            "COD03": {"Materia": "QUALQUER COISA 3"},
            "TEST01": {"Materia": "MEU TESTE 1"},
        },
    }
    resultado = load_excel_as_dict(file_path)
    assert resultado == esperado
