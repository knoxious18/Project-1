from __future__ import annotations

import chess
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

from src.data import save_settings
from src.feature.offline_play.ai import DEFAULT_DIFFICULTY_LEVEL, DIFFICULTY_PRESETS
from src.feature.offline_play.ai.setup_dialog import AiSetupDialog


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

        self.widget = QWidget()
        side_panel = QVBoxLayout(self.widget)
        side_panel.setSpacing(10)

        self._status_label = QLabel()
        self._status_label.setWordWrap(True)
        self._status_label.setStyleSheet(
            "font-size: 16px; font-weight: 700; padding: 8px; "
            "background: #23272E; color: #F8FAFC; border-radius: 6px;"
        )
        side_panel.addWidget(self._status_label)

        self._ai_indicator_label = QLabel()
        self._ai_indicator_label.setStyleSheet(
            "font-size: 13px; font-weight: 600; color: #5B8C3A; padding: 2px 4px;"
        )
        self._ai_indicator_label.hide()
        side_panel.addWidget(self._ai_indicator_label)

        actions_row = QHBoxLayout()
        home_btn = QPushButton("← Trang chủ")
        home_btn.clicked.connect(host.leave)
        new_btn = QPushButton("Ván mới")
        new_btn.clicked.connect(self.on_new_game)
        undo_btn = QPushButton("Đi lại")
        undo_btn.clicked.connect(self.on_undo)
        flip_btn = QPushButton("Xoay bàn cờ")
        flip_btn.clicked.connect(host.flip_board)
        settings_btn = QPushButton("⚙")
        settings_btn.setToolTip("Cài đặt giao diện")
        settings_btn.setFixedWidth(40)
        settings_btn.setStyleSheet("font-size: 16px;")
        settings_btn.clicked.connect(host.open_settings)
        for btn in (home_btn, new_btn, undo_btn, flip_btn, settings_btn):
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

    def refresh(self) -> None:
        status = self._host.manager.get_status()
        self._status_label.setText(status.outcome_text)
        self._fen_input.setText(self._host.manager.get_fen())
        self._moves_view.setPlainText(self._format_moves())
        self._host.board.update()

    def show_panel(self) -> None:
        self._host.board.set_editor(False)
        self._host.side_stack.setCurrentWidget(self.widget)

    def start_human(self) -> None:
        self.cancel_search()
        self._host.game_mode = "human"
        self._ai_indicator_label.hide()
        self.show_panel()
        self._host.board.set_allowed_colors(None)
        self._host.stack.setCurrentIndex(1)

    def start_ai(self) -> None:
        if not self.ensure_engine():
            return
        dialog = AiSetupDialog(parent=self._host)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        choice = dialog.get_choice()
        self.cancel_search()
        self._host.game_mode = "ai"
        self._human_color = choice.human_color
        self._ai_difficulty = choice.difficulty_level

        self._host.manager.reset()
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._host.board.set_flipped(self._human_color == chess.BLACK)
        self.show_panel()
        self._host.stack.setCurrentIndex(1)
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
            level_name = preset.name_vi if preset else f"Mức {self._ai_difficulty}"
            self._ai_indicator_label.setText(f"AI đang suy nghĩ... ({level_name})")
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
        self._host.on_board_changed()

    def on_undo(self) -> None:
        self.cancel_search()
        self._host.manager.undo_move()
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._host.on_board_changed()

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
        try:
            self._host.manager.load_fen(self._fen_input.text())
        except ValueError as exc:
            self._host.show_error(str(exc))
            return
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self.refresh()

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
            self._host.board.clear_selection()
            self._host.board.clear_annotations()
            self.refresh()
