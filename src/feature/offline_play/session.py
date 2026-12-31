from __future__ import annotations

import time

import chess
from PySide6.QtCore import QTimer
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

from src.chess.themes import palette
from src.data import save_settings
from src.feature.offline_play.ai import DEFAULT_DIFFICULTY_LEVEL, DIFFICULTY_PRESETS
from src.feature.offline_play.ai.lines import position_is_analyzable
from src.feature.offline_play.ai.setup_dialog import BotSetup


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
        self._minutes = 0
        self._white_ms = 0
        self._black_ms = 0
        self._last_tick = 0.0
        self._timer = QTimer(host)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._tick)

        self.widget = QWidget()
        side_panel = QVBoxLayout(self.widget)
        side_panel.setSpacing(10)

        clock_row = QHBoxLayout()
        self._white_clock = QLabel("—")
        self._black_clock = QLabel("—")
        for label in (self._white_clock, self._black_clock):
            label.setStyleSheet(self._clock_style(False))
            clock_row.addWidget(label)
        self._clock_host = QWidget()
        self._clock_host.setLayout(clock_row)
        self._clock_host.hide()
        side_panel.addWidget(self._clock_host)

        self._status_label = QLabel()
        self._status_label.setWordWrap(True)
        self._status_label.setStyleSheet(self._status_style())
        side_panel.addWidget(self._status_label)

        self._ai_indicator_label = QLabel()
        self._ai_indicator_label.setStyleSheet(self._thinking_style())
        self._ai_indicator_label.hide()
        side_panel.addWidget(self._ai_indicator_label)

        actions_row = QHBoxLayout()
        home_btn = QPushButton("← Trang chủ")
        home_btn.clicked.connect(host.leave)
        new_btn = QPushButton("Ván mới")
        new_btn.clicked.connect(self.on_new_game)
        self._undo_btn = QPushButton("Đi lại")
        self._undo_btn.clicked.connect(self.on_undo)
        flip_btn = QPushButton("Xoay bàn cờ")
        flip_btn.clicked.connect(host.flip_board)
        settings_btn = QPushButton("⚙")
        settings_btn.setToolTip("Cài đặt giao diện")
        settings_btn.setFixedWidth(40)
        settings_btn.setStyleSheet("font-size: 16px; padding: 0;")
        settings_btn.clicked.connect(host.open_settings)
        for btn in (home_btn, new_btn, self._undo_btn, flip_btn, settings_btn):
            btn.setMinimumHeight(34)
            actions_row.addWidget(btn)
        side_panel.addLayout(actions_row)

        side_panel.addWidget(QLabel("Lịch sử nước đi:"))
        self._moves_view = QPlainTextEdit()
        self._moves_view.setReadOnly(True)
        self._moves_view.setStyleSheet("font-family: Consolas, monospace; font-size: 13px;")
        side_panel.addWidget(self._moves_view, stretch=1)

        side_panel.addWidget(QLabel("FEN:"))
        fen_row = QHBoxLayout()
        self._fen_input = QLineEdit()
        load_fen_btn = QPushButton("Nạp FEN")
        load_fen_btn.clicked.connect(self._on_load_fen)
        copy_fen_btn = QPushButton("Copy")
        copy_fen_btn.clicked.connect(self._on_copy_fen)
        fen_row.addWidget(self._fen_input, stretch=1)
        fen_row.addWidget(load_fen_btn)
        fen_row.addWidget(copy_fen_btn)
        side_panel.addLayout(fen_row)

        pgn_btn = QPushButton("Nhập / Xuất PGN...")
        pgn_btn.setMinimumHeight(34)
        pgn_btn.clicked.connect(self._on_pgn_dialog)
        side_panel.addWidget(pgn_btn)

        self._review_btn = QPushButton("Phân tích ván này")
        self._review_btn.setMinimumHeight(34)
        self._review_btn.clicked.connect(self._on_review)
        side_panel.addWidget(self._review_btn)

    def apply_ui_mode(self, mode: str) -> None:
        self._status_label.setStyleSheet(self._status_style())
        self._ai_indicator_label.setStyleSheet(self._thinking_style())
        self._paint_clocks()

    def refresh(self) -> None:
        status = self._host.manager.get_status()
        self._status_label.setText(status.outcome_text)
        self._fen_input.setText(self._host.manager.get_fen())
        self._moves_view.setPlainText(self._format_moves())
        self._review_btn.setEnabled(bool(self._host.manager.get_move_history()))
        self._host.board.update()

    def show_panel(self) -> None:
        self._host.board.set_editor(False)
        self._host.side_stack.setCurrentWidget(self.widget)

    def start_human(self) -> None:
        self.cancel_search()
        self._host.game_mode = "human"
        self._ai_indicator_label.hide()
        self._prepare_rules(0, True)
        self._host.manager.reset()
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
        self._prepare_rules(choice.minutes, choice.allow_undo)

        self._host.manager.reset()
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._host.board.set_flipped(self._human_color == chess.BLACK)
        self._reset_clock()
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
        self._ai_indicator_label.hide()

    def stop_game(self) -> None:
        """Stops what a game leaves running in the background: the search and the clock."""
        self.cancel_search()
        self._timer.stop()

    def on_ai_board_changed(self) -> None:
        status = self._host.manager.get_status()
        if status.is_game_over:
            self._host.board.set_allowed_colors(set())
            self._ai_indicator_label.hide()
            return

        if self._host.manager.board.turn == self._human_color:
            self._host.board.set_allowed_colors({self._human_color})
            self._ai_indicator_label.hide()
        else:
            self._host.board.set_allowed_colors(set())
            self._request_ai_move()

    def on_thinking(self, is_thinking: bool) -> None:
        if self._host.game_mode != "ai":
            self._ai_indicator_label.hide()
            return
        if is_thinking:
            preset = DIFFICULTY_PRESETS.get(self._ai_difficulty)
            self._ai_indicator_label.setText(str(preset.elo) if preset else "")
            self._ai_indicator_label.show()
        else:
            self._ai_indicator_label.hide()

    def on_move_ready(self, uci: str, request_id: int) -> None:
        if request_id != self._request_id or self._host.game_mode != "ai":
            return
        try:
            self._host.board.play_uci_move(uci, animate=True)
        except ValueError as exc:
            self._host.show_error(f"Nước đi từ AI không hợp lệ ({uci}): {exc}")
            self._host.board.set_allowed_colors({self._human_color})

    def on_error(self, message: str) -> None:
        self._ai_indicator_label.hide()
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

    def _prepare_rules(self, minutes: int, allow_undo: bool) -> None:
        self._minutes = minutes
        self._allow_undo = allow_undo
        self._undo_btn.setVisible(allow_undo)
        self._reset_clock()

    def _reset_clock(self) -> None:
        self._timer.stop()
        if self._minutes <= 0:
            self._clock_host.hide()
            return
        self._white_ms = self._minutes * 60 * 1000
        self._black_ms = self._white_ms
        self._paint_clocks()
        self._clock_host.show()
        self._start_clock()

    def _start_clock(self) -> None:
        if self._minutes <= 0 or self._timer.isActive():
            return
        self._last_tick = time.monotonic()
        self._timer.start()

    def _tick(self) -> None:
        status = self._host.manager.get_status()
        now = time.monotonic()
        elapsed = int((now - self._last_tick) * 1000)
        self._last_tick = now
        if status.is_game_over:
            self._timer.stop()
            self._paint_clocks()
            return
        if self._host.manager.board.turn == chess.WHITE:
            self._white_ms -= elapsed
            remaining = self._white_ms
        else:
            self._black_ms -= elapsed
            remaining = self._black_ms
        if remaining <= 0:
            self.stop_game()
            self._host.manager.declare_timeout(self._host.manager.board.turn)
            self._host.on_board_changed()
        self._paint_clocks()

    def _paint_clocks(self) -> None:
        self._white_clock.setText(self._format_ms(self._white_ms))
        self._black_clock.setText(self._format_ms(self._black_ms))
        turn = self._host.manager.board.turn
        running = not self._host.manager.get_status().is_game_over
        self._white_clock.setStyleSheet(self._clock_style(running and turn == chess.WHITE))
        self._black_clock.setStyleSheet(self._clock_style(running and turn == chess.BLACK))

    def _colors(self) -> dict[str, str]:
        mode = getattr(self._host, "settings", None)
        name = mode.ui_mode if mode is not None else "light"
        return palette(name)

    def _status_style(self) -> str:
        colors = self._colors()
        return (
            f"font-size: 16px; font-weight: 600; padding: 8px 12px; "
            f"background: {colors['surface']}; color: {colors['text']}; "
            f"border: 1px solid {colors['border']}; border-radius: 8px;"
        )

    def _thinking_style(self) -> str:
        colors = self._colors()
        return f"font-size: 14px; font-weight: 600; color: {colors['action']}; padding: 4px;"

    def _clock_style(self, active: bool) -> str:
        colors = self._colors()
        if active:
            background = colors["action"]
            color = colors["action_text"]
            weight = "700"
        else:
            background = colors["elevated"]
            color = colors["muted"]
            weight = "500"
        return (
            "font-family: Consolas, monospace; font-size: 20px; "
            f"font-weight: {weight}; color: {color}; "
            f"padding: 8px 12px; border-radius: 8px; background: {background};"
        )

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

    def _format_moves(self) -> str:
        history = self._host.manager.get_move_history()
        if not history:
            return "(Chưa có nước đi nào)"
        lines: list[str] = []
        i = 0
        while i < len(history):
            white_rec = history[i]
            if white_rec.color == "black":
                lines.append(f"{white_rec.move_number}... {white_rec.san}")
                i += 1
                continue
            black_part = ""
            if i + 1 < len(history) and history[i + 1].color == "black":
                black_part = f"  {history[i + 1].san}"
                i += 2
            else:
                i += 1
            lines.append(f"{white_rec.move_number}. {white_rec.san}{black_part}")
        return "\n".join(lines)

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
