from __future__ import annotations

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QWidget,
)

from src.chess.board_manager import BoardManager
from src.chess.board_widget import BoardWidget
from src.chess.themes import app_stylesheet
from src.data import AppSettings, load_settings, save_settings
from src.feature.analysis.session import AnalysisSession
from src.feature.offline_play.ai import EngineManager, EngineService
from src.feature.offline_play.session import PlaySession
from src.feature.settings.theme.settings_dialog import SettingsDialog

from .intro_widget import IntroWidget


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("RealChess — Bàn cờ & Luật chuẩn")
        self.resize(1080, 720)

        self.manager = BoardManager()
        self.settings = load_settings()
        self.game_mode: str = "human"

        engine_mgr = EngineManager(
            engine_path=self.settings.engine_path,
            threads=self.settings.engine_threads,
            hash_mb=self.settings.engine_hash_mb,
        )
        self.engine = EngineService(engine_mgr, parent=self)
        self.engine.move_ready.connect(self._on_ai_move_ready)
        self.engine.lines_updated.connect(self._on_analysis_lines)
        self.engine.thinking_changed.connect(self._on_ai_thinking_changed)
        self.engine.engine_error.connect(self._on_engine_error)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.home = IntroWidget(ui_mode=self.settings.ui_mode)
        self.home.play_human_clicked.connect(self._on_play_human)
        self.home.play_ai_clicked.connect(self._on_play_ai)
        self.home.analysis_clicked.connect(self._on_analysis)
        self.home.settings_clicked.connect(self.open_settings)
        self.stack.addWidget(self.home)

        self._game_page = QWidget()
        self._game_page.setObjectName("GamePage")
        main_layout = QHBoxLayout(self._game_page)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(16)
        self.stack.addWidget(self._game_page)

        self.board = BoardWidget(self.manager, settings=self.settings)
        self.board.board_changed.connect(self.on_board_changed)
        self.board.status_message.connect(self.show_error)
        main_layout.addWidget(self.board, stretch=3)

        self.side_stack = QStackedWidget()
        main_layout.addWidget(self.side_stack, stretch=2)

        self.play = PlaySession(self)
        self.analysis = AnalysisSession(self)
        self.side_stack.addWidget(self.play.widget)
        self.side_stack.addWidget(self.analysis.panel)

        self._apply_ui_mode(self.settings.ui_mode)
        self.play.apply_ui_mode(self.settings.ui_mode)
        self.analysis.apply_ui_mode(self.settings.ui_mode)
        self.play.refresh()

    def on_board_changed(self) -> None:
        self.play.refresh()
        if self.game_mode == "analysis":
            self.analysis.on_board_changed()
            return
        if self.game_mode != "ai":
            return
        self.play.on_ai_board_changed()

    def leave(self) -> None:
        self.play.cancel_search()
        self.analysis.invalidate()
        self.board.set_editor(False)
        self.home.show_home()
        self.stack.setCurrentIndex(0)

    def flip_board(self) -> None:
        self.board.set_flipped(not self.board.is_flipped())

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, parent=self)
        dialog.settings_applied.connect(self._apply_all_settings)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            chosen = dialog.current_settings()
            chosen.engine_path = self.settings.engine_path
            chosen.engine_threads = self.settings.engine_threads
            chosen.engine_hash_mb = self.settings.engine_hash_mb
            chosen.ai_move_diversity = self.settings.ai_move_diversity
            chosen.analysis_time_s = self.settings.analysis_time_s
            chosen.analysis_lines = self.settings.analysis_lines
            chosen.analysis_threads = self.settings.analysis_threads
            self.settings = chosen
            self._apply_all_settings(self.settings)
            save_settings(self.settings)

    def show_error(self, message: str) -> None:
        QMessageBox.warning(self, "Thông báo", message)

    def closeEvent(self, event: QCloseEvent) -> None:
        self.play.cancel_search()
        self.engine.shutdown()
        super().closeEvent(event)

    def _on_play_human(self) -> None:
        self.play.start_human()

    def _on_play_ai(self, choice: object) -> None:
        self.play.start_ai(choice)

    def _on_analysis(self) -> None:
        self.analysis.open_from_intro()

    def _on_ai_move_ready(self, uci: str, request_id: int) -> None:
        self.play.on_move_ready(uci, request_id)

    def _on_ai_thinking_changed(self, is_thinking: bool) -> None:
        self.play.on_thinking(is_thinking)

    def _on_analysis_lines(self, lines: object, request_id: int) -> None:
        self.analysis.on_lines(lines, request_id)

    def _on_engine_error(self, message: str) -> None:
        self.play.on_error(message)

    def _apply_all_settings(self, settings: AppSettings) -> None:
        self.board.apply_settings(settings)
        self.home.apply_ui_mode(settings.ui_mode)
        self.play.apply_ui_mode(settings.ui_mode)
        self.analysis.apply_ui_mode(settings.ui_mode)
        self._apply_ui_mode(settings.ui_mode)

    def _apply_ui_mode(self, mode: str) -> None:
        self.setStyleSheet(app_stylesheet(mode))
