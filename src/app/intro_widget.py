from __future__ import annotations

import random

import chess
from PySide6.QtCore import QByteArray, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QKeyEvent, QMouseEvent, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.chess.themes import build_piece_svg
from src.feature.offline_play.ai.difficulty import DEFAULT_DIFFICULTY_LEVEL, DIFFICULTY_PRESETS
from src.feature.offline_play.ai.setup_dialog import BotSetup

from src.chess.themes import palette as theme_palette


def _pixmap(svg_markup: str, size: int) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(svg_markup.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap


def _piece_pixmap(symbol: str, size: int) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(build_piece_svg(symbol, "classic")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap


def _stroke(body: str, color: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="none" '
        f'stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def _gear(color: str) -> str:
    return _stroke(
        '<circle cx="24" cy="24" r="6"/>'
        '<path d="M24 6v4M24 38v4M6 24h4M38 24h4M11 11l3 3M34 34l3 3M37 11l-3 3M14 34l-3 3"/>',
        color,
    )


def _play(color: str) -> str:
    return _stroke(
        '<rect x="8" y="8" width="14" height="14" rx="2"/><rect x="26" y="8" width="14" height="14" rx="2"/>'
        '<rect x="8" y="26" width="14" height="14" rx="2"/><rect x="26" y="26" width="14" height="14" rx="2"/>',
        color,
    )


def _analysis(color: str) -> str:
    return _stroke(
        '<path d="M8 38h32"/><rect x="12" y="24" width="6" height="14" rx="1"/>'
        '<rect x="21" y="16" width="6" height="22" rx="1"/><rect x="30" y="10" width="6" height="28" rx="1"/>',
        color,
    )


def _graph(color: str) -> str:
    return _stroke(
        '<circle cx="14" cy="32" r="4"/><circle cx="24" cy="16" r="4"/>'
        '<circle cx="36" cy="28" r="4"/><path d="M17 29l5-10M27 18l6 8"/>',
        color,
    )


def _people(color: str) -> str:
    return _stroke(
        '<circle cx="17" cy="16" r="5"/><path d="M8 36c1-7 5-10 9-10s8 3 9 10"/>'
        '<circle cx="33" cy="18" r="4"/><path d="M29 36c1-5 3-8 6-8 4 0 6 3 7 8"/>',
        color,
    )


def _globe(color: str) -> str:
    return _stroke(
        '<circle cx="24" cy="24" r="14"/><ellipse cx="24" cy="24" rx="6" ry="14"/>'
        '<path d="M10 24h28M12 16h24M12 32h24"/>',
        color,
    )


def _bot(color: str) -> str:
    return _stroke(
        f'<rect x="14" y="16" width="20" height="16" rx="3"/>'
        f'<circle cx="20" cy="24" r="1.6" fill="{color}"/>'
        f'<circle cx="28" cy="24" r="1.6" fill="{color}"/>'
        f'<path d="M24 16V10"/><circle cx="24" cy="8" r="2"/>',
        color,
    )


def _shuffle(color: str) -> str:
    return _stroke(
        '<path d="M10 16h8l14 16h6"/><path d="M32 16h6"/><path d="M10 32h8l4-5"/>'
        '<path d="M34 14l4 2-4 2M34 30l4 2-4 2"/>',
        color,
    )


def _undo(color: str) -> str:
    return _stroke('<path d="M18 16H12v-6"/><path d="M12 16a14 14 0 1 1-2 8"/>', color)


def _back(color: str) -> str:
    return _stroke('<path d="M30 12L16 24l14 12"/>', color)


def _start(color: str) -> str:
    return _stroke(f'<path d="M18 12l18 12-18 12z" fill="{color}"/>', color)


def _qss(mode: str) -> str:
    p = theme_palette(mode)
    return f"""
    #IntroWidget {{ background-color: {p["bg"]}; }}
    #AppTitle {{
        color: {p["text"]};
        font-size: 36px;
        font-weight: 700;
        letter-spacing: 2px;
        background: transparent;
    }}
    #ModeName {{
        color: {p["text"]};
        font-size: 14px;
        font-weight: 600;
        background: transparent;
    }}
    #ModeName[later="true"] {{
        color: {p["muted"]};
    }}
    #IconButton, #ChoiceButton, #MiniButton {{
        background-color: {p["surface"]};
        border: 1px solid {p["border"]};
        border-radius: 16px;
        color: {p["text"]};
        font-size: 22px;
        font-weight: 700;
    }}
    #IconButton:hover, #ChoiceButton:hover, #MiniButton:hover {{
        border: 1.5px solid {p["action"]};
    }}
    #ChoiceButton:checked, #MiniButton:checked {{
        border: 2px solid {p["action"]};
        background-color: {p["elevated"]};
    }}
    #EloLabel {{
        color: {p["text"]};
        font-size: 24px;
        font-weight: 700;
        background: transparent;
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: {p["border"]};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        width: 18px;
        height: 18px;
        margin: -8px 0;
        border-radius: 9px;
        background: {p["action"]};
    }}
    """


class _LevelScale(QWidget):
    def __init__(self, levels: list[int], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._levels = levels
        self._color = QColor(theme_palette("light")["muted"])
        self.setFixedSize(680, 16)

    def set_mark_color(self, color: str) -> None:
        self._color = QColor(color)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        presets = [DIFFICULTY_PRESETS[level] for level in self._levels]
        count = len(presets)
        if count < 2:
            painter.end()
            return
        usable = self.width() - 18
        for index, preset in enumerate(presets):
            boundary = index == 0 or preset.group != presets[index - 1].group
            pen = QPen(self._color)
            pen.setWidth(2 if boundary else 1)
            painter.setPen(pen)
            x = 9 + int(index * usable / (count - 1))
            painter.drawLine(x, 1, x, 14 if boundary else 8)
        painter.end()


class _ModeButton(QPushButton):
    def __init__(self, icon: QIcon, title: str, later: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("IconButton")
        self.setToolTip(title)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedSize(168, 188)
        if later:
            self.setProperty("later", True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 22, 12, 16)
        layout.setSpacing(12)
        self._picture = QLabel()
        self._picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._picture.setPixmap(icon.pixmap(QSize(52, 52)))
        self._picture.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(self._picture)
        name = QLabel(title)
        name.setObjectName("ModeName")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        if later:
            name.setProperty("later", True)
        layout.addWidget(name)

    def set_glyph(self, svg: str) -> None:
        self._picture.setPixmap(QIcon(_pixmap(svg, 56)).pixmap(QSize(52, 52)))

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        self.clearFocus()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
            return
        super().keyPressEvent(event)


class _IconButton(QPushButton):
    def __init__(self, icon: QIcon | None, tip: str, size: int = 112, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("IconButton")
        self.setToolTip(tip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedSize(size, size)
        if icon is not None:
            self.setIcon(icon)
            self.setIconSize(QSize(52, 52))

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        self.clearFocus()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
            return
        super().keyPressEvent(event)


def _choice(icon: QIcon | None, tip: str, text: str = "") -> QPushButton:
    button = QPushButton(text)
    button.setObjectName("ChoiceButton")
    button.setToolTip(tip)
    button.setCheckable(True)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    button.setFixedSize(72, 72)
    if icon is not None:
        button.setIcon(icon)
        button.setIconSize(QSize(40, 40))
    return button


class IntroWidget(QWidget):
    play_human_clicked = Signal()
    play_ai_clicked = Signal(object)
    analysis_clicked = Signal()
    settings_clicked = Signal()

    def __init__(self, ui_mode: str = "light", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("IntroWidget")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._levels = [preset.level for preset in sorted(DIFFICULTY_PRESETS.values(), key=lambda item: item.level)]
        self._tint_modes: list[tuple[_ModeButton, object, bool]] = []
        self._tint_icons: list[tuple[QPushButton, object, int]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self._pages = QStackedWidget()
        root.addWidget(self._pages)
        self._pages.addWidget(self._build_home())
        self._pages.addWidget(self._build_play())
        self._pages.addWidget(self._build_bot())
        self.apply_ui_mode(ui_mode)

    def show_home(self) -> None:
        self._pages.setCurrentIndex(0)

    def apply_ui_mode(self, mode: str) -> None:
        colors = theme_palette(mode)
        self.setStyleSheet(_qss(mode))
        self._settings_btn.setIcon(QIcon(_pixmap(_gear(colors["text"]), 22)))
        self._scale.set_mark_color(colors["muted"])
        for button, draw, later in self._tint_modes:
            ink = colors["muted"] if later else colors["action"]
            button.set_glyph(draw(ink))
        for button, draw, size in self._tint_icons:
            button.setIcon(QIcon(_pixmap(draw(colors["action"]), size)))
            button.setIconSize(QSize(size, size))

    def _build_home(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 32)
        bar = QHBoxLayout()
        bar.addStretch()
        self._settings_btn = _IconButton(None, "Cài đặt", 44)
        self._settings_btn.setObjectName("MiniButton")
        self._settings_btn.setIconSize(QSize(22, 22))
        self._settings_btn.clicked.connect(self.settings_clicked.emit)
        bar.addWidget(self._settings_btn)
        layout.addLayout(bar)
        layout.addStretch(2)
        title = QLabel("REALCHESS")
        title.setObjectName("AppTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addSpacing(36)
        row = QHBoxLayout()
        row.setSpacing(28)
        row.addStretch(1)
        play = self._mode_button(_play, "Play")
        play.clicked.connect(lambda: self._pages.setCurrentIndex(1))
        analysis = self._mode_button(_analysis, "Analysis")
        analysis.clicked.connect(self.analysis_clicked.emit)
        graph = self._mode_button(_graph, "Đồ thị", later=True)
        row.addWidget(play)
        row.addWidget(analysis)
        row.addWidget(graph)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(3)
        return page

    def _build_play(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.addWidget(self._back_button(0), alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(2)
        row = QHBoxLayout()
        row.setSpacing(28)
        row.addStretch(1)
        online = self._mode_button(_globe, "Online", later=True)
        people = self._mode_button(_people, "2 người")
        people.clicked.connect(self.play_human_clicked.emit)
        bots = self._mode_button(_bot, "Bot")
        bots.clicked.connect(lambda: self._pages.setCurrentIndex(2))
        row.addWidget(online)
        row.addWidget(people)
        row.addWidget(bots)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(3)
        return page

    def _build_bot(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.addWidget(self._back_button(1), alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)

        self._color_group = QButtonGroup(self)
        self._color_group.setExclusive(True)
        white = _choice(QIcon(_piece_pixmap("K", 40)), "Trắng")
        white.setProperty("value", "white")
        black = _choice(QIcon(_piece_pixmap("k", 40)), "Đen")
        black.setProperty("value", "black")
        random_color = _choice(None, "Ngẫu nhiên")
        self._tint_icons.append((random_color, _shuffle, 36))
        random_color.setProperty("value", "random")
        white.setChecked(True)
        layout.addLayout(self._group_row(self._color_group, (white, black, random_color)))

        layout.addSpacing(18)
        self._time_group = QButtonGroup(self)
        self._time_group.setExclusive(True)
        times = []
        for minutes, tip in ((0, "Không giới hạn"), (1, "1 phút"), (5, "5 phút"), (10, "10 phút")):
            button = _choice(None, tip, "∞" if minutes == 0 else str(minutes))
            button.setProperty("value", minutes)
            times.append(button)
        times[0].setChecked(True)
        layout.addLayout(self._group_row(self._time_group, times))

        layout.addSpacing(18)
        tools = QHBoxLayout()
        tools.addStretch(1)
        self._undo = _choice(None, "Đi lại")
        self._tint_icons.append((self._undo, _undo, 36))
        self._undo.setChecked(True)
        tools.addWidget(self._undo)
        tools.addStretch(1)
        layout.addLayout(tools)

        layout.addSpacing(22)
        self._elo = QLabel()
        self._elo.setObjectName("EloLabel")
        self._elo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._elo)
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(0, len(self._levels) - 1)
        default_index = self._levels.index(DEFAULT_DIFFICULTY_LEVEL)
        self._slider.setValue(default_index)
        self._slider.setSingleStep(1)
        self._slider.setPageStep(1)
        self._slider.valueChanged.connect(self._show_elo)
        self._slider.setFixedWidth(680)
        self._scale = _LevelScale(self._levels)
        slider_box = QVBoxLayout()
        slider_box.setSpacing(2)
        slider_box.addWidget(self._slider)
        slider_box.addWidget(self._scale)
        slider_row = QHBoxLayout()
        slider_row.addStretch(1)
        slider_row.addLayout(slider_box)
        slider_row.addStretch(1)
        layout.addLayout(slider_row)
        self._show_elo(default_index)

        layout.addSpacing(28)
        start = _IconButton(None, "Bắt đầu", 84)
        self._tint_icons.append((start, _start, 48))
        start.clicked.connect(self._emit_bot)
        layout.addWidget(start, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch(2)
        return page

    def _mode_button(self, draw, title: str, later: bool = False) -> _ModeButton:
        button = _ModeButton(QIcon(_pixmap(draw(theme_palette("light")["action"]), 56)), title, later)
        self._tint_modes.append((button, draw, later))
        return button

    def _back_button(self, page: int) -> QPushButton:
        button = _IconButton(None, "Quay lại", 44)
        self._tint_icons.append((button, _back, 28))
        button.setObjectName("MiniButton")
        button.setIconSize(QSize(22, 22))
        button.clicked.connect(lambda: self._pages.setCurrentIndex(page))
        return button

    def _group_row(self, group: QButtonGroup, buttons: tuple[QPushButton, ...] | list[QPushButton]) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(14)
        row.addStretch(1)
        for button in buttons:
            group.addButton(button)
            row.addWidget(button)
        row.addStretch(1)
        return row

    def _show_elo(self, index: int) -> None:
        preset = DIFFICULTY_PRESETS[self._levels[index]]
        self._elo.setText(f"{preset.group}    {preset.elo}")

    def _emit_bot(self) -> None:
        raw_color = self._color_group.checkedButton().property("value")
        if raw_color == "white":
            color = chess.WHITE
        elif raw_color == "black":
            color = chess.BLACK
        else:
            color = random.choice([chess.WHITE, chess.BLACK])
        minutes = int(self._time_group.checkedButton().property("value"))
        level = self._levels[self._slider.value()]
        self.play_ai_clicked.emit(
            BotSetup(
                human_color=color,
                difficulty_level=level,
                minutes=minutes,
                allow_undo=self._undo.isChecked(),
            )
        )
