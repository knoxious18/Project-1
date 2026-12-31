"""Line icons drawn by hand as SVG text, so each one can take the color of the theme."""

from __future__ import annotations


def _stroke(body: str, color: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="none" '
        f'stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def gear_icon(color: str) -> str:
    teeth = "".join(
        f'<path d="M24 5v6" stroke-width="7" stroke-linecap="butt" transform="rotate({angle} 24 24)"/>'
        for angle in range(0, 360, 45)
    )
    return _stroke(f'<circle cx="24" cy="24" r="10.5" stroke-width="6"/>{teeth}', color)


def play_icon(color: str) -> str:
    return _stroke(
        '<rect x="8" y="8" width="32" height="32" rx="4"/><path d="M24 8v32M8 24h32"/>'
        f'<path d="M10 10h14v14H10zM24 24h14v14H24z" fill="{color}"/>',
        color,
    )


def analysis_icon(color: str) -> str:
    return _stroke(
        '<path d="M8 38h32"/><rect x="12" y="24" width="6" height="14" rx="1"/>'
        '<rect x="21" y="16" width="6" height="22" rx="1"/><rect x="30" y="10" width="6" height="28" rx="1"/>',
        color,
    )


def graph_icon(color: str) -> str:
    return _stroke(
        '<circle cx="14" cy="32" r="4"/><circle cx="24" cy="16" r="4"/>'
        '<circle cx="36" cy="28" r="4"/><path d="M17 29l5-10M27 18l6 8"/>',
        color,
    )


def people_icon(color: str) -> str:
    return _stroke(
        '<circle cx="17" cy="16" r="5"/><path d="M8 36c1-7 5-10 9-10s8 3 9 10"/>'
        '<circle cx="33" cy="18" r="4"/><path d="M29 36c1-5 3-8 6-8 4 0 6 3 7 8"/>',
        color,
    )


def globe_icon(color: str) -> str:
    return _stroke(
        '<circle cx="24" cy="24" r="14"/><ellipse cx="24" cy="24" rx="6" ry="14"/>'
        '<path d="M10 24h28M12 16h24M12 32h24"/>',
        color,
    )


def bot_icon(color: str) -> str:
    return _stroke(
        f'<rect x="14" y="16" width="20" height="16" rx="3"/>'
        f'<circle cx="20" cy="24" r="1.6" fill="{color}"/>'
        f'<circle cx="28" cy="24" r="1.6" fill="{color}"/>'
        f'<path d="M24 16V10"/><circle cx="24" cy="8" r="2"/>',
        color,
    )


def shuffle_icon(color: str) -> str:
    return _stroke(
        '<path d="M10 16h8l14 16h6"/><path d="M32 16h6"/><path d="M10 32h8l4-5"/>'
        '<path d="M34 14l4 2-4 2M34 30l4 2-4 2"/>',
        color,
    )


def back_icon(color: str) -> str:
    return _stroke('<path d="M30 12L16 24l14 12"/>', color)
