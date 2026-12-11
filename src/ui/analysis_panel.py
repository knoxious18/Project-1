from __future__ import annotations

from typing import Optional

import chess
from PySide6.QtCore import QByteArray, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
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
from src.ui.themes import build_piece_svg

_PIECE_ORDER = ("P", "N", "B", "R", "Q", "K", "p", "n", "b", "r", "q", "k")


def _piece_icon(symbol: str, size: int = 40) -> QIcon:
    renderer = QSvgRenderer(QByteArray(build_piece_svg(symbol, "classic")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


class _LineButton(QPushButton):
    def __init__(self) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setMinimumHeight(52)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            "QPushButton { text-align: left; padding: 8px 10px; font-family: Consolas, monospace; }"
            "QPushButton:checked { border-color: #5B8C3A; background: rgba(91, 140, 58, 0.15); }"
        )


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

    def __init__(self, manager: BoardManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._manager = manager
        self._updating = False
        self._selected_symbol = "P"
        self._lines: list[dict] = []
        self._selected_index = 0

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
        return self._setup_page.isVisible()

    def show_setup(self) -> None:
        self._lines_page.hide()
        self._setup_page.show()
        self.sync_from_board()
        self._emit_piece()

    def show_lines(self) -> None:
        self._setup_page.hide()
        self._lines_page.show()
        self._status.setText("Đang phân tích...")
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

    def set_lines(self, lines: list[dict]) -> None:
        self._lines = list(lines)
        if self._selected_index >= len(self._lines):
            self._selected_index = 0
        while self._line_layout.count():
            item = self._line_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        if not lines:
            self._status.setText("Chưa có nước đi.")
            return
        depth = max(int(line.get("depth") or 0) for line in lines)
        self._depth.setText(f"depth={depth} | Stockfish")
        self._status.setText("Các hướng đi")
        for index, line in enumerate(lines):
            button = _LineButton()
            button.setText(f"{line.get('eval', '0.00')}    {line.get('san', '')}")
            button.setChecked(index == self._selected_index)
            button.clicked.connect(lambda _checked=False, i=index: self._select_line(i))
            self._line_layout.addWidget(button)
        self._line_layout.addStretch(1)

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
                button = QPushButton()
                button.setCheckable(True)
                button.setFixedSize(44, 44)
                button.setIcon(_piece_icon(symbol))
                button.setIconSize(QSize(32, 32))
                button.setChecked(symbol == "P")
                button.clicked.connect(lambda _checked=False, sym=symbol: self._choose_piece(sym))
                self._piece_group.addButton(button)
                row.addWidget(button)
            row.addStretch(1)
            tray_layout.addLayout(row)
        eraser = QPushButton("Xóa quân")
        eraser.setCheckable(True)
        eraser.clicked.connect(lambda _checked=False: self._choose_piece(""))
        self._piece_group.addButton(eraser)
        tray_layout.addWidget(eraser)
        layout.addWidget(tray)

        controls = QHBoxLayout()
        self._turn = QComboBox()
        self._turn.addItem("Trắng đi", "w")
        self._turn.addItem("Đen đi", "b")
        self._turn.currentIndexChanged.connect(self._apply_turn)
        controls.addWidget(self._turn, stretch=1)
        flip = QPushButton("Xoay")
        flip.clicked.connect(self.flip_requested.emit)
        start = QPushButton("Ban đầu")
        start.clicked.connect(self.reset_requested.emit)
        clear = QPushButton("Xóa bàn")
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
        self._emit_piece()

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
