from typing import Optional, Union

import numpy as np
import pandas as pd

from Processing.Processing import Profile
from Utils.general import DISCIPLINES, create_matrix

# Eq. 8: gamma_j = (1/2) * sum_p A_jp. The factor cancels when every vector of a comparison
# is divided by the largest component of its reference vector (Section 4.3).
GAMMA_FACTOR = 0.5


class GrafoCompetencias:
    """_summary_."""

    def __init__(
        self,
        data_base: pd.DataFrame,
        grades_by_semester: dict,
        competencia: Optional[int] = None,  # noqa: FA100
        profile: Profile = None,
    ) -> None:
        """_summary_.

        :param data_base: _description_
        :param grades_by_semester: _description_
        :param competencia: _description_, defaults to None
        :param profile: _description_, defaults to None
        """
        self.estrutura_info = {"acumulado": [], "disciplinas": []}
        self.codigos: list[list[str]] = []
        self.celulas: list[list[tuple]] = []
        self.soma_semestres: list[float] = []
        self.maior_acumulado: int = -1
        self.maior_indice: tuple = (0, 0)
        self.estrutura_notas: list[np.ndarray] = []

        self.data_base = data_base.copy()
        self.grades = grades_by_semester.copy()
        self.competencia = competencia
        self.profile = profile

    def monta_grafo_por_competencia(self, competencia: Union[int, None] = None) -> list:  # noqa: FA100
        """Montar grafoo de propagação para cada competência.

        - Para cada semestre encontre as matérias que abordam essa competencia
        - A matéria consiste de um conjunto Codigo + Docente, já que o calculo deve ser feito considerando o experienciado pelo aluno.

        :param competencia: _description_, defaults to None
        :return: A list of npArrays of the students grades in each semester.
        """
        compt = competencia or self.competencia

        for key in self.grades:
            notas_semestre = []
            acumulado_blooms = []
            codigos_semestre = []
            celulas_semestre = []
            for code in self.grades[key]:
                if pd.isna(self.grades[key][code].get("Nota")):
                    continue
                if (not self.profile or code in DISCIPLINES[self.profile]) and (
                    code,
                    compt,
                ) in self.data_base.index:
                    # Last stored instructor record of the pair (Section 4.2)
                    record = self.data_base.loc[[(code, compt)]].iloc[-1]
                    i_index, j_index = record["i_index"], record["j_index"]
                    _, acm = create_matrix((i_index, j_index))

                    # persiste os acumulados e verifica o maior acumulado
                    acumulado_blooms.append(acm)
                    if acm > self.maior_acumulado:
                        self.maior_acumulado = acm
                        self.maior_indice = (i_index, j_index, compt)

                    notas_semestre.append(self.grades[key][code]["Nota"])
                    codigos_semestre.append(code)
                    celulas_semestre.append((int(i_index), int(j_index)))
                    self.estrutura_info["disciplinas"].append(
                        self.grades[key][code]["Disciplina"]
                    )
            # Empty semesters are skipped: the graph has only nonempty layers.
            if len(notas_semestre):
                self.estrutura_notas.append(np.asarray(notas_semestre, dtype=float))
                self.estrutura_info["acumulado"].append(acumulado_blooms)
                self.codigos.append(codigos_semestre)
                self.celulas.append(celulas_semestre)

    def calcula_valor_final(self) -> float:
        """_summary_.

        :return: _description_
        """
        # implementa a lógica da equação matricial que gerará o resultado final
        for i in range(1, len(self.estrutura_notas)):
            s1, s2 = (self.estrutura_notas[i - 1].size, self.estrutura_notas[i].size)
            qtd_pesos = s1 * s2
            tam_pesos = (s1, s2)
            pesos = np.full(tam_pesos, 1 / qtd_pesos)

            u = self.estrutura_notas[i - 1].dot(pesos)
            self.estrutura_notas[i] = self.funcao_bloom(
                self.estrutura_notas[i], u, self.estrutura_info["acumulado"][i]
            )

        return self.calcula_indicador()  # noqa: DOC201

    def funcao_bloom(self, bias: np.ndarray, u: np.ndarray, bloom: int) -> float:
        """_summary_.

        :param bias: _description_
        :param u: _description_
        :param bloom: _description_
        :return: _description_
        """
        new_array = np.ndarray(u.shape)
        for i in range(new_array.size):
            new_array[i] = (bloom[i] / self.maior_acumulado) * u[i] + bias[i]
        return new_array  # noqa: DOC201

    def calcula_indicador(self) -> float:
        """_summary_.

        :return: _description_
        """
        # Eq. 7: A_jp is the sum of the propagated values in the p-th nonempty semester.
        self.soma_semestres = [float(a.sum()) for a in self.estrutura_notas]
        # Eq. 8: gamma_j = (1/2) * sum_p A_jp.
        return GAMMA_FACTOR * sum(self.soma_semestres)  # noqa: DOC201

    def rastro(self) -> list:
        """Rows (semester layer, course, cell, b, propagated value y) after calcula_valor_final."""
        linhas = []
        for camada, (codigos, celulas, acumulados, valores) in enumerate(
            zip(self.codigos, self.celulas, self.estrutura_info["acumulado"], self.estrutura_notas),
            start=1,
        ):
            for codigo, celula, b, y in zip(codigos, celulas, acumulados, valores):
                linhas.append({"camada": camada, "disciplina": codigo, "celula": celula,
                               "b": b, "b_max": self.maior_acumulado, "y": float(y)})
        return linhas

    def gera_imagem_grafo(self) -> None:
        """Idealmente consegue imprimir a estrutura do grafo."""
