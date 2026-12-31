"""Column of pieces shown over the board when a pawn reaches the last rank."""

from __future__ import annotations

import chess
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QDialog, QPushButton, QVBoxLayout

from src.chess.pieces import piece_pixmap

_CHOICES = (
    (chess.QUEEN, "Hậu"),
    (chess.KNIGHT, "Mã"),
    (chess.ROOK, "Xe"),
    (chess.BISHOP, "Tượng"),
)


class PromotionDialog(QDialog):
    """Lets the user pick the new piece. Clicking anywhere else cancels the move."""

    def __init__(self, color: chess.Color, piece_style: str, square_size: int, parent=None) -> None:
        super().__init__(parent, Qt.WindowType.Popup)
        self.selected_piece: int = chess.QUEEN

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        for piece_type, name in _CHOICES:
            symbol = chess.Piece(piece_type, color).symbol()
            button = QPushButton()
            button.setProperty("role", "piece")
            button.setAutoDefault(False)
            button.setToolTip(name)
            button.setFixedSize(square_size, square_size)
            button.setIcon(QIcon(piece_pixmap(symbol, piece_style, square_size - 8)))
            button.setIconSize(QSize(square_size - 8, square_size - 8))
            button.clicked.connect(lambda _checked=False, chosen=piece_type: self._choose(chosen))
            layout.addWidget(button)

    def _choose(self, piece_type: int) -> None:
        self.selected_piece = piece_type
        self.accept()
