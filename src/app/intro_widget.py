"""Start screen: a board on the left, and pages to choose what to do on the right."""

from __future__ import annotations

import random

import chess
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.chess.board_manager import BoardManager
from src.chess.board_widget import BoardWidget
from src.chess.icons import (
    analysis_icon,
    back_icon,
    bot_icon,
    gear_icon,
    globe_icon,
    graph_icon,
    people_icon,
    play_icon,
    shuffle_icon,
)
from src.chess.pieces import piece_pixmap, svg_pixmap
from src.chess.themes import palette
from src.data import AppSettings
from src.feature.offline_play.ai.difficulty import DEFAULT_DIFFICULTY_LEVEL, DIFFICULTY_PRESETS
from src.feature.offline_play.ai.setup_dialog import BotSetup
from src.feature.offline_play.time_control import NO_CLOCK, TIME_CONTROLS, TimeControl

HOME, PLAY, HUMAN, BOT = range(4)


class _LevelScale(QWidget):
    """Marks under the slider: one per level, taller where a new group starts."""

    def __init__(self, levels: list[int]) -> None:
        super().__init__()
        self._levels = levels
        self._color = QColor()
        self.setFixedHeight(16)

    def set_mark_color(self, color: str) -> None:
        self._color = QColor(color)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        presets = [DIFFICULTY_PRESETS[level] for level in self._levels]
        usable = self.width() - 20
        for index, preset in enumerate(presets):
            boundary = index == 0 or preset.group != presets[index - 1].group
            painter.setPen(QPen(self._color, 2 if boundary else 1))
            x = 10 + int(index * usable / (len(presets) - 1))
            painter.drawLine(x, 1, x, 14 if boundary else 8)


class _MenuButton(QPushButton):
    """Wide button with a picture, a name, and one line that explains it."""

    def __init__(self, draw, title: str, hint: str, ready: bool = True) -> None:
        super().__init__()
        self._draw = draw
        self.setProperty("role", "menu")
        self.setMinimumHeight(84)
        self.setEnabled(ready)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._picture = QLabel()
        name = QLabel(title)
        name.setProperty("role", "title")
        note = QLabel(hint)
        note.setProperty("role", "muted")
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addStretch(1)
        text.addWidget(name)
        text.addWidget(note)
        text.addStretch(1)
        row = QHBoxLayout(self)
        row.setContentsMargins(18, 8, 18, 8)
        row.setSpacing(16)
        row.addWidget(self._picture)
        row.addLayout(text, stretch=1)
        for label in (self._picture, name, note):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paint_picture(self, colors: dict[str, str]) -> None:
        ink = colors["action"] if self.isEnabled() else colors["muted"]
        self._picture.setPixmap(svg_pixmap(self._draw(ink), 48))


