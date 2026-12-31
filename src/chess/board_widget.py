"""Interactive 8x8 chess board widget rendered with PySide6 & SVG pieces."""

from __future__ import annotations

import math
from typing import Optional

import chess
from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.chess.board_manager import BoardManager
from src.chess.pieces import piece_pixmap
from src.chess.promotion_dialog import PromotionDialog
from src.chess.themes import (
    ANIMATION_SPEEDS,
    ARROW_COLOR,
    ARROW_PREVIEW_COLOR,
    BOARD_THEMES,
    CHECK_COLOR,
    LEGAL_COLOR,
    MARK_COLOR,
    MOVE_COLOR,
    BoardTheme,
)
from src.data.settings import AppSettings

PIECE_MIME = "application/x-realchess-piece"


class BoardWidget(QWidget):
    """Interactive 8x8 chess board supporting click-to-move and drag-and-drop."""

    board_changed = Signal()
    status_message = Signal(str)
    flipped = Signal()

    def __init__(self, manager: BoardManager, settings: Optional[AppSettings] = None, parent=None) -> None:
        super().__init__(parent)
        self._manager = manager
        self._flipped = False
        self._selected_square: Optional[int] = None
        self._legal_targets: set[int] = set()
        self._dragging_square: Optional[int] = None
        self._editor_erase = False
        self._hand_drag = False
        self._drag_pos: Optional[QPointF] = None
        self._highlighted_squares: set[int] = set()
        self._arrows: list[tuple[int, int]] = []
        self._right_drag_start: Optional[int] = None
        self._right_drag_current: Optional[int] = None
        self._allowed_colors: Optional[set[chess.Color]] = None
        self._editor = False
        self._editor_piece: Optional[chess.Piece] = None

        self._theme: BoardTheme = BOARD_THEMES["classic_green"]
        self._piece_style: str = ""
        self._anim_duration_ms: int = 120
        self._pictures: dict[str, QPixmap] = {}
        self._pictures_key: Optional[tuple] = None

        self._anim_from_sq: Optional[int] = None
        self._anim_to_sq: Optional[int] = None
        self._anim_piece_symbol: Optional[str] = None
        self._anim_progress: float = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_value)
        self._anim.finished.connect(self._on_anim_finished)

        self.apply_settings(settings or AppSettings())

        self.setMinimumSize(440, 440)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)

    def apply_settings(self, settings: AppSettings) -> None:
        """Applies board theme, piece style, and animation speed."""
        self._theme = BOARD_THEMES.get(settings.board_theme, BOARD_THEMES["classic_green"])
        _label, duration = ANIMATION_SPEEDS.get(settings.animation_speed, ANIMATION_SPEEDS["fast"])
        self._anim_duration_ms = duration
        self._piece_style = settings.piece_style
        self.update()

    def _prepare_pictures(self, sq: int) -> None:
        """Drawing SVG is slow, so each piece becomes one picture that is reused.

        They are only drawn again when the piece style, the square size, or the
        scale of the screen changes.
        """
        key = (self._piece_style, sq, self.devicePixelRatioF())
        if key == self._pictures_key:
            return
        self._pictures_key = key
        self._pictures = {symbol: piece_pixmap(symbol, *key) for symbol in "PNBRQKpnbrqk"}

    def _on_anim_value(self, value: float) -> None:
        self._anim_progress = float(value)
        self.update()

    def _on_anim_finished(self) -> None:
        self._anim_from_sq = None
        self._anim_to_sq = None
        self._anim_piece_symbol = None
        self._anim_progress = 1.0
        self.update()

    def start_move_animation(self, from_sq: int, to_sq: int, piece_symbol: str) -> None:
        """Animates a piece sliding from from_sq to to_sq if animation is enabled."""
        if self._anim_duration_ms <= 0:
            return
        self._anim.stop()
        self._anim_from_sq = from_sq
        self._anim_to_sq = to_sq
        self._anim_piece_symbol = piece_symbol
        self._anim_progress = 0.0
        self._anim.setDuration(self._anim_duration_ms)
        self._anim.start()

    def set_flipped(self, flipped: bool) -> None:
        self._flipped = flipped
        self.update()
        self.flipped.emit()

    def is_flipped(self) -> bool:
        return self._flipped

    def set_editor(self, enabled: bool, piece: Optional[chess.Piece] = None, erase: bool = False) -> None:
        self._editor = enabled
        self._editor_piece = piece
        self._editor_erase = erase
        self._hand_drag = False
        if enabled:
            self.clear_selection()
        self.update()

    def set_allowed_colors(self, colors: Optional[set[chess.Color]]) -> None:
        """Restricts which side(s) the user can move (None = any, set() = locked)."""
        self._allowed_colors = colors
        if colors is not None:
            self.clear_selection()

    def play_uci_move(self, uci: str, animate: bool = True) -> None:
        """Executes an external UCI move (e.g. from AI) and animates it."""
        move = chess.Move.from_uci(uci)
        self._manager.make_uci_move(uci)
        moved_piece = self._manager.get_piece_at(move.to_square)
        self.clear_selection()
        self.clear_annotations()
        if animate and moved_piece is not None:
            self.start_move_animation(move.from_square, move.to_square, moved_piece.symbol())
        self.board_changed.emit()

    def clear_selection(self) -> None:
        self._selected_square = None
        self._legal_targets.clear()
        self._dragging_square = None
        self._drag_pos = None
        self._hand_drag = False
        self.update()

    def clear_annotations(self) -> None:
        self._highlighted_squares.clear()
        self._arrows.clear()
        self._right_drag_start = None
        self._right_drag_current = None
        self.update()

    def _square_center(self, square: int, ox: float, oy: float, sq: float) -> QPointF:
        row, col = self._square_to_rc(square)
        return QPointF(ox + (col + 0.5) * sq, oy + (row + 0.5) * sq)

    def _draw_arrow(
        self,
        painter: QPainter,
        from_sq: int,
        to_sq: int,
        ox: float,
        oy: float,
        sq: float,
        color: QColor,
    ) -> None:
        df = chess.square_file(to_sq) - chess.square_file(from_sq)
        dr = chess.square_rank(to_sq) - chess.square_rank(from_sq)
        is_knight_move = (abs(df) == 2 and abs(dr) == 1) or (abs(df) == 1 and abs(dr) == 2)

        p1 = self._square_center(from_sq, ox, oy, sq)
        p2 = self._square_center(to_sq, ox, oy, sq)
        head_hw = sq * 0.22
        shaft_hw = sq * 0.085

        if is_knight_move:
            if abs(df) == 2:
                corner_sq = chess.square(chess.square_file(to_sq), chess.square_rank(from_sq))
            else:
                corner_sq = chess.square(chess.square_file(from_sq), chess.square_rank(to_sq))
            corner = self._square_center(corner_sq, ox, oy, sq)

            d1x, d1y = corner.x() - p1.x(), corner.y() - p1.y()
            d2x, d2y = p2.x() - corner.x(), p2.y() - corner.y()
            len1 = math.hypot(d1x, d1y)
            len2 = math.hypot(d2x, d2y)
            if len1 < 1e-3 or len2 < 1e-3:
                return

            u1x, u1y = d1x / len1, d1y / len1
            u2x, u2y = d2x / len2, d2y / len2
            n1x, n1y = -u1y, u1x
            n2x, n2y = -u2y, u2x

            start = QPointF(p1.x() + u1x * (sq * 0.18), p1.y() + u1y * (sq * 0.18))
            tip = QPointF(p2.x() - u2x * (sq * 0.08), p2.y() - u2y * (sq * 0.08))
            head_len = min(sq * 0.36, len2 * 0.55)
            neck = QPointF(tip.x() - u2x * head_len, tip.y() - u2y * head_len)

            poly = QPolygonF(
                [
                    QPointF(start.x() + n1x * shaft_hw, start.y() + n1y * shaft_hw),
                    QPointF(corner.x() + (n1x + n2x) * shaft_hw, corner.y() + (n1y + n2y) * shaft_hw),
                    QPointF(neck.x() + n2x * shaft_hw, neck.y() + n2y * shaft_hw),
                    QPointF(neck.x() + n2x * head_hw, neck.y() + n2y * head_hw),
                    tip,
                    QPointF(neck.x() - n2x * head_hw, neck.y() - n2y * head_hw),
                    QPointF(neck.x() - n2x * shaft_hw, neck.y() - n2y * shaft_hw),
                    QPointF(corner.x() - (n1x + n2x) * shaft_hw, corner.y() - (n1y + n2y) * shaft_hw),
                    QPointF(start.x() - n1x * shaft_hw, start.y() - n1y * shaft_hw),
                ]
            )
        else:
            dx = p2.x() - p1.x()
            dy = p2.y() - p1.y()
            dist = math.hypot(dx, dy)
            if dist < 1e-3:
                return

            ux, uy = dx / dist, dy / dist
            px, py = -uy, ux

            start = QPointF(p1.x() + ux * (sq * 0.18), p1.y() + uy * (sq * 0.18))
            tip = QPointF(p2.x() - ux * (sq * 0.08), p2.y() - uy * (sq * 0.08))
            usable_len = math.hypot(tip.x() - start.x(), tip.y() - start.y())
            if usable_len < 1e-3:
                return

            head_len = min(sq * 0.36, usable_len * 0.5)
            neck = QPointF(tip.x() - ux * head_len, tip.y() - uy * head_len)

            poly = QPolygonF(
                [
                    QPointF(start.x() + px * shaft_hw, start.y() + py * shaft_hw),
                    QPointF(neck.x() + px * shaft_hw, neck.y() + py * shaft_hw),
                    QPointF(neck.x() + px * head_hw, neck.y() + py * head_hw),
                    tip,
                    QPointF(neck.x() - px * head_hw, neck.y() - py * head_hw),
                    QPointF(neck.x() - px * shaft_hw, neck.y() - py * shaft_hw),
                    QPointF(start.x() - px * shaft_hw, start.y() - py * shaft_hw),
                ]
            )

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPolygon(poly)

    def _board_geometry(self) -> tuple[int, int, int]:
        """Returns (origin_x, origin_y, square_size) for centered square board.

        The square size is a whole number, so no thin line shows between squares.
        """
        sq = min(self.width(), self.height()) // 8
        ox = (self.width() - 8 * sq) // 2
        oy = (self.height() - 8 * sq) // 2
        return ox, oy, sq

    def _square_to_rc(self, square: int) -> tuple[int, int]:
        file_idx = chess.square_file(square)
        rank_idx = chess.square_rank(square)
        if self._flipped:
            row = rank_idx
            col = 7 - file_idx
        else:
            row = 7 - rank_idx
            col = file_idx
        return row, col

    def _pos_to_square(self, pos: QPointF) -> Optional[int]:
        ox, oy, sq = self._board_geometry()
        col = int((pos.x() - ox) // sq)
        row = int((pos.y() - oy) // sq)
        if not (0 <= col < 8 and 0 <= row < 8):
            return None
        if self._flipped:
            file_idx = 7 - col
            rank_idx = row
        else:
            file_idx = col
            rank_idx = 7 - row
        return chess.square(file_idx, rank_idx)

    def _square_rect(self, square: int) -> QRectF:
        ox, oy, sq = self._board_geometry()
        row, col = self._square_to_rc(square)
        return QRectF(ox + col * sq, oy + row * sq, sq, sq)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        ox, oy, sq = self._board_geometry()
        self._prepare_pictures(sq)

        corners = QPainterPath()
        corners.addRoundedRect(QRectF(ox, oy, 8 * sq, 8 * sq), 5, 5)
        painter.setClipPath(corners)
        self._draw_squares(painter)
        self._draw_coordinates(painter, sq)
        self._draw_legal_moves(painter, sq)
        self._draw_pieces(painter, ox, oy, sq)

        for from_sq, to_sq in self._arrows:
            self._draw_arrow(painter, from_sq, to_sq, ox, oy, sq, ARROW_COLOR)
        start, end = self._right_drag_start, self._right_drag_current
        if start is not None and end is not None and start != end:
            self._draw_arrow(painter, start, end, ox, oy, sq, ARROW_PREVIEW_COLOR)

    def _draw_squares(self, painter: QPainter) -> None:
        last_move = self._manager.get_last_move()
        yellow = {self._selected_square}
        if last_move is not None:
            yellow |= {last_move.from_square, last_move.to_square}
        check_square = self._manager.get_status().check_square

        for square in chess.SQUARES:
            rect = self._square_rect(square)
            is_light = (chess.square_file(square) + chess.square_rank(square)) % 2 == 1
            painter.fillRect(rect, self._theme.light_square if is_light else self._theme.dark_square)
            if square in yellow:
                painter.fillRect(rect, MOVE_COLOR)
            if square in self._highlighted_squares:
                painter.fillRect(rect, MARK_COLOR)
            if square == check_square:
                glow = QRadialGradient(rect.center(), rect.width() * 0.7)
                glow.setColorAt(0.25, CHECK_COLOR)
                glow.setColorAt(1.0, Qt.GlobalColor.transparent)
                painter.fillRect(rect, glow)

    def _draw_coordinates(self, painter: QPainter, sq: float) -> None:
        """Writes ranks down the left edge and files along the bottom, inside the squares."""
        font = QFont("Segoe UI")
        font.setPixelSize(max(10, int(sq * 0.2)))
        font.setWeight(QFont.Weight.Bold)
        painter.setFont(font)
        for square in chess.SQUARES:
            row, col = self._square_to_rc(square)
            if col != 0 and row != 7:
                continue
            on_light = (row + col) % 2 == 0
            painter.setPen(self._theme.dark_square if on_light else self._theme.light_square)
            rect = self._square_rect(square).adjusted(4, 1, -4, -1)
            if col == 0:
                top_left = Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
                painter.drawText(rect, top_left, str(chess.square_rank(square) + 1))
            if row == 7:
                bottom_right = Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight
                painter.drawText(rect, bottom_right, chess.FILE_NAMES[chess.square_file(square)])

    def _draw_legal_moves(self, painter: QPainter, sq: float) -> None:
        """Marks an empty target with a dot, and a piece that can be taken with a ring."""
        for target in self._legal_targets:
            rect = self._square_rect(target)
            if self._manager.get_piece_at(target) is None:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(LEGAL_COLOR)
                painter.drawEllipse(rect.center(), sq * 0.17, sq * 0.17)
            else:
                width = sq * 0.09
                painter.setPen(QPen(LEGAL_COLOR, width))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(rect.adjusted(width / 2, width / 2, -width / 2, -width / 2))
        if self._drag_pos is not None:
            under_mouse = self._pos_to_square(self._drag_pos)
            if under_mouse is not None:
                edge = sq * 0.05
                painter.setPen(QPen(QColor(255, 255, 255, 200), edge))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(self._square_rect(under_mouse).adjusted(edge / 2, edge / 2, -edge / 2, -edge / 2))

    def _draw_pieces(self, painter: QPainter, ox: float, oy: float, sq: float) -> None:
        for square, piece in self._manager.get_board_map().items():
            if square not in (self._dragging_square, self._anim_to_sq):
                painter.drawPixmap(self._square_rect(square).topLeft(), self._pictures[piece.symbol()])

        if self._anim_from_sq is not None and self._anim_to_sq is not None and self._anim_piece_symbol:
            start = self._square_center(self._anim_from_sq, ox, oy, sq)
            end = self._square_center(self._anim_to_sq, ox, oy, sq)
            center = start + (end - start) * self._anim_progress
            self._draw_piece_at(painter, self._anim_piece_symbol, center, sq)

        if self._dragging_square is not None and self._drag_pos is not None:
            piece = self._manager.get_piece_at(self._dragging_square)
            if piece is not None:
                painter.setClipping(False)
                self._draw_piece_at(painter, piece.symbol(), self._drag_pos, sq)

    def _draw_piece_at(self, painter: QPainter, symbol: str, center: QPointF, sq: int) -> None:
        painter.drawPixmap(center - QPointF(sq / 2, sq / 2), self._pictures[symbol])

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._editor and event.mimeData().hasFormat(PIECE_MIME):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragEnterEvent) -> None:
        self.dragEnterEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if not self._editor or not event.mimeData().hasFormat(PIECE_MIME):
            event.ignore()
            return
        square = self._pos_to_square(event.position())
        symbol = bytes(event.mimeData().data(PIECE_MIME)).decode("ascii")
        if square is None or not symbol:
            event.ignore()
            return
        piece = chess.Piece.from_symbol(symbol)
        self._manager.place_piece(square, piece)
        self.board_changed.emit()
        event.acceptProposedAction()

    def _editor_click(self, pos: QPointF, erase: bool) -> None:
        square = self._pos_to_square(pos)
        if square is None:
            return
        piece = None if erase else self._editor_piece
        existing = self._manager.get_piece_at(square)
        if piece is None or existing == piece:
            self._manager.clear_square(square)
        else:
            self._manager.place_piece(square, piece)
        self.board_changed.emit()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._editor:
            if event.button() == Qt.MouseButton.RightButton:
                self._editor_click(event.position(), erase=True)
                return
            if event.button() != Qt.MouseButton.LeftButton:
                return
            if self._editor_erase or self._editor_piece is not None:
                self._editor_click(event.position(), erase=self._editor_erase)
                return
            square = self._pos_to_square(event.position())
            piece = self._manager.get_piece_at(square) if square is not None else None
            if square is None or piece is None:
                return
            self._dragging_square = square
            self._drag_pos = event.position()
            self._hand_drag = True
            self.update()
            return

        if event.button() == Qt.MouseButton.RightButton:
            if self._dragging_square is not None:
                self.clear_selection()
                return
            sq = self._pos_to_square(event.position())
            self._right_drag_start = sq
            self._right_drag_current = sq
            return

        if event.button() != Qt.MouseButton.LeftButton:
            return

        if self._highlighted_squares or self._arrows:
            self.clear_annotations()

        sq = self._pos_to_square(event.position())
        if sq is None:
            self.clear_selection()
            return

        # Click on a legal destination of currently selected piece
        if self._selected_square is not None and sq in self._legal_targets:
            self._attempt_move(self._selected_square, sq)
            return

        piece = self._manager.get_piece_at(sq)
        status = self._manager.get_status()
        color_allowed = self._allowed_colors is None or (
            piece is not None and piece.color in self._allowed_colors
        )
        is_turn_piece = (
            piece is not None
            and color_allowed
            and not status.is_game_over
            and (
                (piece.color == chess.WHITE and status.turn == "white")
                or (piece.color == chess.BLACK and status.turn == "black")
            )
        )

        if is_turn_piece:
            self._selected_square = sq
            self._legal_targets = {m.to_square for m in self._manager.get_legal_moves_from(sq)}
            self._dragging_square = sq
            self._drag_pos = event.position()
            self.update()
        else:
            self.clear_selection()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._editor:
            if self._hand_drag and self._dragging_square is not None:
                self._drag_pos = event.position()
                self.update()
            return
        if self._right_drag_start is not None:
            self._right_drag_current = self._pos_to_square(event.position())
            self.update()
        if self._dragging_square is not None:
            self._drag_pos = event.position()
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._editor:
            if not self._hand_drag or event.button() != Qt.MouseButton.LeftButton:
                return
            from_sq = self._dragging_square
            to_sq = self._pos_to_square(event.position())
            piece = self._manager.get_piece_at(from_sq) if from_sq is not None else None
            self._hand_drag = False
            self._dragging_square = None
            self._drag_pos = None
            if piece is not None and to_sq is not None and to_sq != from_sq:
                self._manager.clear_square(from_sq)
                self._manager.place_piece(to_sq, piece)
                self.board_changed.emit()
            else:
                self.update()
            return
        if event.button() == Qt.MouseButton.RightButton and self._right_drag_start is not None:
            start_sq = self._right_drag_start
            end_sq = self._pos_to_square(event.position())
            self._right_drag_start = None
            self._right_drag_current = None

            if end_sq is not None:
                if end_sq == start_sq:
                    if start_sq in self._highlighted_squares:
                        self._highlighted_squares.remove(start_sq)
                    else:
                        self._highlighted_squares.add(start_sq)
                else:
                    arrow = (start_sq, end_sq)
                    if arrow in self._arrows:
                        self._arrows.remove(arrow)
                    else:
                        self._arrows.append(arrow)
            self.update()
            return

        if event.button() != Qt.MouseButton.LeftButton or self._dragging_square is None:
            return
        from_sq = self._dragging_square
        to_sq = self._pos_to_square(event.position())
        self._dragging_square = None
        self._drag_pos = None

        if to_sq is not None and to_sq != from_sq and to_sq in self._legal_targets:
            self._attempt_move(from_sq, to_sq, animate=False)
        else:
            self.update()

    def _attempt_move(self, from_sq: int, to_sq: int, animate: bool = True) -> None:
        promotion: Optional[int] = None
        if self._manager.is_promotion_move(from_sq, to_sq):
            dialog = self._promotion_dialog(to_sq)
            if dialog.exec() != PromotionDialog.DialogCode.Accepted:
                self.clear_selection()
                return
            promotion = dialog.selected_piece

        try:
            self._manager.make_move(from_sq, to_sq, promotion=promotion)
        except ValueError as exc:
            self.status_message.emit(str(exc))
            self.clear_selection()
            return

        moved_piece = self._manager.get_piece_at(to_sq)
        self.clear_selection()
        if animate and moved_piece is not None:
            self.start_move_animation(from_sq, to_sq, moved_piece.symbol())
        self.board_changed.emit()

    def _promotion_dialog(self, square: int) -> PromotionDialog:
        """Opens over the promotion square, and grows into the board from there."""
        rect = self._square_rect(square).toRect()
        dialog = PromotionDialog(self._manager.board.turn, self._piece_style, rect.width(), parent=self)
        dialog.adjustSize()
        corner = rect.topLeft() - QPoint(4, 4)
        if rect.center().y() > self.height() / 2:
            corner.setY(rect.bottom() + 5 - dialog.height())
        dialog.move(self.mapToGlobal(corner))
        return dialog
