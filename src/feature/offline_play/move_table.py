"""Move list of a running game: one row per move number, White then Black."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from src.chess.board_manager import MoveRecord


class MoveTable(QTableWidget):
    def __init__(self) -> None:
        super().__init__(0, 3)
        self.horizontalHeader().hide()
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(32)
        self.setShowGrid(False)
        self.setAlternatingRowColors(True)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setColumnWidth(0, 52)
        for column in (1, 2):
            self.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)

    def show_history(self, history: list[MoveRecord]) -> None:
        self.setRowCount(0)
        for record in history:
            if record.color == "white" or self.rowCount() == 0:
                self.insertRow(self.rowCount())
                self._write(0, f"{record.move_number}.")
            if record.color == "white":
                self._write(1, record.san)
            else:
                if self.item(self.rowCount() - 1, 1) is None:
                    self._write(1, "…")
                self._write(2, record.san)
        self.scrollToBottom()

    def _write(self, column: int, text: str) -> None:
        self.setItem(self.rowCount() - 1, column, QTableWidgetItem(text))