class IntroWidget(QWidget):
    play_human_clicked = Signal(object)
    play_ai_clicked = Signal(object)
    analysis_clicked = Signal()
    settings_clicked = Signal()

    def __init__(self, settings: AppSettings) -> None:
        super().__init__()
        self.setObjectName("HomePage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._levels = sorted(DIFFICULTY_PRESETS)
        self._menu_buttons: list[_MenuButton] = []
        self._glyph_buttons: list[tuple[QPushButton, object]] = []

        self._preview = BoardWidget(BoardManager(), settings=settings)
        self._preview.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._pages = QStackedWidget()
        for page in (self._build_home(), self._build_play(), self._build_human(), self._build_bot()):
            self._pages.addWidget(page)
        card = QWidget()
        card.setObjectName("Card")
        card.setFixedWidth(420)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.addWidget(self._pages)

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(20)
        root.addWidget(self._preview, stretch=1)
        root.addWidget(card)
        self.apply_settings(settings)

    def show_home(self) -> None:
        self._open(HOME)

    def _open(self, page: int) -> None:
        self._pages.setCurrentIndex(page)
        self._turn_preview()

    def _turn_preview(self) -> None:
        """Shows the board from the side the user will play against the bot."""
        plays_black = self._color_group.checkedButton().property("value") == "black"
        self._preview.set_flipped(plays_black and self._pages.currentIndex() == BOT)

    def apply_settings(self, settings: AppSettings) -> None:
        colors = palette(settings.ui_mode)
        self._preview.apply_settings(settings)
        self._logo.setPixmap(piece_pixmap("N", settings.piece_style, 56))
        self._white.setIcon(QIcon(piece_pixmap("K", settings.piece_style, 44)))
        self._black.setIcon(QIcon(piece_pixmap("k", settings.piece_style, 44)))
        self._scale.set_mark_color(colors["muted"])
        for button in self._menu_buttons:
            button.paint_picture(colors)
        for button, draw in self._glyph_buttons:
            button.setIcon(QIcon(svg_pixmap(draw(colors["text"]), button.iconSize().width())))

    def _build_home(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        brand = QHBoxLayout()
        self._logo = QLabel()
        name = QLabel("REALCHESS")
        name.setProperty("role", "brand")
        brand.addWidget(self._logo)
        brand.addWidget(name)
        brand.addStretch(1)
        brand.addWidget(self._glyph_button(gear_icon, "Cài đặt", self.settings_clicked.emit))
        layout.addLayout(brand)
        layout.addSpacing(12)

        play = self._menu_button(play_icon, "Chơi", "Với bot, hoặc hai người một máy")
        play.clicked.connect(lambda: self._open(PLAY))
        analysis = self._menu_button(analysis_icon, "Phân tích", "Dựng thế cờ và xem máy gợi ý")
        analysis.clicked.connect(self.analysis_clicked.emit)
        graph = self._menu_button(graph_icon, "Đồ thị khai cuộc", "Đang làm", ready=False)
        for button in (play, analysis, graph):
            layout.addWidget(button)
        layout.addStretch(1)
        return page

    def _build_play(self) -> QWidget:
        page, layout = self._page("Chơi", back_to=HOME)
        bot = self._menu_button(bot_icon, "Bot", "Chọn sức cờ từ 250 đến 3200")
        bot.clicked.connect(lambda: self._open(BOT))
        people = self._menu_button(people_icon, "2 người", "Lần lượt đi trên cùng một máy")
        people.clicked.connect(lambda: self._open(HUMAN))
        online = self._menu_button(globe_icon, "Online", "Chưa làm", ready=False)
        for button in (bot, people, online):
            layout.addWidget(button)
        layout.addStretch(1)
        return page

    def _build_human(self) -> QWidget:
        page, layout = self._page("2 người", back_to=PLAY)
        layout.addWidget(self._section("Thời gian"))
        choices, times = self._time_choices(TimeControl(10))
        layout.addLayout(choices)
        layout.addStretch(1)
        start = self._start_button()
        start.clicked.connect(lambda: self.play_human_clicked.emit(times.checkedButton().property("value")))
        layout.addWidget(start)
        return page

    def _build_bot(self) -> QWidget:
        page, layout = self._page("Bot", back_to=PLAY)

        layout.addWidget(self._section("Bạn cầm quân"))
        self._color_group = QButtonGroup(self)
        self._white = self._color_button("white", "Trắng")
        self._black = self._color_button("black", "Đen")
        either = self._color_button("random", "Ngẫu nhiên")
        self._glyph_buttons.append((either, shuffle_icon))
        self._white.setChecked(True)
        colors = QHBoxLayout()
        for button in (self._white, self._black, either):
            colors.addWidget(button)
        layout.addLayout(colors)

        layout.addSpacing(8)
        layout.addWidget(self._section("Thời gian"))
        choices, self._bot_times = self._time_choices(NO_CLOCK)
        layout.addLayout(choices)

        layout.addSpacing(8)
        strength = QHBoxLayout()
        strength.addWidget(self._section("Sức cờ"))
        strength.addStretch(1)
        self._elo = QLabel()
        self._elo.setProperty("role", "title")
        strength.addWidget(self._elo)
        layout.addLayout(strength)
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(0, len(self._levels) - 1)
        self._slider.setPageStep(1)
        self._slider.setMinimumHeight(24)
        self._slider.valueChanged.connect(self._show_elo)
        self._slider.setValue(self._levels.index(DEFAULT_DIFFICULTY_LEVEL))
        self._scale = _LevelScale(self._levels)
        layout.addWidget(self._slider)
        layout.addWidget(self._scale)

        layout.addSpacing(8)
        self._undo = QCheckBox("Cho phép đi lại")
        self._undo.setChecked(True)
        layout.addWidget(self._undo)

        layout.addStretch(1)
        start = self._start_button()
        start.clicked.connect(self._emit_bot)
        layout.addWidget(start)
        return page

    def _page(self, title: str, back_to: int) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        header = QHBoxLayout()
        header.setSpacing(12)
        header.addWidget(self._glyph_button(back_icon, "Quay lại", lambda: self._open(back_to)))
        name = QLabel(title)
        name.setProperty("role", "title")
        header.addWidget(name, stretch=1)
        layout.addLayout(header)
        layout.addSpacing(8)
        return page, layout

    def _section(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("role", "section")
        return label

    def _menu_button(self, draw, title: str, hint: str, ready: bool = True) -> _MenuButton:
        button = _MenuButton(draw, title, hint, ready)
        self._menu_buttons.append(button)
        return button

    def _glyph_button(self, draw, tip: str, action) -> QPushButton:
        button = QPushButton()
        button.setProperty("role", "icon")
        button.setToolTip(tip)
        button.setFixedSize(40, 40)
        button.setIconSize(QSize(24, 24))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda: action())
        self._glyph_buttons.append((button, draw))
        return button

    def _color_button(self, value: str, tip: str) -> QPushButton:
        button = QPushButton()
        button.setCheckable(True)
        button.setProperty("value", value)
        button.setProperty("role", "piece")
        button.setToolTip(tip)
        button.setMinimumHeight(64)
        button.setIconSize(QSize(44, 44))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(self._turn_preview)
        self._color_group.addButton(button)
        return button

    def _time_choices(self, chosen: TimeControl) -> tuple[QVBoxLayout, QButtonGroup]:
        """A grid of time limits, with a line below that explains the chosen one."""
        hint = QLabel(chosen.hint)
        hint.setProperty("role", "muted")
        grid = QGridLayout()
        grid.setSpacing(8)
        group = QButtonGroup(self)
        for index, time_control in enumerate(TIME_CONTROLS):
            button = QPushButton(time_control.label)
            button.setCheckable(True)
            button.setChecked(time_control == chosen)
            button.setProperty("value", time_control)
            button.setToolTip(time_control.hint)
            button.setMinimumHeight(48)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            group.addButton(button)
            grid.addWidget(button, index // 3, index % 3)
        group.buttonClicked.connect(lambda button: hint.setText(button.property("value").hint))
        layout = QVBoxLayout()
        layout.addLayout(grid)
        layout.addWidget(hint)
        return layout, group

    def _start_button(self) -> QPushButton:
        button = QPushButton("Bắt đầu")
        button.setProperty("role", "primary")
        button.setMinimumHeight(56)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button

    def _show_elo(self, index: int) -> None:
        preset = DIFFICULTY_PRESETS[self._levels[index]]
        self._elo.setText(f"{preset.group} · {preset.elo}")

    def _emit_bot(self) -> None:
        value = self._color_group.checkedButton().property("value")
        if value == "random":
            value = random.choice(("white", "black"))
        self.play_ai_clicked.emit(
            BotSetup(
                human_color=chess.WHITE if value == "white" else chess.BLACK,
                difficulty_level=self._levels[self._slider.value()],
                time=self._bot_times.checkedButton().property("value"),
                allow_undo=self._undo.isChecked(),
            )
        )
