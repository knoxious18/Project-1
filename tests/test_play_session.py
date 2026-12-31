"""Tests for a running game: undo, clock, loaded positions, and the way into analysis.

The real window is built without a screen, and Stockfish is replaced by a list
that only records what the app asked for.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
import pytest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from src.app import MainWindow
from src.app.intro_widget import HUMAN
from src.feature.offline_play.ai import DEFAULT_DIFFICULTY_LEVEL
from src.feature.offline_play.ai.setup_dialog import BotSetup
from src.feature.offline_play.time_control import TimeControl

BLACK_TO_MOVE = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"


@pytest.fixture
def window(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # settings.json is read from the working folder
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.asked_moves = []
    win.asked_lines = []
    win.errors = []
    monkeypatch.setattr(win.engine, "request_move", lambda **kw: win.asked_moves.append(kw))
    monkeypatch.setattr(
        win.engine, "request_analysis", lambda fen, request_id, **kw: win.asked_lines.append(fen)
    )
    monkeypatch.setattr(win.play, "ensure_engine", lambda: True)
    monkeypatch.setattr(win, "show_error", win.errors.append)
    yield win
    win.close()
    app.processEvents()


def _start_bot(win, human=chess.WHITE, minutes=0) -> None:
    win.play.start_ai(BotSetup(human, DEFAULT_DIFFICULTY_LEVEL, TimeControl(minutes), True))


def _bot_plays(win, uci: str) -> None:
    win.play.on_move_ready(uci, win.asked_moves[-1]["request_id"])


def _sans(win) -> list[str]:
    return [record.san for record in win.manager.get_move_history()]


def _run_out_of_time(win, color: chess.Color) -> None:
    win.play._left_ms[color] = 0
    win.play._tick()


def test_undo_against_the_bot_gives_the_turn_back_to_the_human(window) -> None:
    _start_bot(window)
    window.board.play_uci_move("e2e4")
    _bot_plays(window, "e7e5")
    window.play.on_undo()
    assert _sans(window) == []
    assert window.board._allowed_colors == {chess.WHITE}
    assert len(window.asked_moves) == 1


def test_undo_while_the_bot_is_thinking_drops_its_late_answer(window) -> None:
    _start_bot(window)
    window.board.play_uci_move("e2e4")
    window.play.on_undo()
    assert _sans(window) == []
    _bot_plays(window, "e7e5")
    assert _sans(window) == []
    assert window.errors == []


def test_undo_keeps_the_first_move_of_a_white_bot(window) -> None:
    _start_bot(window, human=chess.BLACK)
    _bot_plays(window, "e2e4")
    window.play.on_undo()
    assert _sans(window) == ["e4"]


def test_undo_with_two_people_takes_back_one_move(window) -> None:
    window.play.start_human()
    window.board.play_uci_move("e2e4")
    window.board.play_uci_move("e7e5")
    window.play.on_undo()
    assert _sans(window) == ["e4"]


def test_running_out_of_time_names_the_winner_and_locks_the_board(window) -> None:
    _start_bot(window, minutes=1)
    _run_out_of_time(window, chess.WHITE)
    assert "Đen thắng" in window.play._status_label.text()
    assert "Hết giờ" in window.play._status_label.text()
    assert window.board._allowed_colors == set()
    assert '[Result "0-1"]' in window.manager.export_pgn()
    window.play.on_undo()
    assert window.manager.get_status().is_game_over


def test_new_game_after_running_out_of_time_is_playable(window) -> None:
    _start_bot(window, minutes=1)
    _run_out_of_time(window, chess.WHITE)
    window.play.on_new_game()
    assert not window.manager.get_status().is_game_over
    assert window.play._timer.isActive()
    assert window.board._allowed_colors == {chess.WHITE}


def test_clock_runs_again_when_a_finished_game_is_taken_back(window) -> None:
    _start_bot(window, minutes=1)
    for human, bot in (("e2e4", "e7e5"), ("f1c4", "b8c6"), ("d1h5", "g8f6")):
        window.board.play_uci_move(human)
        _bot_plays(window, bot)
    window.board.play_uci_move("h5f7")
    window.play._tick()
    assert not window.play._timer.isActive()
    window.play.on_undo()
    assert window.play._timer.isActive()


def test_leaving_a_game_stops_its_clock(window) -> None:
    _start_bot(window, minutes=1)
    window.leave()
    assert not window.play._timer.isActive()


def test_bot_moves_after_loading_a_position_where_it_is_to_move(window) -> None:
    _start_bot(window)
    window.play._fen_input.setText(BLACK_TO_MOVE)
    window.play._on_load_fen()
    assert window.asked_moves[-1]["fen"] == BLACK_TO_MOVE
    _bot_plays(window, "e7e5")
    assert _sans(window) == ["e5"]


def test_impossible_position_is_not_sent_to_the_bot(window) -> None:
    _start_bot(window)
    window.play._fen_input.setText("8/8/8/8/8/8/8/8 b - - 0 1")
    window.play._on_load_fen()
    assert window.asked_moves == []
    assert len(window.errors) == 1
    assert window.manager.get_fen() == chess.STARTING_FEN


def test_played_game_opens_in_analysis_with_all_its_moves(window) -> None:
    window.play.start_human()
    for uci in ("f2f3", "e7e5", "g2g4", "d8h4"):
        window.board.play_uci_move(uci)
    window.play._on_review()
    assert window.game_mode == "analysis"
    assert not window.analysis.panel.is_setup()
    assert window.asked_lines == [chess.STARTING_FEN]
    main_line = [node.san() for node in window.analysis._game.game.mainline()]
    assert main_line == ["f3", "e5", "g4", "Qh4#"]
    assert window.analysis._game.game.headers["Result"] == "0-1"
    window.analysis.on_nav("forward")
    assert window.manager.get_piece_at(chess.F3) is not None


def test_unfinished_game_is_only_analysed_after_a_yes(window, monkeypatch) -> None:
    _start_bot(window, minutes=1)
    window.board.play_uci_move("e2e4")
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    window.play._on_review()
    assert window.game_mode == "ai"
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    window.play._on_review()
    assert window.game_mode == "analysis"
    assert not window.play._timer.isActive()


def test_back_from_a_played_game_goes_home(window) -> None:
    window.play.start_human()
    window.board.play_uci_move("e2e4")
    window.board.play_uci_move("e7e5")
    window.analysis.open_game(window.manager.export_pgn())
    window.analysis.on_setup()
    assert window.stack.currentIndex() == 0


def test_two_people_can_play_with_a_clock(window) -> None:
    window.home._open(HUMAN)
    page = window.home._pages.currentWidget()
    buttons = {button.text(): button for button in page.findChildren(QPushButton)}
    buttons["5 phút"].click()
    buttons["Bắt đầu"].click()
    assert window.game_mode == "human"
    assert window.play._timer.isActive()
    assert window.play.bars[chess.WHITE].clock.text() == "5:00"
    _run_out_of_time(window, chess.WHITE)
    assert "Đen thắng" in window.play._status_label.text()
    assert window.manager.get_legal_moves_from(chess.E2) == []


def test_each_move_gives_the_increment_to_the_player_who_moved(window) -> None:
    window.play.start_human(TimeControl(3, 2))
    window.board.play_uci_move("e2e4")
    white, black = window.play._left_ms[chess.WHITE], window.play._left_ms[chess.BLACK]
    assert 181_000 < white <= 182_000
    assert black == 180_000


def test_no_clock_is_shown_without_a_time_limit(window) -> None:
    window.play.start_human()
    assert not window.play._timer.isActive()
    assert window.play.bars[chess.WHITE].clock.isHidden()
