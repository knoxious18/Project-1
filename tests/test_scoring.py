"""Scoring a whole game: the engine job, and how it shares the engine with the lines."""

import chess
import chess.engine
import pytest

from src.feature.analysis.accuracy import BLUNDER
from src.feature.offline_play.ai import EngineManager
from src.feature.offline_play.ai.lines import PositionScore


def _open_game(win, *ucis: str) -> None:
    win.play.start_human()
    for uci in ucis:
        win.board.play_uci_move(uci)
    win.analysis.open_game(win.manager.export_pgn())


def _answer(win, *scores: int) -> None:
    _boards, request_id = win.asked_scores[-1]
    for index, score in enumerate(scores):
        win.analysis.on_position_scored(index, PositionScore(score), request_id)


def test_a_played_game_is_scored_from_the_first_to_the_last_position(window) -> None:
    _open_game(window, "e2e4", "g7g5")
    boards, _request_id = window.asked_scores[-1]
    assert [board.fen() for board in boards] == [node.board().fen() for node in window.analysis._game.main_line()]
    review = window.analysis.panel.review
    _answer(window, 20)
    assert "1/3" in review.button.text()
    window.asked_lines.clear()
    window.analysis.on_position_scored(1, PositionScore(30), window.asked_scores[-1][1])
    assert window.asked_lines == []
    window.analysis.on_position_scored(2, PositionScore(300), window.asked_scores[-1][1])
    assert window.asked_lines == [chess.STARTING_FEN]  # the lines come back by themselves
    assert review.button.isHidden()
    assert review.accuracy[chess.WHITE].text() == "90.0"
    assert review.counts[chess.BLACK, BLUNDER].text() == "1"


def test_stepping_through_the_game_does_not_stop_the_scoring(window) -> None:
    _open_game(window, "e2e4", "e7e5")
    window.asked_lines.clear()
    window.analysis.on_nav("forward")
    assert window.asked_lines == []
    _answer(window, 20, 30, 25)
    assert len(window.analysis._game.scores) == 3
    assert window.asked_lines == [window.analysis._game.fen()]


def test_stopping_keeps_the_scores_and_the_rest_can_be_scored_later(window) -> None:
    _open_game(window, "e2e4", "e7e5")
    _answer(window, 20)
    window.analysis.panel.review.button.click()
    _answer(window, 20, 999)  # late answers of the stopped run
    assert list(window.analysis._game.scores.values()) == [PositionScore(20)]
    window.analysis.panel.review.button.click()
    assert len(window.asked_scores[-1][0]) == 2


def test_scores_that_arrive_after_leaving_are_ignored(window) -> None:
    _open_game(window, "e2e4")
    window.leave()
    _answer(window, 20, 30)
    assert window.analysis._game.scores == {}


def test_an_engine_error_gives_the_lines_back(window) -> None:
    _open_game(window, "e2e4")
    window._on_engine_error("Stockfish dừng đột ngột")
    window.asked_lines.clear()
    window.analysis.on_nav("forward")
    assert len(window.asked_lines) == 1


def test_clicking_the_graph_goes_to_that_move(window) -> None:
    _open_game(window, "e2e4", "e7e5")
    _answer(window, 20, 30, 25)
    graph = window.analysis.panel.review.graph
    assert graph._index_at(-50) == 0
    assert graph._index_at(graph.width() + 50) == 2
    graph.position_clicked.emit(graph._positions[1].key)
    assert window.analysis._game.node.san() == "e4"


def test_stepping_keeps_the_rows_and_only_moves_the_highlight(window) -> None:
    _open_game(window, "e2e4", "e7e5")
    panel = window.analysis.panel
    before = dict(panel._move_buttons)
    window.analysis.on_nav("forward")
    window.analysis.on_nav("forward")
    assert panel._move_buttons == before
    marked = [button.text() for button in before.values() if button.property("current")]
    assert marked == ["e5"]


def test_a_new_label_builds_only_its_own_row_again(window) -> None:
    _open_game(window, "e2e4", "e7e5", "g1f3", "b8c6")
    panel = window.analysis.panel
    before = [button.text() for button in panel._move_buttons.values()]
    second_row = panel._move_layout.itemAt(1).widget()
    _answer(window, 20, 30)
    assert panel._rows[0].white.label == "✓✓"
    assert panel._move_layout.itemAt(1).widget() is second_row
    assert sorted(button.text() for button in panel._move_buttons.values()) == sorted(before)


def test_another_game_of_the_same_length_leaves_no_old_buttons(window) -> None:
    _open_game(window, "e2e4", "e7e5")
    window.leave()
    _open_game(window, "d2d4", "d7d5")
    window.analysis.on_nav("forward")
    buttons = window.analysis.panel._move_buttons
    assert [button.text() for button in buttons.values()] == ["d4", "d5"]


class _FakeAnalysis:
    def __init__(self, lines: list[dict]) -> None:
        self.multipv = lines

    def wait(self) -> None:
        pass


class _FakeEngine:
    """Answers every search with the given scores, one line for each of them."""

    options: dict = {}

    def __init__(self, *scores: chess.engine.PovScore) -> None:
        moves = (chess.Move.from_uci("a2a3"), chess.Move.from_uci("b2b3"))
        self._lines = [{"score": score, "pv": [move]} for score, move in zip(scores, moves)]

    def analysis(self, _board, _limit, multipv):
        return _FakeAnalysis(self._lines[:multipv])


def _score(board: chess.Board, *relative) -> PositionScore:
    manager = EngineManager("unused")
    manager._engine = _FakeEngine(*(chess.engine.PovScore(score, board.turn) for score in relative))
    return manager.score_position(board)


def test_scores_are_always_seen_from_white() -> None:
    board = chess.Board()
    assert _score(board, chess.engine.Cp(40), chess.engine.Cp(10)) == PositionScore(40, "a2a3", 10)
    board.push_san("e4")
    assert _score(board, chess.engine.Cp(40), chess.engine.Cp(10)) == PositionScore(-40, "a2a3", -10)
    assert _score(board, chess.engine.Mate(2)).score < -1000


def test_a_position_with_one_legal_move_has_no_second_score() -> None:
    assert _score(chess.Board(), chess.engine.Cp(40)).second_score is None


@pytest.mark.parametrize(
    ("fen", "score"),
    [
        ("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3", -10000),  # Black gave mate
        ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", 0),  # stalemate
        ("8/8/4k3/8/8/4K3/8/8 w - - 0 1", 0),  # only the kings are left
    ],
)
def test_a_finished_game_is_scored_without_the_engine(fen: str, score: int) -> None:
    assert EngineManager("there is no engine here").score_position(chess.Board(fen)) == PositionScore(score)
