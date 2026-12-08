"""Tests of the proposed method as described in the manuscript (V4)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from Processing.Classification import (  # noqa: E402
    CEILING_TIES,
    ceiling_by_competency,
    classify,
    region_weight,
    tied_groups,
)
from Processing.GrafoCompetencias import GrafoCompetencias  # noqa: E402
from Processing.Processing import last_instructor_records  # noqa: E402
from Utils.general import create_matrix, distancia_euclidiana, norm_grade  # noqa: E402

# Table 5 of the manuscript: semester, course, cell (i knowledge, j process), b, grade
WORKED = [
    (1, "ECOI02", (1, 5), 48, 8.88),
    (2, "ECOI11", (2, 2), 27, 7.60),
    (2, "ECOI12", (1, 1), 8, 9.00),
    (2, "ECOI14", (2, 3), 42, 6.80),
    (3, "ECOI07", (2, 4), 60, 8.00),
    (3, "ECOI24", (1, 2), 15, 7.20),
]


def _base():
    rows = [(code, 1, i, j, k) for k, (_, code, (i, j), _, _) in enumerate(WORKED)]
    df = pd.DataFrame(rows, columns=["code", "competency", "i_index", "j_index", "ordem"])
    return df.set_index(["code", "competency"])


def _grades(value=None):
    sem = {}
    for s, code, _, _, grade in WORKED:
        eta = norm_grade(grade) if value is None else value
        sem.setdefault(s, {})[code] = {"Disciplina": code, "Nota": eta}
    return sem


def _gamma(value=None):
    g = GrafoCompetencias(_base(), _grades(value), 1)
    g.monta_grafo_por_competencia()
    return g.calcula_valor_final(), g


def test_cell_weights_match_table_5():
    for _, _, cell, b, _ in WORKED:
        assert create_matrix(cell)[1] == b == region_weight(cell)


def test_worked_example_reproduces_section_4_5():
    gamma, g = _gamma()
    y = {r["disciplina"]: r["y"] for r in g.rastro()}
    assert y["ECOI02"] == pytest.approx(0.72)
    assert y["ECOI12"] == pytest.approx(0.782, abs=5e-4)
    assert y["ECOI07"] == pytest.approx(0.776, abs=5e-4)
    assert sum(g.soma_semestres) == pytest.approx(3.523, abs=5e-4)
    assert gamma == pytest.approx(1.762, abs=5e-4)  # Eq. 8: half of the sum
    assert g.maior_acumulado == 60

    ideal, _ = _gamma(1.0)
    base, _ = _gamma(norm_grade(6.2))
    assert ideal == pytest.approx(3.571, abs=5e-4)
    assert base == pytest.approx(0.179, abs=5e-4)
    s, m = gamma / ideal, base / ideal
    assert s == pytest.approx(0.493, abs=5e-4)
    assert m == pytest.approx(0.050, abs=5e-4)
    phi = 1 - distancia_euclidiana([s], [1.0]) / distancia_euclidiana([m], [1.0])
    assert phi == pytest.approx(0.467, abs=5e-4)


def test_course_without_pass_is_absent_from_graph():
    grades = _grades()
    del grades[2]["ECOI12"]  # no recorded pass: no node, no weight, no substitute grade
    g = GrafoCompetencias(_base(), grades, 1)
    g.monta_grafo_por_competencia()
    g.calcula_valor_final()
    assert "ECOI12" not in [r["disciplina"] for r in g.rastro()]


def test_table_4_discuss_ceiling():
    groups = tied_groups((1, 1))
    assert [(w, len(c)) for w, c in groups] == [(1, 1), (2, 2), (3, 1)]
    r = classify(0.2731, (1, 1))
    assert (r.lower, r.upper) == (1, 5)
    assert r.group_verbs == ["Describe", "Compare"]  # tied, enter together
    assert r.cumulative_verbs == ["List", "Describe", "Compare"]
    assert classify(1 / 8, (1, 1)).cumulative_verbs == ["List"]  # upper boundary belongs to band
    assert classify(5 / 8, (1, 1)).group_verbs == ["Describe", "Compare"]
    assert classify(5 / 8 + 1e-9, (1, 1)).cumulative_verbs[-1] == "Discuss"
    assert classify(1.0, (1, 1)).cumulative_verbs == ["List", "Describe", "Compare", "Discuss"]
    for s in (0.25, 0.375, 0.3751):
        assert classify(s, (1, 1)).group_verbs == ["Describe", "Compare"]


def test_floor_and_undetermined():
    assert classify(0, (3, 2)).status == "floor"
    assert classify(0, (3, 2)).cumulative_verbs == []
    assert classify(None, (3, 2)).status == "undetermined"
    assert classify(np.nan, (3, 2)).status == "undetermined"
    with pytest.raises(ValueError):
        classify(1.2, (3, 2))


def test_use_ceiling_and_near_boundary_case():
    r = classify(0.33446, (3, 2))  # Computer System Security, Student 1
    assert region_weight((3, 2)) == 42
    assert (r.lower, r.upper) == (14, 26)
    assert r.group_verbs == ["Recognize", "Explain", "Provide"]
    assert r.margin == pytest.approx(0.33446 * 42 - 14)
    assert classify(14 / 42, (3, 2)).group_verbs == ["Recall", "Discuss", "Determine"]


def test_repeated_verb_cells_counted_separately():
    r = classify(0.4373446, (3, 5))  # Logic, Student 1 (set H)
    assert r.group_verbs == ["Use", "Integrate", "Determine (Evaluate/Conceptual)", "Generate"]
    assert "Determine (Apply/Factual)" in r.cumulative_verbs
    assert len(r.cumulative_cells) == 18 == len(set(r.cumulative_cells))


def test_last_instructor_record_and_ceiling():
    df = pd.DataFrame(
        [("B", 7, 3, 2, 2), ("A", 7, 0, 0, 0), ("A", 7, 1, 1, 3), ("C", 7, 2, 3, 4)],
        columns=["code", "competency", "i_index", "j_index", "ordem"],
    ).sort_values(["code", "competency", "ordem"], kind="stable").set_index(["code", "competency"])
    last = last_instructor_records(df)
    assert tuple(last.loc[("A", 7), ["i_index", "j_index"]]) == (1, 1)
    tetos = ceiling_by_competency(last)
    # (3, 2) and (2, 3) both have W_R = 42: the higher process index is used and the tie reported
    assert tetos[7] == (2, 3)
    assert CEILING_TIES[7] == {(3, 2), (2, 3)}
    assert ceiling_by_competency(last, "knowledge")[7] == (3, 2)
    with pytest.raises(ValueError):
        ceiling_by_competency(last, "other")
