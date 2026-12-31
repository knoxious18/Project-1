from __future__ import annotations

import chess
import chess.pgn
from PySide6.QtWidgets import QFileDialog

from src.data import AppSettings, save_settings
from src.feature.analysis.game import AnalysisGame
from src.feature.analysis.panel import AnalysisPanel
from src.feature.offline_play.ai.lines import position_is_analyzable


class AnalysisSession:
    def __init__(self, host) -> None:
        self._host = host
        self._request = 0
        self._scoring_request: int | None = None
        self._to_score: list[chess.pgn.GameNode] = []
        self._from_play = False
        self._game = AnalysisGame(chess.STARTING_FEN)
        self.panel = AnalysisPanel(host.manager)
        self.panel.home_requested.connect(host.leave)
        self.panel.setup_requested.connect(self.on_setup)
        self.panel.load_requested.connect(self.on_load)
        self.panel.fen_edited.connect(self.on_fen_edited)
        self.panel.flip_requested.connect(host.flip_board)
        self.panel.reset_requested.connect(self.on_reset)
        self.panel.clear_requested.connect(self.on_clear)
        self.panel.save_requested.connect(self.on_save)
        self.panel.nav_requested.connect(self.on_nav)
        self.panel.piece_selected.connect(self.apply_editor)
        self.panel.review_requested.connect(self.start)
        self.panel.review.score_requested.connect(self.score_game)
        self.panel.review.stop_requested.connect(self.stop_scoring)
        self.panel.line_jump.connect(self.on_jump)
        self.panel.move_goto.connect(self.on_goto)
        self.panel.move_command.connect(self.on_command)
        self.panel.set_engine_options(
            host.settings.analysis_time_s,
            host.settings.analysis_lines,
            host.settings.analysis_threads,
        )
        self.panel.settings_changed.connect(self.on_options)

    def apply_settings(self, settings: AppSettings) -> None:
        self.panel.apply_settings(settings)

    def invalidate(self) -> None:
        self._request += 1

    def open_from_intro(self) -> None:
        self._host.play.cancel_search()
        self._request += 1
        self._from_play = False
        self._host.game_mode = "analysis"
        self._host.manager.reset()
        self._game.reset(self._host.manager.get_fen())
        self._host.board.clear_selection()
        self._host.board.clear_annotations()
        self._host.board.set_flipped(False)
        self._show_panel()
        self.panel.show_setup()
        self.apply_editor()
        self._host.stack.setCurrentIndex(1)
        self._host.play.refresh()

    def open_game(self, pgn: str) -> None:
        """Opens a game that was just played, with every move already in the table."""
        if not self._host.play.ensure_engine():
            return
        self._host.play.stop_game()
        self._from_play = True
        self._host.game_mode = "analysis"
        self._game.load_pgn(pgn)
        self._host.board.clear_annotations()
        self._show_panel()
        self._show_game()
        self.score_game()

    def _show_panel(self) -> None:
        self._host.side_stack.setCurrentWidget(self.panel)
        self._host.board_area.show_bars(False)

    def on_board_changed(self) -> None:
        if self.panel.is_setup():
            self.panel.sync_from_board()
        else:
            self._capture_move()

    def apply_editor(self, _piece: object = None) -> None:
        if self._host.game_mode != "analysis" or not self.panel.is_setup():
            return
        mode = self.panel.editor_mode()
        self._host.board.set_editor(
            True,
            self.panel.selected_piece(),
            erase=mode == "erase",
        )

    def on_fen_edited(self) -> None:
        if self._host.game_mode != "analysis" or not self.panel.is_setup():
            return
        self._host.board.update()
        self._host.play.refresh()

    def on_load(self, fen: str) -> None:
        reason = position_is_analyzable(fen)
        if reason:
            self._host.show_error(reason)
            return
        if not self._host.play.ensure_engine():
            return
        self._host.manager.load_fen(fen)
        self._game.reset(self._host.manager.get_fen())
        self._show_game()

    def _show_game(self) -> None:
        self._host.board.set_editor(False)
        self.panel.show_lines()
        self._sync_position()
        self.start()

    def on_setup(self) -> None:
        if self._from_play:
            self._host.leave()
            return
        self._host.play.cancel_search()
        self._request += 1
        self._host.manager.load_fen(self._game.root_fen())
        self._game.clear_moves()
        self.panel.show_setup()
        self.apply_editor()
        self._host.board.set_allowed_colors(None)
        self._host.play.refresh()

    def on_reset(self) -> None:
        self._host.play.cancel_search()
        self._request += 1
        self._from_play = False
        self._host.game_mode = "analysis"
        self._host.manager.reset()
        self._game.reset(self._host.manager.get_fen())
        self._host.board.clear_annotations()
        self.panel.show_setup()
        self.apply_editor()
        self._host.play.refresh()

    def on_clear(self) -> None:
        self._host.manager.clear_pieces()
        self._host.board.update()
        self._host.play.refresh()
        self.panel.sync_from_board()

    def start(self) -> None:
        """Asks for the best lines of the position on the board."""
        if self._host.game_mode != "analysis" or self.panel.is_setup() or self._is_scoring():
            return
        if not self._host.play.ensure_engine():
            return
        self._request += 1
        request_id = self._request
        self.panel.clear_lines()
        self._host.engine.cancel_search()
        self._host.engine.request_analysis(
            self._host.manager.get_fen(),
            request_id,
            time_ms=self.panel.time_seconds() * 1000,
            multipv=self.panel.line_count(),
            threads=self.panel.thread_count(),
        )

    def _is_scoring(self) -> bool:
        """Every other request takes a new number, so an older scoring run ends by itself."""
        return self._scoring_request == self._request

    def score_game(self) -> None:
        """Scores the main line. Stockfish does one job at a time, so the lines wait."""
        self._to_score = self._game.positions_to_score()
        if not self._to_score or not self._host.play.ensure_engine():
            return
        self._request += 1
        self._scoring_request = self._request
        self.panel.clear_lines("Gợi ý nước đi hiện lại khi chấm xong.")
        self._show_moves()
        self._host.engine.cancel_search()
        self._host.engine.request_scoring(
            [node.board() for node in self._to_score],
            self._request,
            threads=self.panel.thread_count(),
        )

    def on_position_scored(self, index: int, score: int, best_move: str, request_id: int) -> None:
        if request_id != self._scoring_request or not self._is_scoring():
            return
        self._game.set_score(self._to_score[index], score, best_move)
        if index == len(self._to_score) - 1:
            self.stop_scoring()
        else:
            self._show_moves()

    def stop_scoring(self) -> None:
        """Keeps the scores found so far and goes back to the lines of the current position."""
        self._scoring_request = None
        self._show_moves()
        self.start()

    def on_engine_error(self) -> None:
        if self._is_scoring():
            self._scoring_request = None
            self.panel.clear_lines()
            self._show_moves()

    def on_lines(self, lines: object, request_id: int) -> None:
        if request_id != self._request or self._host.game_mode != "analysis":
            return
        if self.panel.is_setup() or not isinstance(lines, list):
            return
        self.panel.set_lines(lines)

    def on_nav(self, action: str) -> None:
        if self._host.game_mode != "analysis" or self.panel.is_setup():
            return
        if not self._game.navigate(action):
            return
        self._sync_position()
        self.start()

    def on_jump(self, payload: object) -> None:
        if self._host.game_mode != "analysis" or self.panel.is_setup():
            return
        if not isinstance(payload, dict):
            return
        ucis = payload.get("pv")
        if not isinstance(ucis, list) or not ucis:
            return
        self._game.play_ucis([str(move) for move in ucis])
        self._sync_position()
        self.start()

    def on_goto(self, key: object) -> None:
        if self._host.game_mode != "analysis" or self.panel.is_setup():
            return
        if not isinstance(key, int) or not self._game.goto(key):
            return
        self._sync_position()
        self.start()

    def on_command(self, key: object, command: str, extra: str) -> None:
        if self._host.game_mode != "analysis" or self.panel.is_setup():
            return
        before = self._game.fen()
        move_key = key if isinstance(key, int) else -1
        if command == "delete":
            self._game.delete(move_key)
        elif command == "promote":
            self._game.promote(move_key)
        elif command == "comment":
            self._game.set_comment(move_key, extra)
        elif command == "refresh-notes":
            pass
        else:
            return
        self._sync_position()
        if self._game.fen() != before:
            self.start()

    def on_options(self, time_s: int, lines: int, threads: int) -> None:
        self._host.settings.analysis_time_s = time_s
        self._host.settings.analysis_lines = lines
        self._host.settings.analysis_threads = threads
        save_settings(self._host.settings)
        if self._host.game_mode == "analysis" and not self.panel.is_setup():
            self.start()

    def on_save(self) -> None:
        picked, _ = QFileDialog.getSaveFileName(
            self._host,
            "Lưu thế cờ",
            "position.pgn",
            "PGN (*.pgn)",
        )
        if not picked:
            return
        game = self._game.game
        for name, value in zip(("Event", "Site", "Date"), self.panel.headers()):
            if not value.startswith("?"):
                game.headers[name] = value
        with open(picked, "w", encoding="utf-8") as handle:
            handle.write(str(game))

    def _sync_position(self) -> None:
        self._host.manager.load_fen(self._game.fen())
        self._host.board.clear_selection()
        self._host.board.set_allowed_colors(None)
        self._host.board.update()
        self._host.play.refresh()
        self._show_moves()

    def _show_moves(self) -> None:
        self.panel.show_moves(self._game.rows(True), id(self._game.node))
        self.panel.show_review(
            self._game.scored_positions(),
            {color: self._game.report(color) for color in chess.COLORS},
            self._is_scoring(),
        )

    def _capture_move(self) -> None:
        history = self._host.manager.get_move_history()
        if not history:
            return
        if not self._game.play_uci(history[-1].uci):
            return
        self._sync_position()
        self.start()
