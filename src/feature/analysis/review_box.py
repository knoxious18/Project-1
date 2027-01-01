"""The result of scoring a whole game: a graph, the accuracy of both sides, and one button."""

from __future__ import annotations

import chess
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QToolTip, QVBoxLayout, QWidget

from src.chess.themes import BLACK_SIDE, LABEL_COLORS, WHITE_SIDE, palette
from src.feature.analysis.accuracy import (
    BEST,
    BLUNDER,
    EXCELLENT,
    GOOD,
    GREAT,
    INACCURACY,
    MARKS,
    MISS,
    MISTAKE,
)
from src.feature.analysis.game import ScoredPosition, SideReport

# The names chess players know, and what each one means here.
LABEL_NAMES = {
    GREAT: ("Great", "Nước tốt duy nhất: đi nước tốt thứ hai đã mất từ 10 điểm cơ hội thắng"),
    BEST: ("Best", "Đúng nước máy chọn"),
    EXCELLENT: ("Excellent", "Mất dưới 2 điểm cơ hội thắng"),
    GOOD: ("Good", "Mất từ 2 đến dưới 5 điểm cơ hội thắng"),
    INACCURACY: ("Inaccuracy", "Mất từ 5 đến dưới 10 điểm cơ hội thắng"),
    MISTAKE: ("Mistake", "Mất từ 10 đến dưới 20 điểm cơ hội thắng"),
    MISS: ("Miss", "Đối thủ vừa đi sai mà không tận dụng được, nhưng thế cờ vẫn chưa hỏng"),
    BLUNDER: ("Blunder", "Mất từ 20 điểm cơ hội thắng trở lên"),
}
QUIET = (BEST, EXCELLENT, GOOD)  # too common to put a dot on the graph


def label_badge(label: str) -> QLabel:
    """The small colored mark of a move. The symbol says the same as the color."""
    badge = QLabel(label)
    badge.setProperty("role", "badge")
    badge.setProperty("label", label)
    badge.setProperty("symbol", label in (BEST, EXCELLENT, GOOD, MISS))  # bold type would blur these
    badge.setFixedSize(28, 18)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setToolTip(label_tip(label))
    return badge


def label_tip(label: str) -> str:
    name, meaning = LABEL_NAMES[label]
    return f"{name}: {meaning}. Được {MARKS[label]} điểm."


def explain(position: ScoredPosition) -> str:
    """One sentence about a move: its name, what it cost and what Stockfish would play."""
    if not position.label:
        return position.text
    text = f"{position.text}: {LABEL_NAMES[position.label][0]}"
    if position.label == GREAT:
        return f"{text}, nước tốt duy nhất."
    if position.label == BEST:
        return f"{text}, đúng nước máy chọn."
    return f"{text}, mất {position.lost:.0f} điểm. Máy chọn {position.best}."


