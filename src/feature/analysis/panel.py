from __future__ import annotations

import html
import os
from typing import Optional

import chess
from PySide6.QtCore import QByteArray, QEvent, QMimeData, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QDrag, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from src.chess import BoardManager
from src.chess.board_widget import PIECE_MIME
from src.chess.themes import (
    build_piece_svg,
    faded,
    icon_button_stylesheet,
    palette,
    primary_button_stylesheet,
)
from src.feature.analysis.game import MoveListRow, MoveView

_PIECE_ORDER = ("P", "N", "B", "R", "Q", "K", "p", "n", "b", "r", "q", "k")


_PIECE_NAMES = {
    "P": "Tốt trắng",
    "N": "Mã trắng",
    "B": "Tượng trắng",
    "R": "Xe trắng",
    "Q": "Hậu trắng",
    "K": "Vua trắng",
    "p": "Tốt đen",
    "n": "Mã đen",
    "b": "Tượng đen",
    "r": "Xe đen",
    "q": "Hậu đen",
    "k": "Vua đen",
    "": "Tẩy quân",
}

_ICON_BUTTON_STYLE = icon_button_stylesheet("light")

_TRASH_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M5 7h14M9 7V5h6v2M8 7l1 12h6l1-12" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_ERASER_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M4 16l6-8 8 6-4 5H8z" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linejoin="round"/>
  <path d="M4 20h16" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round"/>
