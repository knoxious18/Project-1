"""Scoring a whole game: the engine job, and how it shares the engine with the lines."""

import chess
import chess.engine
import pytest

from src.feature.analysis.accuracy import BLUNDER
from src.feature.offline_play.ai import EngineManager


def _open_game(win, *ucis: str) -> None:
    win.play.start_human()
    for uci in ucis:
        win.board.play_uci_move(uci)
    win.analysis.open_game(win.manager.export_pgn())


def _answer(win, *scores: int) -> None:
    _boards, request_id = win.asked_scores[-1]
    for index, score in enumerate(scores):
        win.analysis.on_position_scored(index, score, "", request_id)


def test_a_played_game_is_scored_from_the_first_to_the_last_position(window) -> None:
    _open_game(window, "e2e4", "g7g5")
    boards, _request_id = window.asked_scores[-1]
    assert [board.fen() for board in boards] == [node.board().fen() for node in window.analysis._game.main_line()]
    review = window.analysis.panel.review
    _answer(window, 20)
    assert "1/3" in review.button.text()
    window.asked_lines.clear()
    window.analysis.on_position_scored(1, 30, "", window.asked_scores[-1][1])
    assert window.asked_lines == []
    window.analysis.on_position_scored(2, 250, "", window.asked_scores[-1][1])
    assert window.asked_lines == [chess.STARTING_FEN]  # the lines come back by themselves
    assert review.button.isHidden()
    assert review.accuracy[chess.WHITE].text() == "100.0"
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
    assert list(window.analysis._game.scores.values()) == [20]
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


class _FakeAnalysis:
    def __init__(self, score) -> None:
        self.info = {"score": score}

    def wait(self) -> chess.engine.BestMove:
        return chess.engine.BestMove(chess.Move.from_uci("a2a3"), None)


class _FakeEngine:
    options: dict = {}

    def __init__(self, score) -> None:
        self._score = score

    def analysis(self, _board, _limit):
        return _FakeAnalysis(self._score)


def _score(board: chess.Board, relative) -> tuple[int, str]:
    manager = EngineManager("unused")
    manager._engine = _FakeEngine(chess.engine.PovScore(relative, board.turn))
    return manager.score_position(board)


def test_scores_are_always_seen_from_white() -> None:
    board = chess.Board()
    assert _score(board, chess.engine.Cp(40)) == (40, "a2a3")
    board.push_san("e4")
    assert _score(board, chess.engine.Cp(40)) == (-40, "a2a3")
    assert _score(board, chess.engine.Mate(2))[0] < -1000


@pytest.mark.parametrize(
    ("fen", "score"),
    [
        ("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3", -10000),  # Black gave mate
        ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", 0),  # stalemate
        ("8/8/4k3/8/8/4K3/8/8 w - - 0 1", 0),  # only the kings are left
    ],
)
def test_a_finished_game_is_scored_without_the_engine(fen: str, score: int) -> None:
    assert EngineManager("there is no engine here").score_position(chess.Board(fen)) == (score, "")
