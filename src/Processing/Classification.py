"""Cumulative BRT classification of a competency score (manuscript Section 4.3, Table 4).

Indices start at zero: ``i`` is the knowledge dimension (Factual, Conceptual, Procedural,
Metacognitive) and ``j`` the cognitive process dimension (Remember ... Create). A cell has
weight ``1 + i + j`` (Table 2).

Rule
----
* The ceiling ``(I, J)`` of a competency is the highest cell reported by the responding
  instructors for that competency, across all courses that address it.
* The region contains every cell with ``i <= I`` and ``j <= J``; ``W_R`` is the sum of its weights.
* Cells of equal weight are tied and form one group; groups are taken in increasing weight.
  ``C_g`` is the cumulative weight through group ``g`` (``C_0 = 0``).
* A positive score ``s`` reaches the first group with ``C_{g-1} < s * W_R <= C_g``. The upper
  boundary belongs to the group that ends there. Thresholds are applied before rounding.
* The classification is cumulative: every verb of the reached group and of all preceding groups.
  No single verb is chosen inside a tied group.
* A zero score receives no verb (scale floor). A missing score is undetermined.
* When the same verb labels two cells (``Determine``), the cells are counted separately.
"""

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Dict, Iterable, List, Optional, Tuple

import pandas as pd

KNOWLEDGE = ("Factual", "Conceptual", "Procedural", "Metacognitive")
PROCESS = ("Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create")

# Verb of each cell (i, j), as in the data collection interface (English version used in the
# manuscript, Fig. 8 and Table 5).
VERBS: Dict[Tuple[int, int], str] = {
    (0, 0): "List", (1, 0): "Describe", (2, 0): "Recall", (3, 0): "Recognize",
    (0, 1): "Compare", (1, 1): "Discuss", (2, 1): "Explain", (3, 1): "Predict",
    (0, 2): "Determine", (1, 2): "Provide", (2, 2): "Perform", (3, 2): "Use",
    (0, 3): "Select", (1, 3): "Differentiate", (2, 3): "Integrate", (3, 3): "Deconstruct",
    (0, 4): "Verify", (1, 4): "Determine", (2, 4): "Judge", (3, 4): "Reflect",
    (0, 5): "Generate", (1, 5): "Gather", (2, 5): "Design", (3, 5): "Create",
}


def cell_weight(cell: Tuple[int, int]) -> int:
    """Weight of a BRT cell (Table 2)."""
    return 1 + cell[0] + cell[1]


def region_weight(ceiling: Tuple[int, int]) -> int:
    """Sum of the weights in the rectangle below and to the left of ``ceiling`` (Table 3)."""
    return sum(cell_weight((i, j)) for i in range(ceiling[0] + 1) for j in range(ceiling[1] + 1))


def cell_label(cell: Tuple[int, int], cells: Iterable[Tuple[int, int]]) -> str:
    """Verb of ``cell``; adds ``(Process/Knowledge)`` when the verb is repeated in ``cells``."""
    verb = VERBS[cell]
    if sum(VERBS[c] == verb for c in cells) > 1:
        return f"{verb} ({PROCESS[cell[1]]}/{KNOWLEDGE[cell[0]]})"
    return verb


def tied_groups(ceiling: Tuple[int, int]) -> List[Tuple[int, List[Tuple[int, int]]]]:
    """Groups of equal-weight cells in the region, in increasing weight.

    Inside a group, cells are listed from the highest knowledge index to the lowest, which is
    the presentation order of Fig. 8 (e.g. Recall, Discuss, Determine).
    """
    groups: Dict[int, List[Tuple[int, int]]] = {}
    for i in range(ceiling[0] + 1):
        for j in range(ceiling[1] + 1):
            groups.setdefault(cell_weight((i, j)), []).append((i, j))
    return [(w, sorted(groups[w], key=lambda c: -c[0])) for w in sorted(groups)]


@dataclass
class Classification:
    """Result of the cumulative rule for one score."""

    ceiling: Tuple[int, int]
    score: Optional[float]
    region_weight: int
    lower: Optional[int] = None  # C_{g-1} (exclusive)
    upper: Optional[int] = None  # C_g (inclusive)
    group_cells: List[Tuple[int, int]] = field(default_factory=list)
    cumulative_cells: List[Tuple[int, int]] = field(default_factory=list)
    status: str = "classified"  # classified | floor | undetermined

    @property
    def group_verbs(self) -> List[str]:
        """Tied verbs of the group reached."""
        return [cell_label(c, self.cumulative_cells) for c in self.group_cells]

    @property
    def cumulative_verbs(self) -> List[str]:
        """Verbs of the reached group and of all preceding groups."""
        return [cell_label(c, self.cumulative_cells) for c in self.cumulative_cells]

    @property
    def margin(self) -> Optional[float]:
        """Distance, in weight units, from ``s * W_R`` to the nearest boundary of its band."""
        if self.status != "classified":
            return None
        x = self.score * self.region_weight
        return min(x - self.lower, self.upper - x)


def classify(score: Optional[float], ceiling: Tuple[int, int]) -> Classification:
    """Apply the cumulative rule of Section 4.3 to a score on the common Ideal scale."""
    total = region_weight(ceiling)
    if score is None or pd.isna(score):
        return Classification(ceiling, None, total, status="undetermined")
    if score < 0 or score > 1 + 1e-12:
        raise ValueError(f"Score must lie in [0, 1]; got {score}.")
    if score == 0:
        return Classification(ceiling, 0.0, total, 0, 0, status="floor")

    position = Fraction(score).limit_denominator(10**12) * total
    cumulative: List[Tuple[int, int]] = []
    previous = 0
    groups = tied_groups(ceiling)
    for weight, cells in groups:
        current = previous + weight * len(cells)
        cumulative.extend(cells)
        if position <= current or (weight, cells) == groups[-1]:
            return Classification(ceiling, float(score), total, previous, current,
                                  list(cells), list(cumulative))
        previous = current
    raise AssertionError("unreachable")  # pragma: no cover


def ceiling_by_competency(
    data_base: pd.DataFrame, tie_policy: str = "process",
) -> Dict[int, Tuple[int, int]]:
    """Highest cell reported for each competency by the responding instructors.

    ``data_base`` is the table returned by ``get_data_from_stuprofile`` (one row per course and
    competency, already reduced to the last stored instructor record). "Highest" means the
    largest region weight ``W_R``. When two different cells share the largest ``W_R`` (e.g.
    Use (3, 2) and Integrate (2, 3), both 42), the ceiling is the cell in the highest cognitive
    process category indicated by the instructors, because the lower categories are contained in
    it under the cumulative rule (Section 4.3). This is ``tie_policy="process"``, the method's
    rule; ``"knowledge"`` exists only for sensitivity checks. Every tie is reported in
    ``CEILING_TIES``.
    """
    if tie_policy not in ("process", "knowledge"):
        raise ValueError("tie_policy must be 'process' or 'knowledge'.")
    axis = 1 if tie_policy == "process" else 0
    CEILING_TIES.clear()
    best: Dict[int, Tuple[int, int]] = {}
    for (_, competency), row in data_base.iterrows():
        cell = (int(row["i_index"]), int(row["j_index"]))
        current = best.get(competency)
        if current is None:
            best[competency] = cell
            continue
        key_new, key_old = region_weight(cell), region_weight(current)
        if key_new == key_old and cell != current:
            CEILING_TIES.setdefault(competency, set()).update({cell, current})
        if (key_new, cell[axis]) > (key_old, current[axis]):
            best[competency] = cell
    return best


CEILING_TIES: Dict[int, set] = {}
