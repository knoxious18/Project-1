from __future__ import annotations

import html
from typing import Optional

import chess
from PySide6.QtCore import QByteArray, QMimeData, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QDrag, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.core import BoardManager
from src.ui.board_widget import PIECE_MIME
from src.ui.themes import build_piece_svg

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

_ICON_BUTTON_STYLE = (
    "QPushButton { background: #F3F4F6; border: 1px solid #D1D5DB; border-radius: 8px; }"
    "QPushButton:hover { border-color: #5B8C3A; }"
    "QPushButton:checked { border: 2px solid #5B8C3A; background: #D9EFC4; }"
)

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
    dragged = Signal(str)

    def __init__(self, symbol: str) -> None:
        super().__init__()
        self.symbol = symbol
        self._press: Optional[QPoint] = None
        self.setCheckable(True)
        self.setFixedSize(44, 44)
        self.setIcon(_piece_icon(symbol))
        self.setIconSize(QSize(32, 32))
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
        self.dragged.emit(self.symbol)
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(PIECE_MIME, QByteArray(self.symbol.encode("ascii")))
        drag.setMimeData(mime)
        drag.setPixmap(self.icon().pixmap(36, 36))
        drag.setHotSpot(QPoint(18, 18))
        drag.exec(Qt.DropAction.CopyAction)


class _LineRow(QFrame):
    jumped = Signal(list)

    def __init__(self, line: dict) -> None:
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(8)
        badge = QLabel(str(line.get("eval", "0.00")))
        self.badge = badge
        badge.setFixedWidth(58)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            "background: #F8FAFC; color: #111827; border: 1px solid #D1D5DB; "
            "border-radius: 6px; font-weight: 700; padding: 4px;"
        )
        moves = QLabel(_pv_html(line))
        moves.setWordWrap(True)
        moves.setTextFormat(Qt.TextFormat.RichText)
        moves.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        moves.setOpenExternalLinks(False)
        moves.linkActivated.connect(self._on_link)
        self._pv = list(line.get("pv") or [])
        layout.addWidget(badge)
        layout.addWidget(moves, stretch=1)

    def _on_link(self, href: str) -> None:
        count = int(href)
        self.jumped.emit(self._pv[:count])


