"""The result of scoring a whole game: a graph, the accuracy of both sides, and one button."""

from __future__ import annotations

import chess
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QGridLayout, QLabel, QPushButton, QToolTip, QVBoxLayout, QWidget

from src.chess.themes import BLACK_SIDE, LABEL_COLORS, WHITE_SIDE, palette
from src.feature.analysis.accuracy import BLUNDER, INACCURACY, MISTAKE
from src.feature.analysis.game import ScoredPosition, SideReport

LABEL_NAMES = {
    INACCURACY: ("Lỗi nhẹ", "Inaccuracy: mất từ 5 điểm cơ hội thắng"),
    MISTAKE: ("Lỗi vừa", "Mistake: mất từ 10 điểm cơ hội thắng"),
    BLUNDER: ("Lỗi nặng", "Blunder: mất từ 15 điểm cơ hội thắng"),
}


def label_badge(label: str) -> QLabel:
    """The small colored mark behind a bad move. The symbol says the same as the color."""
    badge = QLabel(label)
    badge.setProperty("role", "badge")
    badge.setProperty("label", label)
    badge.setFixedSize(26, 18)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setToolTip(LABEL_NAMES[label][1])
    return badge


class ChanceGraph(QWidget):
    """White's winning chance after every move. The white part grows when White is better."""

    position_clicked = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._positions: list[ScoredPosition] = []
        self._colors = palette("light")
        self.setFixedHeight(84)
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
            if position.label:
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
        text = position.text or "Thế ban đầu"
        if position.label:
            text += f" {position.label} {LABEL_NAMES[position.label][0].lower()}"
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
        details.addLayout(self._build_table())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self._details)
        layout.addWidget(self.button)

    def _build_table(self) -> QGridLayout:
        """One row for each side. The header explains the marks used in the graph and the moves."""
        grid = QGridLayout()
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(2)
        heading = QLabel("Accuracy")
        heading.setProperty("role", "section")
        grid.addWidget(heading, 0, 1, Qt.AlignmentFlag.AlignCenter)
        for column, (label, (name, tip)) in enumerate(LABEL_NAMES.items()):
            text = QLabel(name)
            text.setProperty("role", "section")
            text.setToolTip(tip)
            grid.addWidget(label_badge(label), 0, 2 + column * 2, Qt.AlignmentFlag.AlignRight)
            grid.addWidget(text, 0, 3 + column * 2)

        self.accuracy: dict[chess.Color, QLabel] = {}
        self.counts: dict[tuple[chess.Color, str], QLabel] = {}
        for row, (color, name) in enumerate(((chess.WHITE, "Trắng"), (chess.BLACK, "Đen")), start=1):
            grid.addWidget(QLabel(name), row, 0)
            self.accuracy[color] = QLabel()
            self.accuracy[color].setProperty("role", "accuracy")
            grid.addWidget(self.accuracy[color], row, 1, Qt.AlignmentFlag.AlignCenter)
            for column, label in enumerate(LABEL_NAMES):
                self.counts[color, label] = QLabel()
                grid.addWidget(self.counts[color, label], row, 2 + column * 2, 1, 2, Qt.AlignmentFlag.AlignCenter)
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
        for color, report in reports.items():
            self.accuracy[color].setText("–" if report.accuracy is None else f"{report.accuracy:.1f}")
            for label in LABEL_NAMES:
                self.counts[color, label].setText(str(report.labels.count(label)))

    def _on_button(self) -> None:
        if self._scoring:
            self.stop_requested.emit()
        else:
            self.score_requested.emit()
