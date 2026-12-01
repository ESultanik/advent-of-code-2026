from collections.abc import Generator, Iterable, Iterator
from contextlib import closing


class Node:
    """A node in the Dancing Links toroidal doubly-linked list.

    A new node links to itself in every direction, forming a circular list of one.
    """

    __slots__ = ("column", "down", "left", "right", "row_id", "up")

    def __init__(self, column: ColumnHeader, row_id: int = -1) -> None:
        self.up: Node = self
        self.down: Node = self
        self.left: Node = self
        self.right: Node = self
        self.column: ColumnHeader = column
        self.row_id: int = row_id


class ColumnHeader(Node):
    """Column header node with size tracking and optional name."""

    __slots__ = ("is_primary", "name", "size")

    def __init__(self, name: str = "", *, is_primary: bool = True) -> None:
        super().__init__(column=self)
        self.size: int = 0
        self.name: str = name
        self.is_primary: bool = is_primary  # Primary columns must be covered exactly once


class DancingLinks[T]:
    """
    Dancing Links matrix supporting Algorithm X for exact cover problems.

    Generic over T, the type used to identify rows (placements).
    """

    def __init__(self) -> None:
        self.header = ColumnHeader(name="root")
        self.columns: dict[str, ColumnHeader] = {}
        self.rows: dict[int, T] = {}
        self._row_counter: int = 0

    def add_column(self, name: str, *, primary: bool = True) -> ColumnHeader:
        """Add a new column to the matrix."""
        col = ColumnHeader(name=name, is_primary=primary)

        # Insert at end of header row (before header due to circular list)
        col.right = self.header
        col.left = self.header.left
        self.header.left.right = col
        self.header.left = col

        self.columns[name] = col
        return col

    def add_row(self, column_names: Iterable[str], row_data: T) -> int:
        """
        Add a row covering the specified columns.
        Returns the row ID.
        """
        row_id = self._row_counter
        nodes = [Node(column=self.columns[name], row_id=row_id) for name in column_names]
        self._row_counter += 1
        self.rows[row_id] = row_data

        for node in nodes:
            # Vertical linking: insert at bottom of column
            col = node.column
            node.down = col
            node.up = col.up
            col.up.down = node
            col.up = node
            col.size += 1

        # Horizontal linking into a circular list
        for node, next_node in zip(nodes, nodes[1:] + nodes[:1], strict=True):
            node.right = next_node
            next_node.left = node

        return row_id

    def _cover(self, col: ColumnHeader) -> None:
        """Cover a column and all rows containing it."""
        col.right.left = col.left
        col.left.right = col.right

        node = col.down
        while node is not col:
            row_node = node.right
            while row_node is not node:
                row_node.down.up = row_node.up
                row_node.up.down = row_node.down
                row_node.column.size -= 1
                row_node = row_node.right
            node = node.down

    def _uncover(self, col: ColumnHeader) -> None:
        """Uncover a column (reverse of cover)."""
        node = col.up
        while node is not col:
            row_node = node.left
            while row_node is not node:
                row_node.column.size += 1
                row_node.down.up = row_node
                row_node.up.down = row_node
                row_node = row_node.left
            node = node.up

        col.right.left = col
        col.left.right = col

    def _choose_column(self) -> ColumnHeader | None:
        """Choose the primary column with minimum size (MRV heuristic).

        Returns None if no primary columns remain.
        """
        min_size = float("inf")
        best_col: ColumnHeader | None = None

        col = self.header.right
        while col is not self.header:
            if isinstance(col, ColumnHeader) and col.is_primary and col.size < min_size:
                min_size = col.size
                best_col = col
                if min_size == 0:  # Can't do better than 0
                    break
            col = col.right

        return best_col

    def _cover_row(self, row_node: Node) -> None:
        """Cover every other column in row_node's row."""
        node = row_node.right
        while node is not row_node:
            self._cover(node.column)
            node = node.right

    def _uncover_row(self, row_node: Node) -> None:
        """Uncover the columns that _cover_row covered, in reverse order."""
        node = row_node.left
        while node is not row_node:
            self._uncover(node.column)
            node = node.left

    def solve(self) -> Generator[list[T]]:
        """Solve the exact cover problem using Algorithm X.

        The matrix is partially covered while the iterator is suspended, so finish or close
        it before you solve or change the matrix again. Closing the iterator early, or letting
        it be garbage collected, restores the matrix.

        Yields:
            Each solution, as a list of row data.
        """
        solution_stack: list[int] = []

        def search() -> Iterator[list[T]]:
            col = self._choose_column()

            # No primary columns left means we found a solution
            if col is None:
                yield [self.rows[row_id] for row_id in solution_stack]
                return

            # Empty column means dead end
            if col.size == 0:
                return

            self._cover(col)
            try:
                row_node = col.down
                while row_node is not col:
                    solution_stack.append(row_node.row_id)
                    self._cover_row(row_node)
                    try:
                        yield from search()
                    finally:
                        self._uncover_row(row_node)
                        solution_stack.pop()
                    row_node = row_node.down
            finally:
                self._uncover(col)

        yield from search()

    def has_solution(self) -> bool:
        """Check if at least one solution exists."""
        with closing(self.solve()) as solutions:
            return next(solutions, None) is not None
