from src.Utils.general import create_matrix, distancia_euclidiana, norm_grade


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
