"""The worker thread must not spend time on searches nobody waits for any more."""

import os
import threading
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
from PySide6.QtWidgets import QApplication

from src.feature.offline_play.ai import EngineService
from src.feature.offline_play.ai.lines import PositionScore


class SlowManager:
    """Stands in for Stockfish: every search lasts until it is cancelled."""

    def __init__(self) -> None:
        self.searched: list[str] = []
        self._cancelled = threading.Event()

    def analyze_lines(self, board, **_options) -> None:
        self._cancelled.clear()
        self.searched.append(board.fen())
        self._cancelled.wait(5)

    def score_position(self, board, **_options) -> PositionScore:
        self.searched.append(board.fen())
        if len(self.searched) == 2:  # the second position lasts until it is cancelled
            self._cancelled.wait(5)
        return PositionScore(0)

    def cancel_search(self) -> None:
        self._cancelled.set()

    def stop(self) -> None:
        self.cancel_search()


def _fen_after(*ucis: str) -> str:
    board = chess.Board()
    for uci in ucis:
        board.push_uci(uci)
    return board.fen()


def _wait_for(condition) -> bool:
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_quick_clicks_only_analyse_the_last_position() -> None:
    app = QApplication.instance() or QApplication([])
    manager = SlowManager()
    service = EngineService(manager)
    first = _fen_after("e2e4")
    skipped = [_fen_after("e2e4", "e7e5"), _fen_after("e2e4", "e7e5", "g1f3")]
    last = _fen_after("e2e4", "e7e5", "g1f3", "b8c6")

    service.request_analysis(first, 1)
    assert _wait_for(lambda: manager.searched == [first])
    # Queue three more while the first one still runs, then release it once.
    for request_id, fen in enumerate([*skipped, last], start=2):
        service.request_analysis(fen, request_id)
    manager.cancel_search()

    assert _wait_for(lambda: manager.searched[-1] == last)
    assert manager.searched == [first, last]
    service.shutdown()
    app.processEvents()


def test_cancelling_a_scoring_run_drops_the_rest_of_the_game() -> None:
    app = QApplication.instance() or QApplication([])
    manager = SlowManager()
    service = EngineService(manager)
    found: list[int] = []
    service.position_scored.connect(lambda index, _found, _request_id: found.append(index))
    boards = [chess.Board(_fen_after(*ucis)) for ucis in ((), ("e2e4",), ("e2e4", "e7e5"))]

    service.request_scoring(boards, 1)
    assert _wait_for(lambda: len(manager.searched) == 2)
    service.cancel_search()
    service.shutdown()
    app.processEvents()
    assert manager.searched == [boards[0].fen(), boards[1].fen()]
    assert found == [0]
