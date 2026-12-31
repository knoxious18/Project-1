"""Tests for what the user sees: piece pictures, dark mode, and the board area."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
import pytest
from PySide6.QtCore import QTimer
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication, QPushButton

from src.app import MainWindow
from src.chess.pieces import DEFAULT_PIECE_STYLE, PIECE_STYLES, piece_file
from src.data import AppSettings
from src.feature.settings.theme.settings_dialog import SettingsDialog


@pytest.fixture
def window(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # settings.json is read from the working folder
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    yield win
    win.close()
    app.processEvents()


@pytest.mark.parametrize("style_id", PIECE_STYLES)
def test_every_piece_style_has_twelve_drawings(window, style_id) -> None:
    for symbol in "PNBRQKpnbrqk":
        assert QSvgRenderer(str(piece_file(symbol, style_id))).isValid()


def test_a_style_saved_by_an_old_version_falls_back(window) -> None:
    assert piece_file("N", "neo_warm") == piece_file("N", DEFAULT_PIECE_STYLE)


def test_dark_settings_lists_have_light_text(window) -> None:
    window._apply_all_settings(AppSettings(ui_mode="dark"))
    combo = SettingsDialog(window.settings, parent=window)._theme_combo
    combo.showPopup()
    view = combo.view()
    row = view.visualRect(combo.model().index(2, 0))  # not the selected row
    image = view.viewport().grab(row).toImage()
    lightness = [
        image.pixelColor(x, y).lightness() for x in range(image.width()) for y in range(image.height())
    ]
    assert min(lightness) < 80 and max(lightness) > 180


def test_closing_the_settings_puts_the_old_look_back(window) -> None:
    dialog = SettingsDialog(window.settings, parent=window)
    dialog.settings_applied.connect(window._apply_all_settings)
    dialog.show()
    dialog._theme_combo.setCurrentIndex(dialog._theme_combo.findData("warm_wood"))
    assert window.board._theme.id == "warm_wood"
    dialog.close()
    assert window.board._theme.id == "classic_green"


def test_player_bars_change_places_with_the_board(window) -> None:
    window.resize(1160, 780)
    window.play.start_human()
    window.show()
    white, black = window.play.bars[chess.WHITE], window.play.bars[chess.BLACK]
    assert black.y() < window.board.y() < white.y()
    window.flip_board()
    assert white.y() < window.board.y() < black.y()


@pytest.mark.parametrize("name, result", [("Mã", "a8=N"), (None, None)])
def test_promotion_asks_for_a_piece_and_can_be_cancelled(window, name, result) -> None:
    window.play.start_human()
    window.manager.load_fen("8/P5k1/8/8/8/8/6K1/8 w - - 0 1")

    def answer() -> None:
        dialog = QApplication.activePopupWidget()
        if name is None:
            dialog.close()
            return
        next(b for b in dialog.findChildren(QPushButton) if b.toolTip() == name).click()

    QTimer.singleShot(0, answer)
    window.board._attempt_move(chess.A7, chess.A8)
    assert [record.san for record in window.manager.get_move_history()] == ([result] if result else [])