class ChanceGraph(QWidget):
    """White's winning chance after every move. The white part grows when White is better."""

    position_clicked = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._positions: list[ScoredPosition] = []
        self._colors = palette("light")
        self.setFixedHeight(64)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_mode(self, mode: str) -> None:
        self._colors = palette(mode)
        self.update()

    def show_positions(self, positions: list[ScoredPosition]) -> None:
        self._positions = positions
        self.update()

    def _point(self, index: int, chance: float) -> QPointF:
        """Moves run from left to right, and 100% for White is at the top."""
        steps = max(1, len(self._positions) - 1)
        return QPointF(6 + index * (self.width() - 12) / steps, self.height() * (100 - chance) / 100)

    def _index_at(self, x: float) -> int:
        steps = max(1, len(self._positions) - 1)
        index = round((x - 6) * steps / (self.width() - 12))
        return max(0, min(len(self._positions) - 1, index))

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        frame = QPainterPath()
        frame.addRoundedRect(QRectF(self.rect()), 6, 6)
        painter.setClipPath(frame)
        painter.fillRect(self.rect(), QColor(self._colors["elevated"]))

        line = [
            self._point(index, position.chance)
            for index, position in enumerate(self._positions)
            if position.chance is not None
        ]
        if len(line) > 1:
            left, right, bottom = line[0].x(), line[-1].x(), float(self.height())
            painter.fillRect(QRectF(left, 0, right - left, bottom), QColor(BLACK_SIDE))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(WHITE_SIDE))
            painter.drawPolygon(QPolygonF([QPointF(left, bottom), *line, QPointF(right, bottom)]))

        middle = self.height() / 2
        painter.setPen(QPen(QColor(self._colors["muted"]), 1))
        painter.drawLine(QPointF(0, middle), QPointF(self.width(), middle))

        for index, position in enumerate(self._positions):
            if position.current:
                x = self._point(index, 0).x()
                painter.setPen(QPen(QColor(self._colors["action"]), 2))
                painter.drawLine(QPointF(x, 0), QPointF(x, self.height()))
        painter.setPen(QPen(QColor(BLACK_SIDE), 1.5))
        for index, position in enumerate(self._positions):
            if position.label and position.label not in QUIET:
                painter.setBrush(QColor(LABEL_COLORS[position.label][0]))
                painter.drawEllipse(self._point(index, position.chance), 4.5, 4.5)

        painter.setPen(QPen(QColor(self._colors["border"]), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(frame)

    def mouseMoveEvent(self, event) -> None:
        if self._positions:
            position = self._positions[self._index_at(event.position().x())]
            QToolTip.showText(event.globalPosition().toPoint(), self.describe(position), self)

    def mousePressEvent(self, event) -> None:
        if self._positions and event.button() == Qt.MouseButton.LeftButton:
            self.position_clicked.emit(self._positions[self._index_at(event.position().x())].key)

    @staticmethod
    def describe(position: ScoredPosition) -> str:
        text = explain(position) or "Thế ban đầu"
        if position.chance is not None:
            text += f"\nCơ hội thắng của Trắng: {position.chance:.0f}%"
        return text


class ReviewBox(QWidget):
    score_requested = Signal()
    stop_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._scoring = False
        self.graph = ChanceGraph()
        self.button = QPushButton()
        self.button.clicked.connect(self._on_button)

        self._details = QWidget()
        details = QVBoxLayout(self._details)
        details.setContentsMargins(0, 0, 0, 0)
        details.setSpacing(6)
        caption = QLabel("Cơ hội thắng của Trắng sau từng nước")
        caption.setProperty("role", "section")
        details.addWidget(caption)
        details.addWidget(self.graph)
        self.sentence = QLabel()
        details.addWidget(self.sentence)
        details.addLayout(self._build_accuracy())
        details.addLayout(self._build_table())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self._details)
        layout.addWidget(self.button)

    def _build_accuracy(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)
        heading = QLabel("Accuracy")
        heading.setProperty("role", "section")
        row.addWidget(heading)
        self.accuracy: dict[chess.Color, QLabel] = {}
        for color, name in ((chess.WHITE, "Trắng"), (chess.BLACK, "Đen")):
            row.addStretch(1)
            row.addWidget(QLabel(name))
            self.accuracy[color] = QLabel()
            self.accuracy[color].setProperty("role", "accuracy")
            row.addWidget(self.accuracy[color])
        row.addStretch(1)
        return row

    def _build_table(self) -> QGridLayout:
        """Counts every kind of move: the four good kinds on the left, the four bad ones on the right."""
        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(2)
        self.counts: dict[tuple[chess.Color, str], QLabel] = {}
        for index, (label, (name, _meaning)) in enumerate(LABEL_NAMES.items()):
            row, left = 1 + index % 4, 5 * (index // 4)
            title = QLabel(name)
            title.setToolTip(label_tip(label))
            grid.addWidget(label_badge(label), row, left)
            grid.addWidget(title, row, left + 1)
            for column, color in ((left + 2, chess.WHITE), (left + 3, chess.BLACK)):
                self.counts[color, label] = QLabel()
                grid.addWidget(self.counts[color, label], row, column, Qt.AlignmentFlag.AlignCenter)
        for left in (0, 5):
            for column, name in ((left + 2, "Trắng"), (left + 3, "Đen")):
                heading = QLabel(name)
                heading.setProperty("role", "section")
                grid.addWidget(heading, 0, column, Qt.AlignmentFlag.AlignCenter)
        grid.setColumnMinimumWidth(4, 14)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(6, 1)
        return grid

    def show_review(
        self,
        positions: list[ScoredPosition],
        reports: dict[chess.Color, SideReport],
        scoring: bool,
    ) -> None:
        self._scoring = scoring
        scored = sum(position.chance is not None for position in positions)
        has_moves = len(positions) > 1
        self._details.setVisible(has_moves and (scoring or scored > 0))
        self.button.setVisible(has_moves and scored < len(positions))
        if scoring:
            self.button.setText(f"Đang chấm {scored}/{len(positions)}. Bấm để dừng")
        elif scored:
            self.button.setText(f"Chấm nốt {len(positions) - scored} nước còn lại")
        else:
            self.button.setText("Chấm điểm cả ván")
        self.graph.show_positions(positions)
        current = [position for position in positions if position.current and position.label]
        self.sentence.setText(explain(current[0]) if current else "Bấm vào đồ thị để xem từng nước.")
        for color, report in reports.items():
            self.accuracy[color].setText("–" if report.accuracy is None else f"{report.accuracy:.1f}")
            for label in LABEL_NAMES:
                self.counts[color, label].setText(str(report.labels.count(label)))

    def _on_button(self) -> None:
        if self._scoring:
            self.stop_requested.emit()
        else:
            self.score_requested.emit()
