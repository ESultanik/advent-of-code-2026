from collections.abc import Hashable, Iterable, Mapping
from numbers import Integral
from typing import Self, override

import numpy as np
from scipy.optimize import linear_sum_assignment


class CostMatrix[F: Hashable, T: Hashable, C: Integral | int = int]:
    def __init__(self, costs: Iterable[tuple[F, T, C]]):
        sources: dict[F, int] = {}
        targets: dict[T, int] = {}
        self.rows: list[F] = []
        self.cols: list[T] = []
        self.max_cost: int = 0
        partial_cost_matrix: list[list[int | None]] = []
        for f, t, cost in costs:
            if f not in sources:
                sources[f] = len(self.rows)
                self.rows.append(f)
                partial_cost_matrix.append([None] * len(self.cols))
            row_index = sources[f]
            if t not in targets:
                targets[t] = len(self.cols)
                self.cols.append(t)
                for r in partial_cost_matrix:
                    r.append(None)
            col_index = targets[t]
            partial_cost_matrix[row_index][col_index] = int(cost)
            if row_index == 0 and col_index == 0:
                self.max_cost = int(cost)
            else:
                self.max_cost = max(self.max_cost, int(cost))
        self.infinity: int = self.max_cost * len(self.rows) * len(self.cols) + 1
        self.cost_matrix: tuple[tuple[int, ...], ...] = tuple(  # type: ignore
            [
                tuple([[col, self.infinity][col is None] for col in row])
                for row in partial_cost_matrix
            ]
        )

    @override
    def __str__(self) -> str:  # noqa: C901
        table: list[list[str]] = [[""] * (len(self.cols) + 1) for _ in range(len(self.rows) + 1)]
        for i, col_label in enumerate(self.cols):
            table[0][i + 1] = f"{col_label}"
        for i, (row_label, row) in enumerate(zip(self.rows, self.cost_matrix)):
            table[i + 1][0] = f"{row_label}: "
            for j, col in enumerate(row):
                table[i + 1][j + 1] = str(col)
        col_widths: list[int] = [
            max(len(row[col]) for row in table) for col in range(len(table[0]))
        ]
        lines: list[str] = []
        for i, row in enumerate(table):
            line: list[str] = []
            for j, cell in enumerate(row):
                if len(cell) < col_widths[j]:
                    total_padding = col_widths[j] - len(cell)
                    if i == 0:
                        # center the first row
                        padding_before = total_padding // 2
                        padding_after = total_padding - padding_before
                        cell = f"{' ' * padding_before}{cell}{' ' * padding_after}"
                    else:
                        cell = f"{cell}{' ' * total_padding}"
                line.append(cell)
            lines.append("|".join(line))
            if i == 0:
                lines.append("-" * (sum(col_widths) + len(self.cols)))
        return "\n".join(lines)

    @override
    def __eq__(self, other: object, /) -> bool:
        return (
            isinstance(other, CostMatrix)
            and self.cost_matrix == other.cost_matrix
            and self.rows == other.rows
            and self.cols == other.cols
        )

    @override
    def __hash__(self) -> int:
        return hash(self.cost_matrix)

    @classmethod
    def from_mapping(cls, costs: Mapping[F, Mapping[T, C]]) -> Self:
        return cls(((f, t, cost) for f, row in costs.items() for t, cost in row.items()))

    @staticmethod
    def from_matrix[N: Integral | int](costs: Iterable[Iterable[N]]) -> CostMatrix[int, int, N]:
        return CostMatrix(
            ((r, c, cost) for r, row in enumerate(costs) for c, cost in enumerate(row))
        )

    def to_np_array(self):
        return np.array(self.cost_matrix)

    def minimal_assignment(self) -> dict[F, tuple[T, C] | None]:
        rows, cols = linear_sum_assignment(self.to_np_array())
        assert len(rows) == len(cols)
        return {
            self.rows[rows[k]]: (self.cols[cols[k]], self.cost_matrix[rows[k]][cols[k]])
            for k in range(len(rows))
        }

    def bottleneck_assignment(self) -> dict[F, tuple[T, C]]:
        """Assigns every row to a distinct column, minimizing the largest assigned cost.

        Missing entries are never assigned.

        Returns:
            Each row's assigned column and that assignment's cost.

        Raises:
            ValueError: No assignment matches every row to a distinct column using only the
                costs that were provided.
        """
        if not self.rows:
            return {}
        costs = self.to_np_array()
        thresholds = np.unique(costs[costs < self.infinity])
        # No assignment can beat the cheapest option of the row whose cheapest option is worst.
        low = int(np.searchsorted(thresholds, costs.min(axis=1).max()))
        high = len(thresholds)
        best: tuple[np.ndarray, np.ndarray] | None = None
        while low < high:
            mid = (low + high) // 2
            assignment = _assignment_within(costs, thresholds[mid])
            if assignment is None:
                low = mid + 1
            else:
                best = assignment
                high = mid
        if best is None:
            raise ValueError(
                f"cannot assign each of the {len(self.rows)} rows {self.rows!r} to a distinct "
                f"column among {self.cols!r} using only the provided costs"
            )
        rows, cols = best
        return {self.rows[r]: (self.cols[c], self.cost_matrix[r][c]) for r, c in zip(rows, cols)}


def _assignment_within(costs: np.ndarray, threshold: int) -> tuple[np.ndarray, np.ndarray] | None:
    """Finds an assignment of every row whose costs are all at most `threshold`, if one exists."""
    rows, cols = linear_sum_assignment(costs > threshold)
    if len(rows) < costs.shape[0] or (costs[rows, cols] > threshold).any():
        return None
    return rows, cols
