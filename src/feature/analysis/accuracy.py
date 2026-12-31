"""Turns engine scores into winning chances, move labels and the accuracy of a game.

Only arithmetic lives here: no Stockfish and no widgets, so every number can be
checked by hand. The formulas and their reasons are in Notes/Quyết định/cham-diem-van.md.
"""

from __future__ import annotations

import math
from typing import Optional

import chess

SCORE_LIMIT = 1000  # centipawns: ten pawns ahead, or a forced mate, is simply "winning"

INACCURACY = "?!"
MISTAKE = "?"
BLUNDER = "??"


def win_chance(centipawns: int) -> float:
    """White's winning chance from 0 to 100. The score is seen from White's side."""
    score = max(-SCORE_LIMIT, min(SCORE_LIMIT, centipawns))
    return 100 / (1 + math.exp(-0.00368208 * score))


def lost_chance(before: int, after: int, mover: chess.Color) -> float:
    """Points of winning chance that the mover gave away. Gaining counts as losing 0."""
    drop = win_chance(before) - win_chance(after)
    if mover == chess.BLACK:
        drop = -drop
    return max(0.0, drop)


def move_label(lost: float) -> str:
    if lost >= 15:
        return BLUNDER
    if lost >= 10:
        return MISTAKE
    if lost >= 5:
        return INACCURACY
    return ""


def move_points(lost: float) -> float:
    """Scores one move from 0 to 100. The first few lost points already cost a lot."""
    points = 103.1668 * math.exp(-0.04354 * lost) - 2.1669
    return max(0.0, min(100.0, points))


def game_accuracy(points: list[float]) -> Optional[float]:
    """Combines the moves of one side: halfway between the plain and the harmonic mean."""
    if not points:
        return None
    mean = sum(points) / len(points)
    # The harmonic mean divides by every score, so a score of 0 is counted as 1.
    harmonic = len(points) / sum(1 / max(1.0, score) for score in points)
    return (mean + harmonic) / 2
