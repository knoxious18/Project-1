"""The window used by several test files.

The real window is built without a screen, and Stockfish is replaced by lists
that only record what the app asked for.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from src.app import MainWindow


@pytest.fixture
def window(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # settings.json is read from the working folder
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.asked_moves = []
    win.asked_lines = []
    win.asked_scores = []
    win.errors = []
    monkeypatch.setattr(win.engine, "request_move", lambda **kw: win.asked_moves.append(kw))
    monkeypatch.setattr(
        win.engine, "request_analysis", lambda fen, request_id, **kw: win.asked_lines.append(fen)
    )
    monkeypatch.setattr(
        win.engine, "request_scoring", lambda boards, request_id, **kw: win.asked_scores.append((boards, request_id))
    )
    monkeypatch.setattr(win.play, "ensure_engine", lambda: True)
    monkeypatch.setattr(win, "show_error", win.errors.append)
    yield win
    win.close()
    app.processEvents()
