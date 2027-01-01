"""Every color of the app: window palettes, board themes, and the shared stylesheet."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget


ICONS_DIR = (Path(__file__).resolve().parents[2] / "assets" / "icons").as_posix()


def _tint(hex_color: str, alpha: int) -> QColor:
    color = QColor(hex_color)
    color.setAlpha(alpha)
    return color


PALETTES: dict[str, dict[str, str]] = {
    "light": {
        "bg": "#EDEBE7",
        "surface": "#FFFFFF",
        "elevated": "#F1EFEB",
        "hover": "#E3E0DA",
        "border": "#DAD6CF",
        "text": "#312E2B",
        "muted": "#6B6762",
        "tray": "#E3E0DA",
        "action": "#5F9A3C",
        "action_hover": "#6BAA45",
        "action_edge": "#437129",
        "action_text": "#FFFFFF",
    },
    "dark": {
        "bg": "#302E2B",
        "surface": "#262522",
        "elevated": "#3A3835",
        "hover": "#474441",
        "border": "#45423E",
        "text": "#F2F1EF",
        "muted": "#A9A6A1",
        "tray": "#8F8B86",
        "action": "#5F9A3C",
        "action_hover": "#6BAA45",
        "action_edge": "#437129",
        "action_text": "#FFFFFF",
    },
}

UI_MODES: dict[str, str] = {
    "light": "Sáng",
    "dark": "Tối",
}

MOVE_COLOR = _tint("#FFFF33", 128)
LEGAL_COLOR = _tint("#000000", 42)
CHECK_COLOR = QColor("#E02828")
MARK_COLOR = _tint("#EB6150", 204)
ARROW_COLOR = _tint("#FFAA00", 204)
ARROW_PREVIEW_COLOR = _tint("#FFAA00", 120)

# Who is better: the same two colors in the engine lines and in the graph of a game.
WHITE_SIDE = "#FFFFFF"
BLACK_SIDE = "#403D39"
# Marks for every kind of move: background and text.
LABEL_COLORS: dict[str, tuple[str, str]] = {
    "!": ("#3E74A8", "#FFFFFF"),
    "★": ("#7FB24A", "#1F1D1A"),
    "✓✓": ("#9CC47A", "#1F1D1A"),
    "✓": ("#BCD3A6", "#1F1D1A"),
    "?!": ("#FBB315", "#1F1D1A"),
    "?": ("#F18A59", "#1F1D1A"),
    "✗": ("#E88F9B", "#1F1D1A"),
    "??": ("#DC3C3D", "#FFFFFF"),
}


def palette(mode: str) -> dict[str, str]:
    return PALETTES["dark" if mode == "dark" else "light"]


def faded(hex_color: str, alpha: int = 90) -> str:
    """Makes a color see-through for a stylesheet. Qt reads #AARRGGBB, with alpha first."""
    return f"#{alpha:02X}{hex_color.lstrip('#')}"