def _pv_html(line: dict) -> str:
    parts: list[str] = []
    ply = 0
    for san_bit in str(line.get("san") or "").split():
        if san_bit[:1].isdigit():
            parts.append(html.escape(san_bit))
            continue
        ply += 1
        parts.append(f'<a href="{ply}" style="color:#2563EB; text-decoration:none;">{html.escape(san_bit)}</a>')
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

    def __init__(self, manager: BoardManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._manager = manager
        self._updating = False
        self._mode = "setup"
        self._selected_symbol = "P"
        self._lines: list[dict] = []
        self._selected_index = 0
        self._line_signature: tuple = ()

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
        self._refresh_selection_label()

    def show_lines(self) -> None:
        self._mode = "lines"
        self._setup_page.hide()
        self._lines_page.show()
        self._status.setText("Đang phân tích... Đi quân trên bàn, hoặc bấm một nước trong hướng đi.")
        self._depth.setText("")

    def selected_piece(self) -> Optional[chess.Piece]:
        if self._selected_symbol == "":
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

    def sync_from_board(self) -> None:
        self._updating = True
        fen = self._manager.get_fen()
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

    def set_played(self, text: str) -> None:
        self._played.setText(text or "Chưa có nước đi.")

    def clear_lines(self) -> None:
        self._lines = []
        self._line_signature = ()
        self._clear_line_widgets()
        self._status.setText("Đang phân tích...")
        self._depth.setText("")

    def set_lines(self, lines: list[dict]) -> None:
        self._lines = list(lines)
        if not lines:
            self._status.setText("Không có nước đi hợp lệ.")
            return
        depth = max(int(line.get("depth") or 0) for line in lines)
        self._depth.setText(f"depth={depth} | Stockfish")
        self._status.setText("Bấm một nước trong hướng đi để nhảy tới thế đó. Đi quân trên bàn để phân tích tiếp.")
        signature = tuple((line.get("san"), tuple(line.get("pv") or [])) for line in lines)
        if signature == self._line_signature:
            for index, line in enumerate(lines):
                item = self._line_layout.itemAt(index)
                row = item.widget() if item is not None else None
                if isinstance(row, _LineRow):
                    row.badge.setText(str(line.get("eval", "0.00")))
            return
        self._line_signature = signature
        if self._selected_index >= len(lines):
            self._selected_index = 0
        self._clear_line_widgets()
        for index, line in enumerate(lines):
            row = _LineRow(line)
            row.jumped.connect(self.line_jump.emit)
            if index == self._selected_index:
                row.setStyleSheet("QFrame { background: rgba(91, 140, 58, 0.12); border-radius: 8px; }")
            self._line_layout.addWidget(row)
        self._line_layout.addStretch(1)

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
        back.setFixedWidth(40)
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
                button.setChecked(symbol == "P")
                button.clicked.connect(lambda _checked=False, sym=symbol: self._choose_piece(sym))
                button.dragged.connect(self._choose_piece)
                self._piece_group.addButton(button)
                row.addWidget(button)
            row.addStretch(1)
            tray_layout.addLayout(row)
        eraser = _icon_button(_ERASER_SVG, "Tẩy quân đang chọn trên bàn", checkable=True)
        eraser.clicked.connect(lambda _checked=False: self._choose_piece(""))
        self._piece_group.addButton(eraser)
        self._eraser = eraser
        tray_layout.addWidget(eraser, alignment=Qt.AlignmentFlag.AlignLeft)
        self._selection_label = QLabel()
        self._selection_label.setStyleSheet("font-weight: 700; padding: 2px 4px;")
        tray_layout.addWidget(self._selection_label)
        self._refresh_selection_label()
        layout.addWidget(tray)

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
        load.setStyleSheet(
            "QPushButton { background: #5B8C3A; color: white; font-weight: 700; "
            "border: none; border-radius: 6px; }"
            "QPushButton:hover { background: #6EA348; }"
        )
        load.clicked.connect(self._emit_load)
        layout.addWidget(load)
        layout.addStretch(1)
        self._add_nav(layout)
        return page

    def _build_lines(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header = QHBoxLayout()
        back = QPushButton("←")
        back.setFixedWidth(40)
        back.clicked.connect(self.setup_requested.emit)
        title = QLabel("Phân tích")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        header.addWidget(back)
        header.addWidget(title)
        header.addStretch(1)
        layout.addLayout(header)

        tabs = QTabWidget()
        analysis_tab = QWidget()
        analysis_layout = QVBoxLayout(analysis_tab)
        analysis_layout.setContentsMargins(0, 8, 0, 0)
        meta = QHBoxLayout()
        self._status = QLabel("Đang phân tích...")
        self._depth = QLabel("")
        self._depth.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        meta.addWidget(self._status)
        meta.addWidget(self._depth)
        analysis_layout.addLayout(meta)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        host = QWidget()
        self._line_layout = QVBoxLayout(host)
        self._line_layout.setContentsMargins(0, 0, 0, 0)
        self._line_layout.setSpacing(6)
        scroll.setWidget(host)
        analysis_layout.addWidget(scroll, stretch=1)
        tabs.addTab(analysis_tab, "Phân tích")

        later = QLabel("Phần này sẽ làm ở mốc sau.")
        later.setAlignment(Qt.AlignmentFlag.AlignCenter)
        later.setWordWrap(True)
        games = QWidget()
        games_layout = QVBoxLayout(games)
        games_layout.addWidget(later)
        tabs.addTab(games, "Ván đấu")
        explore = QWidget()
        explore_layout = QVBoxLayout(explore)
        explore_layout.addWidget(QLabel("Phần này sẽ làm ở mốc sau."))
        tabs.addTab(explore, "Khai cuộc")
        layout.addWidget(tabs, stretch=1)

        names = QLabel("White — Black")
        names.setStyleSheet("font-weight: 700;")
        layout.addWidget(names)
        layout.addWidget(QLabel("Nước đã đi"))
        self._played = QLabel("Chưa có nước đi.")
        self._played.setWordWrap(True)
        self._played.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._played.setStyleSheet("font-family: Consolas, monospace; padding: 6px;")
        layout.addWidget(self._played)
        self._add_nav(layout)
        return page

    def _add_nav(self, layout: QVBoxLayout) -> None:
        row = QHBoxLayout()
        for label, action in (("⏮", "start"), ("◀", "back"), ("▶", "forward"), ("⏭", "end")):
            button = QPushButton(label)
            button.setMinimumHeight(36)
            button.clicked.connect(lambda _checked=False, name=action: self.nav_requested.emit(name))
            row.addWidget(button)
        layout.addLayout(row)

    def _choose_piece(self, symbol: str) -> None:
        self._selected_symbol = symbol
        for button in self._piece_group.buttons():
            button.setChecked(getattr(button, "symbol", "") == symbol)
        self._refresh_selection_label()
        self._emit_piece()

    def _refresh_selection_label(self) -> None:
        self._selection_label.setText(f"Đang chọn: {_PIECE_NAMES.get(self._selected_symbol, '')}")

    def _emit_piece(self) -> None:
        self.piece_selected.emit(self.selected_piece())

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
