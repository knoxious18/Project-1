"""Loads the piece drawings in assets/pieces and turns SVG into pictures for buttons."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

PIECES_DIR = Path(__file__).resolve().parents[2] / "assets" / "pieces"

# Folder name -> name shown in the settings. Authors and licences: assets/README.md
PIECE_STYLES: dict[str, str] = {
    "staunty": "Staunton (đổ bóng nhẹ)",
    "maestro": "Maestro (nét mảnh)",
    "cburnett": "Cổ điển (đen - trắng)",
    "rhosgfx": "Ấm áp (kem - nâu đỏ)",
}
DEFAULT_PIECE_STYLE = "staunty"


def piece_file(symbol: str, style_id: str) -> Path:
    """Finds the drawing of a FEN symbol: "N" is wN.svg, "n" is bN.svg."""
    if style_id not in PIECE_STYLES:
        style_id = DEFAULT_PIECE_STYLE
    color = "w" if symbol.isupper() else "b"
    return PIECES_DIR / style_id / f"{color}{symbol.upper()}.svg"


def piece_pixmap(symbol: str, style_id: str, size: int, scale: float = 2) -> QPixmap:
    return _draw(QSvgRenderer(str(piece_file(symbol, style_id))), size, scale)


def svg_pixmap(markup: str, size: int) -> QPixmap:
    return _draw(QSvgRenderer(QByteArray(markup.encode("utf-8"))), size, scale=2)


def _draw(renderer: QSvgRenderer, size: int, scale: float) -> QPixmap:
    """Windows can enlarge the screen (125%, 150%...), so more dots than `size` are drawn."""
    pixmap = QPixmap(round(size * scale), round(size * scale))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(scale)
    return pixmap
