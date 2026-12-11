"""Main desktop window for RealChess."""

from __future__ import annotations

import chess
import chess.pgn
from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.core import AppSettings, BoardManager, load_settings, save_settings
from src.engine import DEFAULT_DIFFICULTY_LEVEL, DIFFICULTY_PRESETS, EngineManager, EngineService
from src.engine.analysis_game import AnalysisGame
from src.engine.lines import position_is_analyzable
from src.ui.ai_setup_dialog import AiSetupDialog
from src.ui.analysis_panel import AnalysisPanel
from src.ui.board_widget import BoardWidget
from src.ui.intro_widget import IntroWidget
from src.ui.settings_dialog import SettingsDialog


class PgnDialog(QDialog):
    """Dialog for importing or exporting PGN text."""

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


class MainWindow(QMainWindow):
    """Primary application window hosting the board and move/FEN/PGN controls."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("RealChess — Bàn cờ & Luật chuẩn")
        self.resize(1080, 720)

        self._manager = BoardManager()
        self._settings = load_settings()
        self._game_mode: str = "human"
        self._human_color: chess.Color = chess.WHITE
        self._ai_difficulty: int = DEFAULT_DIFFICULTY_LEVEL
        self._ai_request_id: int = 0
        self._analysis_request: int = 0
        self._analysis = AnalysisGame(chess.STARTING_FEN)

        engine_mgr = EngineManager(
            engine_path=self._settings.engine_path,
            threads=self._settings.engine_threads,
            hash_mb=self._settings.engine_hash_mb,
        )
        self._engine_service = EngineService(engine_mgr, parent=self)
        self._engine_service.move_ready.connect(self._on_ai_move_ready)
        self._engine_service.lines_updated.connect(self._on_analysis_lines)
        self._engine_service.thinking_changed.connect(self._on_ai_thinking_changed)
        self._engine_service.engine_error.connect(self._on_ai_error)

        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        # Page 0: Intro / Mode selection
        self._intro_widget = IntroWidget(ui_mode=self._settings.ui_mode)
        self._intro_widget.play_human_clicked.connect(self._on_play_human)
        self._intro_widget.play_ai_clicked.connect(self._on_play_ai)
        self._intro_widget.analysis_clicked.connect(self._on_analysis)
        self._intro_widget.settings_clicked.connect(self._on_settings)
        self._stack.addWidget(self._intro_widget)

        # Page 1: Chess board workspace
        self._game_page = QWidget()
        self._game_page.setObjectName("GamePage")
        main_layout = QHBoxLayout(self._game_page)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(16)
        self._stack.addWidget(self._game_page)

        # Left: Chess board
        self._board_widget = BoardWidget(self._manager, settings=self._settings)
        self._board_widget.board_changed.connect(self._on_board_changed)
        self._board_widget.status_message.connect(self._show_error)
        main_layout.addWidget(self._board_widget, stretch=3)

        self._side_stack = QStackedWidget()
        main_layout.addWidget(self._side_stack, stretch=2)
        play_side = QWidget()
        self._side_stack.addWidget(play_side)
        side_panel = QVBoxLayout(play_side)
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

        # Action buttons
        actions_row = QHBoxLayout()
        home_btn = QPushButton("← Trang chủ")
        home_btn.clicked.connect(self._on_back_to_intro)
        new_btn = QPushButton("Ván mới")
        new_btn.clicked.connect(self._on_new_game)
        undo_btn = QPushButton("Đi lại")
        undo_btn.clicked.connect(self._on_undo)
        flip_btn = QPushButton("Xoay bàn cờ")
        flip_btn.clicked.connect(self._on_flip)
        settings_btn = QPushButton("⚙")
        settings_btn.setToolTip("Cài đặt giao diện")
        settings_btn.setFixedWidth(40)
        settings_btn.setStyleSheet("font-size: 16px;")
        settings_btn.clicked.connect(self._on_settings)
        for btn in (home_btn, new_btn, undo_btn, flip_btn, settings_btn):
            btn.setMinimumHeight(34)
            actions_row.addWidget(btn)
        side_panel.addLayout(actions_row)

        # Move history
        side_panel.addWidget(QLabel("Lịch sử nước đi:"))
        self._moves_view = QPlainTextEdit()
        self._moves_view.setReadOnly(True)
        self._moves_view.setStyleSheet("font-family: Consolas, monospace; font-size: 13px;")
        side_panel.addWidget(self._moves_view, stretch=1)

        # FEN controls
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

        # PGN button
        pgn_btn = QPushButton("Nhập / Xuất PGN...")
        pgn_btn.setMinimumHeight(34)
        pgn_btn.clicked.connect(self._on_pgn_dialog)
        side_panel.addWidget(pgn_btn)

        self._analysis_panel = AnalysisPanel(self._manager)
        self._analysis_panel.home_requested.connect(self._on_back_to_intro)
        self._analysis_panel.setup_requested.connect(self._on_analysis_setup)
        self._analysis_panel.load_requested.connect(self._on_analysis_load)
        self._analysis_panel.fen_edited.connect(self._on_analysis_fen_edited)
        self._analysis_panel.flip_requested.connect(self._on_flip)
        self._analysis_panel.reset_requested.connect(self._on_analysis_reset)
        self._analysis_panel.clear_requested.connect(self._on_analysis_clear)
        self._analysis_panel.save_requested.connect(self._on_analysis_save)
        self._analysis_panel.nav_requested.connect(self._on_analysis_nav)
        self._analysis_panel.piece_selected.connect(self._on_analysis_piece)
        self._analysis_panel.review_requested.connect(self._start_analysis)
        self._analysis_panel.line_jump.connect(self._on_analysis_jump)
        self._analysis_panel.move_goto.connect(self._on_analysis_goto)
        self._analysis_panel.move_command.connect(self._on_analysis_command)
        self._analysis_panel.set_engine_options(
            self._settings.analysis_time_s,
            self._settings.analysis_lines,
            self._settings.analysis_threads,
        )
        self._analysis_panel.settings_changed.connect(self._on_analysis_options)
        self._side_stack.addWidget(self._analysis_panel)

        self._apply_ui_mode(self._settings.ui_mode)
        self._refresh_ui()

    def _refresh_ui(self) -> None:
        status = self._manager.get_status()
        self._status_label.setText(status.outcome_text)
        self._fen_input.setText(self._manager.get_fen())
        self._moves_view.setPlainText(self._format_moves())
        self._board_widget.update()

    def _format_moves(self) -> str:
        history = self._manager.get_move_history()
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

    def _show_play_panel(self) -> None:
        self._board_widget.set_editor(False)
        self._side_stack.setCurrentIndex(0)

    def _on_play_human(self) -> None:
        self._cancel_ai_search()
        self._game_mode = "human"
        self._ai_indicator_label.hide()
        self._show_play_panel()
        self._board_widget.set_allowed_colors(None)
        self._stack.setCurrentIndex(1)

    def _ensure_engine_available(self) -> bool:
        if self._engine_service.manager.resolved_path().is_file():
            return True
        answer = QMessageBox.question(
            self,
            "Không tìm thấy Stockfish",
            f"Không tìm thấy tệp engine tại:\n{self._engine_service.manager.resolved_path()}\n\n"
            "Bạn có muốn chọn lại tệp thực thi Stockfish (.exe) không?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        picked, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn tệp thực thi Stockfish",
            "",
            "Executable (*.exe);;All Files (*)",
        )
        if not picked:
            return False
        self._settings.engine_path = picked
        self._engine_service.manager.set_engine_path(picked)
        save_settings(self._settings)
        return self._engine_service.manager.resolved_path().is_file()

    def _on_play_ai(self) -> None:
        if not self._ensure_engine_available():
            return
        dialog = AiSetupDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        choice = dialog.get_choice()
        self._cancel_ai_search()
        self._game_mode = "ai"
        self._human_color = choice.human_color
        self._ai_difficulty = choice.difficulty_level

        self._manager.reset()
        self._board_widget.clear_selection()
        self._board_widget.clear_annotations()
        self._board_widget.set_flipped(self._human_color == chess.BLACK)
        self._show_play_panel()
        self._stack.setCurrentIndex(1)
        self._on_board_changed()

    def _cancel_ai_search(self) -> None:
        self._ai_request_id += 1
        self._engine_service.cancel_search()
        self._ai_indicator_label.hide()

    def _on_board_changed(self) -> None:
        self._refresh_ui()
        if self._game_mode == "analysis":
            if self._analysis_panel.is_setup():
                self._analysis_panel.sync_from_board()
            else:
                self._capture_analysis_move()
            return
        if self._game_mode != "ai":
            return

        status = self._manager.get_status()
        if status.is_game_over:
            self._board_widget.set_allowed_colors(set())
            self._ai_indicator_label.hide()
            return

        if self._manager.board.turn == self._human_color:
            self._board_widget.set_allowed_colors({self._human_color})
            self._ai_indicator_label.hide()
        else:
            self._board_widget.set_allowed_colors(set())
            self._request_ai_move()

    def _request_ai_move(self) -> None:
        self._ai_request_id += 1
        req_id = self._ai_request_id
        self._engine_service.request_move(
            fen=self._manager.get_fen(),
            difficulty_level=self._ai_difficulty,
            request_id=req_id,
        )

    def _on_ai_thinking_changed(self, is_thinking: bool) -> None:
        if self._game_mode != "ai":
            self._ai_indicator_label.hide()
            return
        if is_thinking:
            preset = DIFFICULTY_PRESETS.get(self._ai_difficulty)
            level_name = preset.name_vi if preset else f"Mức {self._ai_difficulty}"
            self._ai_indicator_label.setText(f"AI đang suy nghĩ... ({level_name})")
            self._ai_indicator_label.show()
        else:
            self._ai_indicator_label.hide()

    def _on_ai_move_ready(self, uci: str, request_id: int) -> None:
        if request_id != self._ai_request_id or self._game_mode != "ai":
            return
        try:
            self._board_widget.play_uci_move(uci, animate=True)
        except ValueError as exc:
            self._show_error(f"Nước đi từ AI không hợp lệ ({uci}): {exc}")
            self._board_widget.set_allowed_colors({self._human_color})

    def _on_ai_error(self, message: str) -> None:
        self._ai_indicator_label.hide()
        self._board_widget.set_allowed_colors({self._human_color} if self._game_mode == "ai" else None)
        self._show_error(message)

    def _on_analysis(self) -> None:
        self._cancel_ai_search()
        self._analysis_request += 1
        self._game_mode = "analysis"
        self._manager.reset()
        self._analysis.reset(self._manager.get_fen())
        self._board_widget.clear_annotations()
        self._side_stack.setCurrentWidget(self._analysis_panel)
        self._analysis_panel.show_setup()
        self._apply_analysis_editor()
        self._stack.setCurrentIndex(1)
        self._refresh_ui()

    def _on_analysis_piece(self, _piece: object = None) -> None:
        self._apply_analysis_editor()

    def _apply_analysis_editor(self) -> None:
        if self._game_mode != "analysis" or not self._analysis_panel.is_setup():
            return
        mode = self._analysis_panel.editor_mode()
        self._board_widget.set_editor(
            True,
            self._analysis_panel.selected_piece(),
            erase=mode == "erase",
        )

    def _on_analysis_fen_edited(self) -> None:
        if self._game_mode != "analysis" or not self._analysis_panel.is_setup():
            return
        self._board_widget.update()
        self._refresh_ui()

    def _on_analysis_load(self, fen: str) -> None:
        reason = position_is_analyzable(fen)
        if reason:
            self._show_error(reason)
            return
        if not self._ensure_engine_available():
            return
        self._manager.load_fen(fen)
        self._analysis.reset(self._manager.get_fen())
        self._board_widget.set_editor(False)
        self._board_widget.set_allowed_colors(None)
        self._board_widget.clear_selection()
        self._analysis_panel.show_lines()
        self._sync_analysis_position()
        self._start_analysis()

    def _on_analysis_setup(self) -> None:
        self._cancel_ai_search()
        self._analysis_request += 1
        self._manager.load_fen(self._analysis.root_fen())
        self._analysis.clear_moves()
        self._analysis_panel.show_setup()
        self._apply_analysis_editor()
        self._board_widget.set_allowed_colors(None)
        self._refresh_ui()

    def _on_analysis_reset(self) -> None:
        self._cancel_ai_search()
        self._analysis_request += 1
        self._game_mode = "analysis"
        self._manager.reset()
        self._analysis.reset(self._manager.get_fen())
        self._board_widget.clear_annotations()
        self._analysis_panel.show_setup()
        self._apply_analysis_editor()
        self._refresh_ui()

    def _on_analysis_clear(self) -> None:
        self._manager.clear_pieces()
        self._board_widget.update()
        self._refresh_ui()
        self._analysis_panel.sync_from_board()

    def _start_analysis(self) -> None:
        if self._game_mode != "analysis" or self._analysis_panel.is_setup():
            return
        if not self._ensure_engine_available():
            return
        self._analysis_request += 1
        request_id = self._analysis_request
        self._analysis_panel.clear_lines()
        self._engine_service.cancel_search()
        self._engine_service.request_analysis(
            self._manager.get_fen(),
            request_id,
            time_ms=self._analysis_panel.time_seconds() * 1000,
            multipv=self._analysis_panel.line_count(),
            threads=self._analysis_panel.thread_count(),
        )

    def _on_analysis_lines(self, lines: object, request_id: int) -> None:
        if request_id != self._analysis_request or self._game_mode != "analysis":
            return
        if self._analysis_panel.is_setup() or not isinstance(lines, list):
            return
        self._analysis_panel.set_lines(lines)

    def _sync_analysis_position(self) -> None:
        self._manager.load_fen(self._analysis.fen())
        self._board_widget.clear_selection()
        self._board_widget.set_allowed_colors(None)
        self._board_widget.update()
        self._refresh_ui()
        self._sync_analysis_moves()

    def _sync_analysis_moves(self) -> None:
        self._analysis_panel.show_moves(self._analysis.rows(True))

    def _on_analysis_nav(self, action: str) -> None:
        if self._game_mode != "analysis" or self._analysis_panel.is_setup():
            return
        if not self._analysis.navigate(action):
            return
        self._sync_analysis_position()
        self._start_analysis()

    def _capture_analysis_move(self) -> None:
        history = self._manager.get_move_history()
        if not history:
            return
        if not self._analysis.play_uci(history[-1].uci):
            return
        self._sync_analysis_position()
        self._start_analysis()

    def _on_analysis_jump(self, payload: object) -> None:
        if self._game_mode != "analysis" or self._analysis_panel.is_setup():
            return
        if not isinstance(payload, dict):
            return
        ucis = payload.get("pv")
        if not isinstance(ucis, list) or not ucis:
            return
        self._analysis.play_ucis([str(move) for move in ucis])
        self._sync_analysis_position()
        self._start_analysis()

    def _on_analysis_goto(self, key: object) -> None:
        if self._game_mode != "analysis" or self._analysis_panel.is_setup():
            return
        if not isinstance(key, int) or not self._analysis.goto(key):
            return
        self._sync_analysis_position()
        self._start_analysis()

    def _on_analysis_command(self, key: object, command: str, extra: str) -> None:
        if self._game_mode != "analysis" or self._analysis_panel.is_setup():
            return
        before = self._analysis.fen()
        move_key = key if isinstance(key, int) else -1
        if command == "delete":
            self._analysis.delete(move_key)
        elif command == "promote":
            self._analysis.promote(move_key)
        elif command == "comment":
            self._analysis.set_comment(move_key, extra)
        elif command == "refresh-notes":
            pass
        else:
            return
        self._sync_analysis_position()
        if self._analysis.fen() != before:
            self._start_analysis()

    def _on_analysis_options(self, time_s: int, lines: int, threads: int) -> None:
        self._settings.analysis_time_s = time_s
        self._settings.analysis_lines = lines
        self._settings.analysis_threads = threads
        save_settings(self._settings)
        if self._game_mode == "analysis" and not self._analysis_panel.is_setup():
            self._start_analysis()

    def _on_analysis_save(self) -> None:
        picked, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu thế cờ",
            "position.pgn",
            "PGN (*.pgn)",
        )
        if not picked:
            return
        event, site, date = self._analysis_panel.headers()
        game = self._analysis.game
        game.headers["Event"] = event
        game.headers["Site"] = site
        game.headers["Date"] = date
        with open(picked, "w", encoding="utf-8") as handle:
            handle.write(str(game))

    def _on_back_to_intro(self) -> None:
        self._cancel_ai_search()
        self._analysis_request += 1
        self._board_widget.set_editor(False)
        self._stack.setCurrentIndex(0)

    def _on_new_game(self) -> None:
        self._cancel_ai_search()
        self._manager.reset()
        self._board_widget.clear_selection()
        self._board_widget.clear_annotations()
        self._on_board_changed()

    def _on_undo(self) -> None:
        self._cancel_ai_search()
        self._manager.undo_move()
        self._board_widget.clear_selection()
        self._board_widget.clear_annotations()
        self._on_board_changed()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._cancel_ai_search()
        self._engine_service.shutdown()
        super().closeEvent(event)

    def _on_flip(self) -> None:
        self._board_widget.set_flipped(not self._board_widget.is_flipped())

    def _on_settings(self) -> None:
        dialog = SettingsDialog(self._settings, parent=self)
        dialog.settings_applied.connect(self._apply_all_settings)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            chosen = dialog.current_settings()
            chosen.engine_path = self._settings.engine_path
            chosen.engine_threads = self._settings.engine_threads
            chosen.engine_hash_mb = self._settings.engine_hash_mb
            chosen.ai_move_diversity = self._settings.ai_move_diversity
            chosen.analysis_time_s = self._settings.analysis_time_s
            chosen.analysis_lines = self._settings.analysis_lines
            chosen.analysis_threads = self._settings.analysis_threads
            self._settings = chosen
            self._apply_all_settings(self._settings)
            save_settings(self._settings)

    def _apply_all_settings(self, settings: AppSettings) -> None:
        self._board_widget.apply_settings(settings)
        self._intro_widget.apply_ui_mode(settings.ui_mode)
        self._apply_ui_mode(settings.ui_mode)

    def _apply_ui_mode(self, mode: str) -> None:
        if mode == "dark":
            self.setStyleSheet(
                "QMainWindow, #GamePage { background-color: #16191D; color: #F3F4F6; }"
                "QLabel { color: #F3F4F6; }"
                "QPushButton { background-color: #1E2329; color: #F3F4F6; "
                "border: 1px solid #2D333B; border-radius: 6px; padding: 4px 10px; }"
                "QPushButton:hover { border-color: #5B8C3A; }"
                "QPlainTextEdit, QLineEdit, QComboBox, QSpinBox, QTextEdit { background-color: #1E2329; color: #F3F4F6; "
                "border: 1px solid #2D333B; border-radius: 6px; padding: 4px; }"
                "QCheckBox { color: #F3F4F6; }"
            )
        else:
            self.setStyleSheet(
                "QMainWindow, #GamePage { background-color: #F7F8FA; color: #111827; }"
                "QLabel { color: #111827; }"
                "QPushButton { background-color: #FFFFFF; color: #111827; "
                "border: 1px solid #E5E7EB; border-radius: 6px; padding: 4px 10px; }"
                "QPushButton:hover { border-color: #5B8C3A; }"
                "QPlainTextEdit, QLineEdit, QComboBox, QSpinBox { background-color: #FFFFFF; color: #111827; "
                "border: 1px solid #E5E7EB; border-radius: 6px; padding: 4px; }"
                "QCheckBox { color: #111827; }"
            )

    def _on_load_fen(self) -> None:
        try:
            self._manager.load_fen(self._fen_input.text())
        except ValueError as exc:
            self._show_error(str(exc))
            return
        self._board_widget.clear_selection()
        self._board_widget.clear_annotations()
        self._refresh_ui()

    def _on_copy_fen(self) -> None:
        QApplication.clipboard().setText(self._manager.get_fen())

    def _on_pgn_dialog(self) -> None:
        dialog = PgnDialog(self._manager.export_pgn(), parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                self._manager.load_pgn(dialog.editor.toPlainText())
            except ValueError as exc:
                self._show_error(str(exc))
                return
            self._board_widget.clear_selection()
            self._board_widget.clear_annotations()
            self._refresh_ui()

    def _show_error(self, message: str) -> None:
        QMessageBox.warning(self, "Thông báo", message)