def restyle(widget: QWidget, name: str, value: object) -> None:
    """Changes a property that the stylesheet looks at. Qt only re-reads it when asked."""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def app_stylesheet(mode: str) -> str:
    """One sheet for the whole window. Dialogs opened from it inherit the same colors.

    A widget picks a special look with setProperty("role", ...), so no screen
    has to write its own colors.
    """
    p = palette(mode)
    badges = "".join(
        f'QLabel[role="badge"][label="{label}"] {{ background: {back}; color: {text}; }}\n'
        for label, (back, text) in LABEL_COLORS.items()
    )
    return badges + f"""
    QMainWindow, QDialog, #GamePage, #HomePage {{ background: {p['bg']}; }}
    QWidget {{ color: {p['text']}; font-size: 14px; }}
    #Card {{ background: {p['surface']}; border-radius: 10px; }}

    QLabel {{ background: transparent; }}
    QLabel:disabled {{ color: {p['muted']}; }}
    QLabel[role="brand"] {{ font-size: 32px; font-weight: 800; letter-spacing: 1px; }}
    QLabel[role="title"] {{ font-size: 20px; font-weight: 700; }}
    QLabel[role="section"] {{ font-size: 13px; font-weight: 700; color: {p['muted']}; }}
    QLabel[role="muted"] {{ color: {p['muted']}; }}
    QLabel[role="status"] {{
        font-size: 16px; font-weight: 700; padding: 10px 12px;
        background: {p['elevated']}; border-radius: 8px;
    }}
    QLabel[role="clock"] {{
        font-size: 22px; font-weight: 700; padding: 3px 12px; border-radius: 6px;
        background: {p['surface']}; color: {p['muted']};
    }}
    QLabel[role="clock"][active="true"] {{ background: {p['text']}; color: {p['bg']}; }}
    QLabel[role="captured"] {{ background: {p['tray']}; border-radius: 4px; padding: 1px 4px; }}
    QLabel[role="badge"] {{ font-size: 12px; font-weight: 800; border-radius: 4px; }}
    QLabel[role="badge"][symbol="true"] {{ font-family: "Segoe UI Symbol"; font-size: 11px; font-weight: 400; }}
    QLabel[role="accuracy"] {{ font-size: 18px; font-weight: 700; }}
    QLabel[role="eval"] {{ font-weight: 700; padding: 2px; border-radius: 4px; }}
    QLabel[role="eval"][better="white"] {{
        background: {WHITE_SIDE}; color: #312E2B; border: 1px solid {p['border']};
    }}
    QLabel[role="eval"][better="black"] {{
        background: {BLACK_SIDE}; color: #FFFFFF; border: 1px solid {BLACK_SIDE};
    }}

    QPushButton {{
        background: {p['elevated']}; border: none; border-radius: 6px;
        padding: 8px 14px; font-weight: 600;
    }}
    QPushButton:hover {{ background: {p['hover']}; }}
    QPushButton:disabled {{ color: {faded(p['muted'], 130)}; }}
    QPushButton:checked {{ border: 2px solid {p['action']}; padding: 6px 12px; }}
    QPushButton[role="primary"], QPushButton:default {{
        background: {p['action']}; color: {p['action_text']};
        border-bottom: 3px solid {p['action_edge']};
    }}
    QPushButton[role="primary"] {{ font-size: 16px; font-weight: 700; }}
    QLabel[square="light"] {{ background: #EBECD0; border-radius: 5px; }}
    QLabel[square="dark"] {{ background: #739552; border-radius: 5px; }}
    QPushButton[role="primary"]:hover, QPushButton:default:hover {{ background: {p['action_hover']}; }}
    QPushButton[role="primary"]:disabled {{
        background: {p['elevated']}; color: {faded(p['muted'], 130)};
        border-bottom: 3px solid {p['border']};
    }}
    QPushButton[role="icon"], QPushButton[role="piece"] {{ padding: 0; }}
    QPushButton[role="piece"] {{ background: {p['tray']}; }}
    QPushButton[role="piece"]:hover {{ background: {faded(p['tray'], 170)}; }}
    QPushButton[role="piece"]:checked {{ border: 3px solid {p['text']}; }}
    QPushButton[role="menu"] {{ border-radius: 10px; padding: 0; }}
    QPushButton[role="menu"]:disabled {{ background: transparent; border: 1px solid {p['border']}; }}
    QPushButton[role="move"] {{
        background: transparent; padding: 4px 8px; text-align: left; font-weight: 600;
    }}
    QPushButton[role="move"]:hover {{ background: {p['hover']}; }}
    QPushButton[role="move"][current="true"] {{ background: {faded(p['action'], 110)}; }}

    QLineEdit, QPlainTextEdit, QComboBox, QSpinBox {{
        background: {p['elevated']}; border: 1px solid {p['border']};
        border-radius: 6px; padding: 7px 8px;
        selection-background-color: {p['action']}; selection-color: {p['action_text']};
    }}
    QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border: 1px solid {p['action']};
    }}
    QComboBox::drop-down {{ border: none; width: 28px; }}
    QComboBox::down-arrow {{ image: url("{ICONS_DIR}/down.svg"); width: 14px; height: 14px; }}
    QSpinBox QLineEdit {{ border: none; padding: 0; background: transparent; }}
    QSpinBox::up-button, QSpinBox::down-button {{ border: none; background: transparent; width: 28px; }}
    QSpinBox::up-arrow {{ image: url("{ICONS_DIR}/up.svg"); width: 12px; height: 12px; }}
    QSpinBox::down-arrow {{ image: url("{ICONS_DIR}/down.svg"); width: 12px; height: 12px; }}
    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{
        width: 18px; height: 18px; border-radius: 4px;
        border: 1px solid {p['muted']}; background: {p['elevated']};
    }}
    QCheckBox::indicator:checked {{
        border: 1px solid {p['action']}; background: {p['action']};
        image: url("{ICONS_DIR}/check.svg");
    }}
    QComboBox QAbstractItemView, QMenu {{
        background: {p['surface']}; color: {p['text']}; border: 1px solid {p['border']};
        selection-background-color: {p['action']}; selection-color: {p['action_text']};
    }}
    QMenu::item {{ padding: 7px 18px; }}
    QMenu::item:selected {{ background: {p['action']}; color: {p['action_text']}; }}
    QToolTip {{ background: {p['surface']}; color: {p['text']}; border: 1px solid {p['border']}; }}

    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {p['border']}; border-radius: 5px; min-height: 32px; }}
    QScrollBar::handle:vertical:hover {{ background: {p['muted']}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
    QTableWidget {{
        background: transparent; alternate-background-color: {p['elevated']};
        border: none; font-weight: 600;
    }}
    QSlider::groove:horizontal {{ height: 6px; border-radius: 3px; background: {p['border']}; }}
    QSlider::sub-page:horizontal {{ height: 6px; border-radius: 3px; background: {p['action']}; }}
    QSlider::handle:horizontal {{
        width: 20px; height: 20px; margin: -7px 0; border-radius: 10px; background: {p['text']};
    }}
    """


@dataclass(frozen=True)
class BoardTheme:
    """The two square colors of a chess board."""

    id: str
    name: str
    light_square: QColor
    dark_square: QColor


BOARD_THEMES: dict[str, BoardTheme] = {
    theme.id: theme
    for theme in (
        BoardTheme("classic_green", "Xanh lá", QColor("#EBECD0"), QColor("#739552")),
        BoardTheme("warm_wood", "Gỗ ấm", QColor("#F0D9B5"), QColor("#B58863")),
        BoardTheme("ocean_blue", "Xanh dương", QColor("#E6EAED"), QColor("#6F8FAF")),
        BoardTheme("dark_slate", "Xám đá", QColor("#C9CDD2"), QColor("#7C858F")),
    )
}

ANIMATION_SPEEDS: dict[str, tuple[str, int]] = {
    "none": ("Tắt", 0),
    "fast": ("Nhanh (120 ms)", 120),
    "medium": ("Trung bình (220 ms)", 220),
    "slow": ("Chậm (380 ms)", 380),
}