</svg>
"""

_FLIP_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M7 8h9l-2.2-2.2M17 16H8l2.2 2.2" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_HAND_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M8 11V7.2a1.15 1.15 0 0 1 2.3 0V11" fill="none" stroke="#1F2937" stroke-width="1.7" stroke-linecap="round"/>
  <path d="M10.3 10.2V5.6a1.15 1.15 0 0 1 2.3 0V11" fill="none" stroke="#1F2937" stroke-width="1.7" stroke-linecap="round"/>
  <path d="M12.6 10.4V7a1.15 1.15 0 0 1 2.3 0V12.2" fill="none" stroke="#1F2937" stroke-width="1.7" stroke-linecap="round"/>
  <path d="M8 12.2 6.4 13.4c-.8.6-1 1.7-.4 2.5l1 1.6c.7 1.1 1.9 1.8 3.2 1.8h2.4c2.1 0 3.8-1.6 3.8-3.6v-3.2a1.15 1.15 0 0 0-2.3 0" fill="none" stroke="#1F2937" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_NAV_START_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M7 6v12M16 7L10 12l6 5" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_NAV_BACK_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M14 7L8 12l6 5" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_NAV_FORWARD_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M10 7l6 5-6 5" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_NAV_END_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M8 7l6 5-6 5M17 6v12" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

_RESET_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <path d="M12 6a6 6 0 1 1-5.2 3" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M7 4v5h5" fill="none" stroke="#1F2937" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def _svg_icon(markup: str, size: int = 22) -> QIcon:
    renderer = QSvgRenderer(QByteArray(markup.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


def _icon_button(markup: str, tip: str, checkable: bool = False) -> QPushButton:
    button = QPushButton()
    button.setIcon(_svg_icon(markup))
    button.setIconSize(QSize(20, 20))
    button.setFixedSize(40, 40)
    button.setToolTip(tip)
    button.setCheckable(checkable)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setProperty("svg", markup)
    button.setStyleSheet(_ICON_BUTTON_STYLE)
    return button


def _piece_icon(symbol: str, size: int = 40) -> QIcon:
    renderer = QSvgRenderer(QByteArray(build_piece_svg(symbol, "classic")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


class _PieceButton(QPushButton):
    released_drag = Signal()

    def __init__(self, symbol: str) -> None:
        super().__init__()
        self.symbol = symbol
        self._press: Optional[QPoint] = None
        self._dragged = False
        self.setCheckable(True)
        self.setFixedSize(44, 44)
        self.setIcon(_piece_icon(symbol))
        self.setIconSize(QSize(32, 32))
        self.setProperty("role", "piece")
        self.setToolTip(_PIECE_NAMES[symbol])
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(_ICON_BUTTON_STYLE)

    def mousePressEvent(self, event) -> None:
        self._press = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._press is None or not (event.buttons() & Qt.MouseButton.LeftButton):
            super().mouseMoveEvent(event)
            return
        if (event.position().toPoint() - self._press).manhattanLength() < QApplication.startDragDistance():
            return
        self._press = None
        self._dragged = True
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(PIECE_MIME, QByteArray(self.symbol.encode("ascii")))
        drag.setMimeData(mime)
        drag.setPixmap(self.icon().pixmap(36, 36))
        drag.setHotSpot(QPoint(18, 18))
        drag.exec(Qt.DropAction.CopyAction)

    def mouseReleaseEvent(self, event) -> None:
        dragged = self._dragged
        self._dragged = False
        self._press = None
        if dragged:
            self.setDown(False)
            event.accept()
            self.released_drag.emit()
            return
        super().mouseReleaseEvent(event)


class _LineRow(QFrame):
    jumped = Signal(object)

    def __init__(self, line: dict, expanded: bool = False) -> None:
        super().__init__()
        self._expanded = expanded
        self._pv = list(line.get("pv") or [])
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 1, 2, 1)
        layout.setSpacing(6)
        badge = QLabel()
        self.badge = badge
        badge.setFixedWidth(52)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_eval(str(line.get("eval", "0.00")))
        self.moves = QLabel(_pv_html(line))
        self.moves.setProperty("role", "line")
        self.moves.setMinimumWidth(0)
        self.moves.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.moves.setTextFormat(Qt.TextFormat.RichText)
        self.moves.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.moves.setOpenExternalLinks(False)
        self.moves.linkActivated.connect(self._on_link)
        self._toggle = QToolButton()
        self._toggle.setAutoRaise(True)
        self._toggle.setFixedSize(22, 22)
        self._toggle.clicked.connect(self._on_toggle)
        layout.addWidget(badge)
        layout.addWidget(self.moves, stretch=1)
        layout.addWidget(self._toggle)
        self._apply_expand()

    def _on_toggle(self, _checked: bool = False) -> None:
        self._expanded = not self._expanded
        self._apply_expand()

    def _apply_expand(self) -> None:
        self.moves.setWordWrap(self._expanded)
        if self._expanded:
            self.moves.setMaximumHeight(16777215)
            self._toggle.setArrowType(Qt.ArrowType.UpArrow)
        else:
            self.moves.setMaximumHeight(20)
            self._toggle.setArrowType(Qt.ArrowType.DownArrow)

    def is_expanded(self) -> bool:
        return self._expanded

    def set_eval(self, text: str) -> None:
        self.badge.setText(text)
        black_better = text.startswith("-") or text.startswith("#-")
        if black_better:
            colors = "background: #14263D; color: #F3F0E8; border: 1px solid #14263D;"
        else:
            colors = "background: #F5F3EC; color: #14263D; border: 1px solid #DCE3E8;"
        self.badge.setStyleSheet(
            f"{colors} border-radius: 6px; font-weight: 700; padding: 2px;"
        )

    def _on_link(self, href: str) -> None:
        count = int(href)
        self.jumped.emit({"pv": self._pv[:count]})


def _pv_html(line: dict) -> str:
    parts: list[str] = []
    ply = 0
    for san_bit in str(line.get("san") or "").split():
        if san_bit[:1].isdigit():
            parts.append(html.escape(san_bit))
            continue
        ply += 1
        parts.append(f'<a href="{ply}" style="color:#5A9BCB; text-decoration:none;">{html.escape(san_bit)}</a>')
    return " ".join(parts)


class AnalysisPanel(QWidget):
    load_requested = Signal(str)
    home_requested = Signal()
    setup_requested = Signal()
    flip_requested = Signal()
    reset_requested = Signal()
    clear_requested = Signal()
    save_requested = Signal()
    nav_requested = Signal(str)
    piece_selected = Signal(object)
    review_requested = Signal()
    line_jump = Signal(object)
    fen_edited = Signal()
    move_goto = Signal(object)
    move_command = Signal(object, str, str)
    settings_changed = Signal(int, int, int)

    def __init__(self, manager: BoardManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(420)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self._manager = manager
        self._updating = False
        self._mode = "setup"
        self._selected_symbol = "hand"
        self._lines: list[dict] = []
        self._selected_index = 0
        self._line_signature: tuple = ()
        self._expanded_lines: set[int] = set()
        self._move_signature: tuple | None = None
        self._colors = palette("light")
        self._muted = self._colors["muted"]

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        self._stack_host = QVBoxLayout()
        root.addLayout(self._stack_host, stretch=1)

        self._setup_page = self._build_setup()
        self._lines_page = self._build_lines()
        self._stack_host.addWidget(self._setup_page, stretch=1)
        self._stack_host.addWidget(self._lines_page, stretch=1)
        self._lines_page.hide()

        bar = QHBoxLayout()
        new_btn = QPushButton("Ván mới")
        new_btn.clicked.connect(self.reset_requested.emit)
        save_btn = QPushButton("Lưu")
        save_btn.clicked.connect(self.save_requested.emit)
        review_btn = QPushButton("Phân tích")
        review_btn.clicked.connect(self._on_review)
        for button in (new_btn, save_btn, review_btn):
            button.setMinimumHeight(34)
            bar.addWidget(button)
        root.addLayout(bar)

    def is_setup(self) -> bool:
        return self._mode == "setup"

    def show_setup(self) -> None:
        self._mode = "setup"
        self._lines_page.hide()
        self._setup_page.show()
        self.sync_from_board()
        self._emit_piece()

    def show_lines(self) -> None:
        self._mode = "lines"
        self._setup_page.hide()
        self._lines_page.show()
        self._depth.setText("")

    def editor_mode(self) -> str:
        if self._selected_symbol == "erase":
            return "erase"
        if len(self._selected_symbol) == 1:
            return "place"
        return "hand"

    def selected_piece(self) -> Optional[chess.Piece]:
        if self.editor_mode() != "place":
            return None
        return chess.Piece.from_symbol(self._selected_symbol)

    def selected_line(self) -> Optional[dict]:
        if not self._lines:
            return None
        index = min(self._selected_index, len(self._lines) - 1)
        return self._lines[index]

    def headers(self) -> tuple[str, str, str]:
        return (
            self._event.text().strip() or "?",
            self._site.text().strip() or "?",
            self._date.text().strip() or "????.??.??",
        )

    def sync_from_board(self, include_fen: bool = True) -> None:
        self._updating = True
        fen = self._manager.get_fen()
        if include_fen:
            self._fen.setText(fen)
        parts = fen.split()
        turn = parts[1] if len(parts) > 1 else "w"
        castle = parts[2] if len(parts) > 2 else "-"
        self._turn.setCurrentIndex(0 if turn == "w" else 1)
        self._white_oo.setChecked("K" in castle)
        self._white_ooo.setChecked("Q" in castle)
        self._black_oo.setChecked("k" in castle)
        self._black_ooo.setChecked("q" in castle)
        self._updating = False

    def time_seconds(self) -> int:
        return int(self._time_box.currentData())

    def line_count(self) -> int:
        return int(self._lines_box.currentData())

    def thread_count(self) -> int:
        return int(self._threads_box.value())

    def set_engine_options(self, time_s: int, lines: int, threads: int) -> None:
        self._updating = True
        index = self._time_box.findData(time_s)
        if index >= 0:
            self._time_box.setCurrentIndex(index)
        line_index = self._lines_box.findData(lines)
        if line_index >= 0:
            self._lines_box.setCurrentIndex(line_index)
        self._threads_box.setValue(threads)
        self._updating = False

    def show_moves(self, rows: list[MoveListRow]) -> None:
        signature = tuple(self._row_signature(row) for row in rows)
        if signature == self._move_signature:
            return
        self._move_signature = signature
        while self._move_layout.count():
            item = self._move_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        if not rows:
            empty = QLabel("Chưa có nước đi.")
            empty.setProperty("role", "note")
            empty.setStyleSheet(f"color: {self._muted}; padding: 8px;")
            self._move_layout.addWidget(empty)
        for row in rows:
            self._move_layout.addWidget(self._make_move_row(row))
        self._move_layout.addStretch(1)

    def clear_lines(self) -> None:
        self._lines = []
        self._line_signature = ()
        self._clear_line_widgets()
        self._depth.setText("")

    def set_lines(self, lines: list[dict]) -> None:
        self._lines = list(lines)
        if not lines:
            self._depth.setText("")
            return
        depth = max(int(line.get("depth") or 0) for line in lines)
        self._depth.setText(f"depth {depth}")
        signature = tuple((line.get("san"), tuple(line.get("pv") or [])) for line in lines)
        if signature == self._line_signature:
            for index, line in enumerate(lines):
                item = self._line_layout.itemAt(index)
                row = item.widget() if item is not None else None
                if isinstance(row, _LineRow):
                    row.set_eval(str(line.get("eval", "0.00")))
            return
        self._expanded_lines = {
            index for index in self._expanded_lines if index < len(lines)
        }
        self._line_signature = signature
        self._clear_line_widgets()
        for index, line in enumerate(lines):
            row = _LineRow(line, expanded=index in self._expanded_lines)
            row.jumped.connect(self.line_jump.emit)
            row._toggle.clicked.connect(lambda _checked=False, i=index, widget=row: self._remember_expand(i, widget))
            self._line_layout.addWidget(row)

    def _remember_expand(self, index: int, row: _LineRow) -> None:
        if row.is_expanded():
            self._expanded_lines.add(index)
        else:
            self._expanded_lines.discard(index)

    def _emit_settings(self) -> None:
        if self._updating:
            return
        self.settings_changed.emit(self.time_seconds(), self.line_count(), self.thread_count())

    def _row_signature(self, row: MoveListRow) -> tuple:
        return (
            row.kind,
            row.indent,
            row.number,
            None if row.white is None else (row.white.key, row.white.text, row.white.current),
            None if row.black is None else (row.black.key, row.black.text, row.black.current),
            tuple((move.key, move.text, move.current) for move in row.moves),
        )

    def _make_move_row(self, row: MoveListRow) -> QWidget:
        host = QWidget()
        layout = QHBoxLayout(host)
        layout.setContentsMargins(8 + row.indent * 18, 3, 8, 3)
        layout.setSpacing(12)
        if row.kind == "pair":
            number = QLabel(row.number)
            number.setFixedWidth(32)
            number.setProperty("role", "movenum")
            number.setStyleSheet(f"color: {self._muted};")
            layout.addWidget(number)
            layout.addWidget(self._move_cell(row.white, column=True))
            layout.addWidget(self._move_cell(row.black, column=True))
            layout.addStretch(1)
            return host
        for move in row.moves:
            layout.addWidget(self._move_cell(move, column=False))
        layout.addStretch(1)
        return host

    def _move_cell(self, move: MoveView | None, column: bool) -> QWidget:
        wrap = QWidget()
        if column:
            wrap.setMinimumWidth(120)
        if move is None:
            return wrap
        layout = QHBoxLayout(wrap)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        button = QPushButton(move.text)
        button.setFlat(True)
        button.setMinimumHeight(28)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setProperty("role", "move")
        button.setProperty("current", move.current)
        button.setStyleSheet(self._move_style(move.current))
        button.clicked.connect(lambda _checked=False, key=move.key: self.move_goto.emit(key))
        button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        button.customContextMenuRequested.connect(
            lambda pos, key=move.key, source=button: self._move_menu(key, source.mapToGlobal(pos))
        )
        layout.addWidget(button)
        return wrap

    def _move_menu(self, key: int, global_pos) -> None:
        menu = QMenu(self)
        menu.addAction("Bình luận", lambda: self._edit_comment(key))
        menu.addAction("Xóa nước", lambda: self.move_command.emit(key, "delete", ""))
        menu.addAction("Đưa lên dòng chính", lambda: self.move_command.emit(key, "promote", ""))
        menu.exec(global_pos)

    def _edit_comment(self, key: int) -> None:
        text, ok = QInputDialog.getText(self, "Bình luận", "Ghi chú cho nước này:")
        if ok:
            self.move_command.emit(key, "comment", text)

    def _clear_line_widgets(self) -> None:
        while self._line_layout.count():
            item = self._line_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _build_setup(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        header = QHBoxLayout()
        back = QPushButton("←")
        back.setFixedSize(40, 34)
        back.setStyleSheet("padding: 0;")
        back.clicked.connect(self.home_requested.emit)
        title = QLabel("Dựng thế cờ")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        header.addWidget(back)
        header.addWidget(title)
        header.addStretch(1)
        layout.addLayout(header)

        tray = QFrame()
        tray_layout = QVBoxLayout(tray)
        tray_layout.setContentsMargins(8, 8, 8, 8)
        tray_layout.setSpacing(6)
        self._piece_group = QButtonGroup(self)
        self._piece_group.setExclusive(True)
        for symbols in (_PIECE_ORDER[:6], _PIECE_ORDER[6:]):
            row = QHBoxLayout()
            row.setSpacing(4)
            for symbol in symbols:
                button = _PieceButton(symbol)
                button.clicked.connect(lambda _checked=False, sym=symbol: self._choose_piece(sym))
                button.released_drag.connect(self.use_hand)
                self._piece_group.addButton(button)
                row.addWidget(button)
            row.addStretch(1)
            tray_layout.addLayout(row)
        tools = QHBoxLayout()
        tools.setSpacing(4)
        hand = _icon_button(_HAND_SVG, "Bàn tay: kéo quân có sẵn trên bàn", checkable=True)
        hand.symbol = "hand"
        hand.setChecked(True)
        hand.clicked.connect(lambda _checked=False: self._choose_piece("hand"))
        self._hand_button = hand
        self._piece_group.addButton(hand)
        tools.addWidget(hand)
        eraser = _icon_button(_ERASER_SVG, "Tẩy một ô", checkable=True)
        eraser.symbol = "erase"
        eraser.clicked.connect(lambda _checked=False: self._choose_piece("erase"))
        self._piece_group.addButton(eraser)
        tools.addWidget(eraser)
        tools.addStretch(1)
        tray_layout.addLayout(tools)
        layout.addWidget(tray)
        self._tray = tray
        self._setup_page_ref = page
        page.installEventFilter(self)
        tray.installEventFilter(self)

        controls = QHBoxLayout()
        self._turn = QComboBox()
        self._turn.addItem("Trắng đi", "w")
        self._turn.addItem("Đen đi", "b")
        self._turn.currentIndexChanged.connect(self._apply_turn)
        controls.addWidget(self._turn, stretch=1)
        flip = _icon_button(_FLIP_SVG, "Xoay bàn cờ")
        flip.clicked.connect(self.flip_requested.emit)
        start = _icon_button(_RESET_SVG, "Trở lại thế ban đầu")
        start.clicked.connect(self.reset_requested.emit)
        clear = _icon_button(_TRASH_SVG, "Xóa hết quân trên bàn")
        clear.clicked.connect(self.clear_requested.emit)
        for button in (flip, start, clear):
            controls.addWidget(button)
        layout.addLayout(controls)

        rights = QHBoxLayout()
        white_box = QVBoxLayout()
        white_box.addWidget(QLabel("Trắng"))
        self._white_oo = QCheckBox("O-O")
        self._white_ooo = QCheckBox("O-O-O")
        white_box.addWidget(self._white_oo)
        white_box.addWidget(self._white_ooo)
        black_box = QVBoxLayout()
        black_box.addWidget(QLabel("Đen"))
        self._black_oo = QCheckBox("O-O")
        self._black_ooo = QCheckBox("O-O-O")
        black_box.addWidget(self._black_oo)
        black_box.addWidget(self._black_ooo)
        rights.addLayout(white_box)
        rights.addLayout(black_box)
        layout.addLayout(rights)
        for box in (self._white_oo, self._white_ooo, self._black_oo, self._black_ooo):
            box.toggled.connect(self._apply_castling)

        self._fen = QLineEdit()
        self._fen.setPlaceholderText("FEN")
        self._fen.textChanged.connect(self._on_fen_edited)
        layout.addWidget(self._fen)

        self._event = QLineEdit()
        self._event.setPlaceholderText('[Event "?"]')
        self._site = QLineEdit()
        self._site.setPlaceholderText('[Site "?"]')
        self._date = QLineEdit()
        self._date.setPlaceholderText("[Date \"????.??.??\"]")
        for field in (self._event, self._site, self._date):
            layout.addWidget(field)

        load = QPushButton("Tải và phân tích")
        load.setMinimumHeight(40)
        load.setProperty("role", "primary")
        self._load_button = load
        load.setStyleSheet(primary_button_stylesheet("light"))
        load.clicked.connect(self._emit_load)
        layout.addWidget(load)
        layout.addStretch(1)
        for label in page.findChildren(QLabel):
            label.installEventFilter(self)
        return page

    def _build_lines(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header = QHBoxLayout()
        back = QPushButton("←")
        back.setFixedSize(40, 34)
        back.setStyleSheet("padding: 0;")
        back.clicked.connect(self.setup_requested.emit)
        title = QLabel("Phân tích")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        header.addWidget(back)
        header.addWidget(title)
        header.addStretch(1)
        layout.addLayout(header)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        self._time_box = QComboBox()
        for seconds in (1, 2, 3, 5, 10, 15, 20, 30):
            self._time_box.addItem(f"{seconds} giây", seconds)
        self._time_box.setCurrentIndex(self._time_box.findData(5))
        self._time_box.currentIndexChanged.connect(self._emit_settings)
        form.addRow("Thời gian tối đa", self._time_box)
        self._lines_box = QComboBox()
        for count in range(1, 6):
            self._lines_box.addItem(str(count), count)
        self._lines_box.setCurrentIndex(self._lines_box.findData(3))
        self._lines_box.currentIndexChanged.connect(self._emit_settings)
        form.addRow("Số hướng đi", self._lines_box)
        self._threads_box = QSpinBox()
        self._threads_box.setRange(1, max(1, os.cpu_count() or 1))
        self._threads_box.setValue(2)
        self._threads_box.valueChanged.connect(self._emit_settings)
        form.addRow("Số luồng", self._threads_box)
        layout.addLayout(form)

        meta = QHBoxLayout()
        self._depth = QLabel("")
        self._depth.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        meta.addStretch(1)
        meta.addWidget(self._depth)
        layout.addLayout(meta)

        line_host = QWidget()
        line_host.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)
        self._line_layout = QVBoxLayout(line_host)
        self._line_layout.setContentsMargins(0, 0, 0, 0)
        self._line_layout.setSpacing(4)
        layout.addWidget(line_host)

        move_scroll = QScrollArea()
        move_scroll.setWidgetResizable(True)
        move_scroll.setFrameShape(QFrame.Shape.NoFrame)
        move_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        move_scroll.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        move_host = QWidget()
        move_host.setMinimumWidth(0)
        self._move_scroll = move_scroll
        self._move_host = move_host
        self._move_layout = QVBoxLayout(move_host)
        self._move_layout.setContentsMargins(0, 8, 0, 8)
        self._move_layout.setSpacing(6)
        move_scroll.setWidget(move_host)
        layout.addWidget(move_scroll, stretch=1)
        self.show_moves([])
        self._add_nav(layout)
        return page

    def _add_nav(self, layout: QVBoxLayout) -> None:
        row = QHBoxLayout()
        tips = {
            "start": "Về nước đầu của ván đã lưu",
            "back": "Lùi một nước trong ván đã lưu",
            "forward": "Tiến một nước trong ván đã lưu",
            "end": "Tới nước cuối của ván đã lưu",
        }
        icons = {
            "start": _NAV_START_SVG,
            "back": _NAV_BACK_SVG,
            "forward": _NAV_FORWARD_SVG,
            "end": _NAV_END_SVG,
        }
        for action in ("start", "back", "forward", "end"):
            button = QPushButton()
            button.setProperty("svg", icons[action])
            button.setIcon(_svg_icon(icons[action], 22))
            button.setIconSize(QSize(22, 22))
            button.setMinimumHeight(42)
            button.setToolTip(tips[action])
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet(_ICON_BUTTON_STYLE)
            button.clicked.connect(lambda _checked=False, name=action: self.nav_requested.emit(name))
            row.addWidget(button)
        layout.addLayout(row)

    def _move_style(self, current: bool) -> str:
        colors = self._colors
        shared = (
            "text-align: left; padding: 4px 8px; border-radius: 6px; border: none; "
            f"color: {colors['text']};"
        )
        if current:
            return (
                f"QPushButton {{ {shared} background: {faded(colors['action'])}; font-weight: 600; }}"
            )
        return (
            f"QPushButton {{ {shared} background: transparent; }}"
            f"QPushButton:hover {{ background: {colors['elevated']}; }}"
        )

    def apply_ui_mode(self, mode: str) -> None:
        colors = palette(mode)
        self._colors = colors
        self._muted = colors["muted"]
        icon_style = icon_button_stylesheet(mode)
        stroke = colors["text"]
        sheet = f"background: {colors['bg']}; border: none;"
        self._move_scroll.setStyleSheet(f"QScrollArea {{ {sheet} }}")
        self._move_scroll.viewport().setStyleSheet(sheet)
        self._move_host.setStyleSheet(sheet)
        for button in self.findChildren(QPushButton):
            markup = button.property("svg")
            if isinstance(markup, str):
                button.setIcon(_svg_icon(markup.replace("#1F2937", stroke), button.iconSize().width() or 22))
                button.setStyleSheet(icon_style)
            elif button.property("role") == "piece":
                button.setStyleSheet(icon_style)
            elif button.property("role") == "move":
                button.setStyleSheet(self._move_style(bool(button.property("current"))))
        for label in self.findChildren(QLabel):
            role = label.property("role")
            if role == "movenum":
                label.setStyleSheet(f"color: {colors['muted']};")
            elif role == "note":
                label.setStyleSheet(f"color: {colors['muted']}; padding: 8px;")
            elif role == "line":
                label.setStyleSheet(f"color: {colors['text']}; background: transparent;")
        self._load_button.setStyleSheet(primary_button_stylesheet(mode))

    def use_hand(self) -> None:
        already = self._selected_symbol == "hand"
        self._selected_symbol = "hand"
        self._hand_button.setChecked(True)
        if not already:
            self._emit_piece()

    def _choose_piece(self, symbol: str) -> None:
        if symbol == self._selected_symbol:
            self.use_hand()
            return
        self._selected_symbol = symbol
        for button in self._piece_group.buttons():
            button.setChecked(getattr(button, "symbol", "") == symbol)
        self._emit_piece()

    def eventFilter(self, watched, event) -> bool:
        if (
            event.type() == QEvent.Type.MouseButtonPress
            and (
                watched in (self._setup_page_ref, self._tray)
                or isinstance(watched, QLabel)
            )
            and self._mode == "setup"
            and self._selected_symbol != "hand"
        ):
            self.use_hand()
        return super().eventFilter(watched, event)

    def _emit_piece(self) -> None:
        self.piece_selected.emit(self.selected_piece())

    def _on_fen_edited(self, text: str) -> None:
        if self._updating or self._mode != "setup":
            return
        raw = text.strip()
        if not raw:
            return
        try:
            board = chess.Board(raw)
        except ValueError:
            return
        if board.fen() == self._manager.get_fen():
            return
        self._manager.load_fen(board.fen())
        self.sync_from_board(include_fen=False)
        self.fen_edited.emit()

    def _emit_load(self) -> None:
        self.load_requested.emit(self._fen.text().strip())

    def _on_review(self) -> None:
        if self.is_setup():
            self._emit_load()
        else:
            self.review_requested.emit()

    def _apply_turn(self) -> None:
        if self._updating:
            return
        color = chess.WHITE if self._turn.currentData() == "w" else chess.BLACK
        self._manager.set_turn(color)
        self.sync_from_board()

    def _apply_castling(self) -> None:
        if self._updating:
            return
        self._manager.set_castling_rights(
            self._white_oo.isChecked(),
            self._white_ooo.isChecked(),
            self._black_oo.isChecked(),
            self._black_ooo.isChecked(),
        )
        self.sync_from_board()
