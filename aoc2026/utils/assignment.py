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
