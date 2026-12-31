"""One player's line next to the board: name, captured pieces, and clock."""

from __future__ import annotations

import chess
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.chess.pieces import piece_pixmap
from src.chess.themes import restyle

_ICON = 19


class PlayerBar(QWidget):
    def __init__(self, color: chess.Color) -> None:
        super().__init__()
        self.color = color

        self._avatar = QLabel()
        self._avatar.setFixedSize(38, 38)
        self._avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._avatar.setProperty("square", "dark" if color == chess.WHITE else "light")

        self._name = QLabel()
        self._name.setStyleSheet("font-weight: 700;")
        self._note = QLabel()
        self._note.setProperty("role", "muted")
        name_row = QHBoxLayout()
        name_row.setSpacing(8)
        name_row.addWidget(self._name)
        name_row.addWidget(self._note)
        name_row.addStretch(1)

        self._captured = QLabel()
        self._captured.setProperty("role", "captured")
        self._captured.setFixedHeight(_ICON + 2)
        self._lead = QLabel()
        self._lead.setProperty("role", "muted")
        captured_row = QHBoxLayout()
        captured_row.setSpacing(4)
        captured_row.addWidget(self._captured)
        captured_row.addWidget(self._lead)
        captured_row.addStretch(1)

        text = QVBoxLayout()
        text.setSpacing(0)
        text.addLayout(name_row)
        text.addLayout(captured_row)

        self.clock = QLabel()
        self.clock.setProperty("role", "clock")
        self.clock.setMinimumWidth(104)
        self.clock.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.clock.hide()

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 5, 0, 5)
        row.setSpacing(10)
        row.addWidget(self._avatar)
        row.addLayout(text, stretch=1)
        row.addWidget(self.clock)

    def set_name(self, name: str) -> None:
        self._name.setText(name)

    def set_note(self, note: str) -> None:
        self._note.setText(note)

    def set_piece_style(self, style_id: str) -> None:
        self._avatar.setPixmap(piece_pixmap("K" if self.color else "k", style_id, 32))

    def set_captured(self, pieces: list[chess.Piece], lead: int, style_id: str) -> None:
        """Shows the pieces this player took, and by how many points they are ahead."""
        self._captured.setPixmap(_row_of_pieces(pieces, style_id))
        self._captured.setVisible(bool(pieces))
        self._lead.setText(f"+{lead}" if lead > 0 else "")

    def set_clock(self, text: str, active: bool) -> None:
        self.clock.setText(text)
        if self.clock.property("active") != active:
            restyle(self.clock, "active", active)


def _row_of_pieces(pieces: list[chess.Piece], style_id: str) -> QPixmap:
    """Draws equal pieces overlapping, with a wider step where the kind changes."""
    ordered = sorted(pieces, key=lambda piece: piece.piece_type)
    if not ordered:
        return QPixmap()
    spots: list[int] = []
    x = 0
    for index, piece in enumerate(ordered):
        if index > 0:
            x += 8 if piece == ordered[index - 1] else 15
        spots.append(x)
    row = QPixmap((x + _ICON) * 2, _ICON * 2)
    row.setDevicePixelRatio(2)
    row.fill(Qt.GlobalColor.transparent)
    painter = QPainter(row)
    for piece, left in zip(ordered, spots):
        painter.drawPixmap(QPointF(left, 0), piece_pixmap(piece.symbol(), style_id, _ICON))
    painter.end()
    return row
