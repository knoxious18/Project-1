from __future__ import annotations

import time

import chess
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.chess.icons import back_icon, gear_icon
from src.chess.pieces import DEFAULT_PIECE_STYLE, svg_pixmap
from src.chess.themes import palette
from src.data import AppSettings, save_settings
from src.feature.offline_play.ai import DEFAULT_DIFFICULTY_LEVEL, DIFFICULTY_PRESETS
from src.feature.offline_play.ai.lines import position_is_analyzable
from src.feature.offline_play.ai.setup_dialog import BotSetup
from src.feature.offline_play.move_table import MoveTable
from src.feature.offline_play.player_bar import PlayerBar
from src.feature.offline_play.time_control import NO_CLOCK, TimeControl


class PgnDialog(QDialog):
    def __init__(self, initial_pgn: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nhập / Xuất PGN")
        self.resize(520, 380)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Dán PGN vào ô dưới để nhập, hoặc sao chép PGN hiện tại:"))

        self.editor = QPlainTextEdit()
        self.editor.setPlainText(initial_pgn)
        layout.addWidget(self.editor)

        btn_row = QHBoxLayout()
        copy_btn = QPushButton("Sao chép")
        copy_btn.setAutoDefault(False)
        copy_btn.clicked.connect(self._copy)
        load_btn = QPushButton("Nạp PGN này")
        load_btn.clicked.connect(self.accept)
        close_btn = QPushButton("Đóng")
        close_btn.clicked.connect(self.reject)

        btn_row.addWidget(copy_btn)
        btn_row.addStretch()
        btn_row.addWidget(load_btn)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _copy(self) -> None:
        QApplication.clipboard().setText(self.editor.toPlainText())


class PlaySession:
    def __init__(self, host) -> None:
        self._host = host
        self._human_color: chess.Color = chess.WHITE
        self._ai_difficulty: int = DEFAULT_DIFFICULTY_LEVEL
        self._request_id: int = 0
        self._allow_undo = True
        self._time = NO_CLOCK
        self._left_ms = {chess.WHITE: 0, chess.BLACK: 0}
        self._last_tick = 0.0
        self._timer = QTimer(host)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._tick)
        self._piece_style = DEFAULT_PIECE_STYLE
        self.bars = {color: PlayerBar(color) for color in (chess.WHITE, chess.BLACK)}

        self.widget = QWidget()
        side_panel = QVBoxLayout(self.widget)
        side_panel.setContentsMargins(0, 0, 0, 0)
        side_panel.setSpacing(10)

        header = QHBoxLayout()
        self._home_btn = self._icon_button("Về trang chủ", host.leave)
        self._title = QLabel()
        self._title.setProperty("role", "title")
        self._settings_btn = self._icon_button("Cài đặt giao diện", host.open_settings)
        header.addWidget(self._home_btn)
        header.addWidget(self._title, stretch=1)
        header.addWidget(self._settings_btn)
        side_panel.addLayout(header)

        self._status_label = QLabel()
        self._status_label.setWordWrap(True)
        self._status_label.setProperty("role", "status")
        side_panel.addWidget(self._status_label)

        self._moves = MoveTable()
        side_panel.addWidget(self._moves, stretch=1)

        actions_row = QHBoxLayout()
        new_btn = self._button("Ván mới", self.on_new_game)
        self._undo_btn = self._button("Đi lại", self.on_undo)
        flip_btn = self._button("Xoay bàn", host.flip_board)
        for button in (new_btn, self._undo_btn, flip_btn):
            actions_row.addWidget(button)
        side_panel.addLayout(actions_row)

        fen_row = QHBoxLayout()
        self._fen_input = QLineEdit()
        self._fen_input.setPlaceholderText("FEN")
        self._fen_input.setToolTip("Thế cờ hiện tại viết bằng FEN. Dán FEN khác vào rồi bấm Nạp.")
        fen_row.addWidget(self._fen_input, stretch=1)
        fen_row.addWidget(self._button("Nạp", self._on_load_fen))
        fen_row.addWidget(self._button("Chép", self._on_copy_fen))
        fen_row.addWidget(self._button("PGN", self._on_pgn_dialog))
        side_panel.addLayout(fen_row)

        self._review_btn = self._button("Phân tích ván này", self._on_review)
        self._review_btn.setProperty("role", "primary")
        self._review_btn.setMinimumHeight(48)
        side_panel.addWidget(self._review_btn)

    def _button(self, text: str, action) -> QPushButton:
        button = QPushButton(text)
        button.setMinimumHeight(36)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda: action())
        return button

    def _icon_button(self, tip: str, action) -> QPushButton:
        button = self._button("", action)
        button.setProperty("role", "icon")
        button.setToolTip(tip)
        button.setIconSize(QSize(22, 22))
        button.setFixedSize(38, 36)
        return button

    def apply_settings(self, settings: AppSettings) -> None:
        ink = palette(settings.ui_mode)["text"]
        self._home_btn.setIcon(QIcon(svg_pixmap(back_icon(ink), 22)))
        self._settings_btn.setIcon(QIcon(svg_pixmap(gear_icon(ink), 22)))
        self._piece_style = settings.piece_style
        for bar in self.bars.values():
            bar.set_piece_style(self._piece_style)
        self._show_captured()

    def refresh(self) -> None:
        manager = self._host.manager
        self._status_label.setText(manager.get_status().outcome_text)
        self._fen_input.setText(manager.get_fen())
        self._fen_input.setCursorPosition(0)
        self._moves.show_history(manager.get_move_history())
        self._review_btn.setEnabled(bool(manager.get_move_history()))
        self._show_captured()
        self._paint_clocks()
        self._host.board.update()

    def _show_captured(self) -> None:
        captured = self._host.manager.get_captured()
        lead = self._host.manager.get_material_lead()
        for color, bar in self.bars.items():
            taken = [piece for piece in captured if piece.color != color]
            bar.set_captured(taken, lead if color == chess.WHITE else -lead, self._piece_style)

    def _name_players(self, title: str, white: str, black: str) -> None:
        self._title.setText(title)
        self.bars[chess.WHITE].set_name(white)
        self.bars[chess.BLACK].set_name(black)

    def show_panel(self) -> None:
        self._host.board.set_editor(False)
        self._host.board_area.show_bars(True)
        self._host.side_stack.setCurrentWidget(self.widget)

    def start_human(self, time_control: TimeControl = NO_CLOCK) -> None:
        self.cancel_search()
        self._host.game_mode = "human"
        self._name_players("Hai người chơi", "Trắng", "Đen")
        self._host.manager.reset()
        self._prepare_rules(time_control, True)
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._host.board.set_flipped(False)
        self.show_panel()
        self._host.board.set_allowed_colors(None)
        self.refresh()
        self._host.stack.setCurrentIndex(1)
        self._host.home.show_home()

    def start_ai(self, choice: BotSetup) -> None:
        if not self.ensure_engine():
            return
        self.cancel_search()
        self._host.game_mode = "ai"
        self._human_color = choice.human_color
        self._ai_difficulty = choice.difficulty_level
        preset = DIFFICULTY_PRESETS[choice.difficulty_level]
        names = {self._human_color: "Bạn", not self._human_color: f"Bot {preset.elo}"}
        self._name_players(f"Chơi với bot · {preset.group}", names[chess.WHITE], names[chess.BLACK])
        self._host.manager.reset()
        self._prepare_rules(choice.time, choice.allow_undo)
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._host.board.set_flipped(self._human_color == chess.BLACK)
        self.show_panel()
        self._host.stack.setCurrentIndex(1)
        self._host.home.show_home()
        self._host.on_board_changed()

    def ensure_engine(self) -> bool:
        manager = self._host.engine.manager
        if manager.resolved_path().is_file():
            return True
        answer = QMessageBox.question(
            self._host,
            "Không tìm thấy Stockfish",
            f"Không tìm thấy tệp engine tại:\n{manager.resolved_path()}\n\n"
            "Bạn có muốn chọn lại tệp thực thi Stockfish (.exe) không?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        picked, _ = QFileDialog.getOpenFileName(
            self._host,
            "Chọn tệp thực thi Stockfish",
            "",
            "Executable (*.exe);;All Files (*)",
        )
        if not picked:
            return False
        self._host.settings.engine_path = picked
        manager.set_engine_path(picked)
        save_settings(self._host.settings)
        return manager.resolved_path().is_file()

    def cancel_search(self) -> None:
        self._request_id += 1
        self._host.engine.cancel_search()
        self._show_thinking(False)

    def stop_game(self) -> None:
        """Stops what a game leaves running in the background: the search and the clock."""
        self.cancel_search()
        self._timer.stop()

    def on_ai_board_changed(self) -> None:
        status = self._host.manager.get_status()
        if status.is_game_over:
            self._host.board.set_allowed_colors(set())
            return

        if self._host.manager.board.turn == self._human_color:
            self._host.board.set_allowed_colors({self._human_color})
        else:
            self._host.board.set_allowed_colors(set())
            self._request_ai_move()

    def on_thinking(self, is_thinking: bool) -> None:
        self._show_thinking(is_thinking and self._host.game_mode == "ai")

    def _show_thinking(self, shown: bool) -> None:
        self.bars[self._human_color].set_note("")
        self.bars[not self._human_color].set_note("đang nghĩ…" if shown else "")

    def on_move_ready(self, uci: str, request_id: int) -> None:
        if request_id != self._request_id or self._host.game_mode != "ai":
            return
        try:
            self._host.board.play_uci_move(uci, animate=True)
        except ValueError as exc:
            self._host.show_error(f"Nước đi từ AI không hợp lệ ({uci}): {exc}")
            self._host.board.set_allowed_colors({self._human_color})

    def on_error(self, message: str) -> None:
        self._show_thinking(False)
        if self._host.game_mode == "ai":
            self._host.board.set_allowed_colors({self._human_color})
        else:
            self._host.board.set_allowed_colors(None)
        self._host.show_error(message)

    def on_new_game(self) -> None:
        self.cancel_search()
        self._host.manager.reset()
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._reset_clock()
        if self._host.game_mode == "human":
            self._host.board.set_allowed_colors(None)
        self._host.on_board_changed()

    def on_undo(self) -> None:
        if not self._allow_undo or self._host.manager.timed_out:
            return
        plies = self._plies_to_undo()
        if plies == 0:
            return
        self.cancel_search()
        for _ in range(plies):
            self._host.manager.undo_move()
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._start_clock()
        self._host.on_board_changed()

    def _plies_to_undo(self) -> int:
        """Against the bot, counts back to the human's last move so it is their turn again."""
        history = self._host.manager.get_move_history()
        if self._host.game_mode != "ai":
            return min(1, len(history))
        human = "white" if self._human_color == chess.WHITE else "black"
        for count, record in enumerate(reversed(history), start=1):
            if record.color == human:
                return count
        return 0

    def _prepare_rules(self, time_control: TimeControl, allow_undo: bool) -> None:
        self._time = time_control
        self._allow_undo = allow_undo
        self._undo_btn.setVisible(allow_undo)
        self._reset_clock()

    def _reset_clock(self) -> None:
        self._timer.stop()
        full = self._time.minutes * 60 * 1000
        self._left_ms = {chess.WHITE: full, chess.BLACK: full}
        for bar in self.bars.values():
            bar.clock.setVisible(full > 0)
        self._paint_clocks()
        self._start_clock()

    def _start_clock(self) -> None:
        if self._time.minutes <= 0 or self._timer.isActive():
            return
        self._last_tick = time.monotonic()
        self._timer.start()

    def _spend_time(self, color: chess.Color) -> None:
        """Takes the time since the last look at the clock away from one player."""
        now = time.monotonic()
        self._left_ms[color] -= int((now - self._last_tick) * 1000)
        self._last_tick = now

    def on_move_made(self) -> None:
        """The player who just moved pays for their last moment and gets the increment."""
        if not self._timer.isActive():
            return
        mover = not self._host.manager.board.turn
        self._spend_time(mover)
        self._left_ms[mover] += self._time.increment * 1000

    def _tick(self) -> None:
        manager = self._host.manager
        if manager.get_status().is_game_over:
            self._timer.stop()
        else:
            turn = manager.board.turn
            self._spend_time(turn)
            if self._left_ms[turn] <= 0:
                self.stop_game()
                manager.declare_timeout(turn)
                self._host.on_board_changed()
        self._paint_clocks()

    def _paint_clocks(self) -> None:
        turn = self._host.manager.board.turn
        for color, bar in self.bars.items():
            running = self._timer.isActive() and color == turn
            bar.set_clock(self._format_ms(self._left_ms[color]), running)

    def _format_ms(self, millis: int) -> str:
        total = max(0, millis) // 1000
        return f"{total // 60}:{total % 60:02d}"

    def _request_ai_move(self) -> None:
        self._request_id += 1
        self._host.engine.request_move(
            fen=self._host.manager.get_fen(),
            difficulty_level=self._ai_difficulty,
            request_id=self._request_id,
        )

    def _on_load_fen(self) -> None:
        fen = self._fen_input.text()
        if self._host.game_mode == "ai":
            reason = position_is_analyzable(fen)
            if reason:
                self._host.show_error(reason)
                return
        try:
            self._host.manager.load_fen(fen)
        except ValueError as exc:
            self._host.show_error(str(exc))
            return
        self._continue_from_loaded_position()

    def _continue_from_loaded_position(self) -> None:
        self.cancel_search()
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._reset_clock()
        self._host.on_board_changed()

    def _on_copy_fen(self) -> None:
        QApplication.clipboard().setText(self._host.manager.get_fen())

    def _on_pgn_dialog(self) -> None:
        dialog = PgnDialog(self._host.manager.export_pgn(), parent=self._host)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                self._host.manager.load_pgn(dialog.editor.toPlainText())
            except ValueError as exc:
                self._host.show_error(str(exc))
                return
            self._continue_from_loaded_position()

    def _on_review(self) -> None:
        if not self._host.manager.get_status().is_game_over:
            answer = QMessageBox.question(
                self._host,
                "Ván chưa kết thúc",
                "Chuyển sang phân tích thì ván này dừng lại. Bạn có muốn tiếp tục không?",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._host.analysis.open_game(self._host.manager.export_pgn())
