"""Places the board and the two player bars so that all three share one width."""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from src.chess.board_widget import BoardWidget

BAR_HEIGHT = 50


class BoardArea(QWidget):
    def __init__(self, board: BoardWidget, white_bar: QWidget, black_bar: QWidget) -> None:
        super().__init__()
        self._board = board
        self._white_bar = white_bar
        self._black_bar = black_bar
        for child in (board, white_bar, black_bar):
            child.setParent(self)
        self._bars_shown = True
        self.setMinimumSize(440, 440 + 2 * BAR_HEIGHT)
        board.flipped.connect(self._arrange)

    def show_bars(self, shown: bool) -> None:
        self._bars_shown = shown
        self._white_bar.setVisible(shown)
        self._black_bar.setVisible(shown)
        self._arrange()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._arrange()

    def _arrange(self) -> None:
        """The player whose pieces are at the bottom of the board gets the lower bar."""
        bar = BAR_HEIGHT if self._bars_shown else 0
        side = min(self.width(), self.height() - 2 * bar) // 8 * 8
        left = (self.width() - side) // 2
        top = (self.height() - side) // 2
        upper, lower = self._black_bar, self._white_bar
        if self._board.is_flipped():
            upper, lower = lower, upper
        upper.setGeometry(left, top - bar, side, bar)
        self._board.setGeometry(left, top, side, side)
        lower.setGeometry(left, top + side, side, bar)
