import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from Processing.GrafoCompetencias import GrafoCompetencias
from Scrapping.scrappingPDF import passing_courses
from Utils.general import norm_grade


def test_pass_requires_status_and_grade_on_same_row():
    grades = passing_courses("""
2019.1 ECO01 9.5 REP
2019.2 ECO01 6,0 APRN
2020.1 ECO02 1.9 APR
2020.1 ECO03 8.0 MATR
2020.1 ECO04 -- APR
2020.2 * ECO05 10 APR
2019.1 ECO05 4.0 REP
2020.2 ECO06 11.0 APR
""")["Média"].to_dict()
    assert grades == {"ECO01": 6.0, "ECO05": 10.0}
    assert passing_courses("2020.1 ECO01 5.9 REP").empty
    with pytest.raises(ValueError):  # a course is passed at most once
        passing_courses("2019.1 ECO01 7.0 APR\n2020.1 ECO01 8.0 APR")
    assert [norm_grade(x) for x in (6, 8, 10)] == [0, 0.5, 1]
    assert norm_grade(6.2) == pytest.approx(0.05)


def test_graph_keeps_zero_and_uses_last_instructor_record(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("src/Data").mkdir(parents=True)
    table = pd.DataFrame([("A", 1, 0, 0), ("A", 1, 1, 2), ("B", 1, 3, 5)],
                         columns=["code", "competency", "i_index", "j_index"])
    graph = GrafoCompetencias(table.set_index(["code", "competency"]),
                              {1: {"A": {"Disciplina": "A", "Nota": 0.0},
                                   "B": {"Disciplina": "B"}}}, 1)
    graph.monta_grafo_por_competencia()
    assert graph.estrutura_info["disciplinas"] == ["A"]
    assert graph.maior_indice == (1, 2, 1)
    assert graph.calcula_valor_final() == 0
