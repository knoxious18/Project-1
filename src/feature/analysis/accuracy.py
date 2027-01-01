"""Turns engine scores into winning chances, move labels and the accuracy of a game.

Only arithmetic lives here: no Stockfish and no widgets, so every number can be
checked by hand. The rules and their reasons are in Notes/Quyết định/cham-diem-van.md.
"""

from __future__ import annotations

import math
from typing import Optional

import chess

SCORE_LIMIT = 1000  # centipawns: ten pawns ahead, or a forced mate, is simply "winning"

GREAT = "!"
BEST = "★"
EXCELLENT = "✓✓"
GOOD = "✓"
INACCURACY = "?!"
MISTAKE = "?"
MISS = "✗"
BLUNDER = "??"

# Marks for each kind of move, as at school. The accuracy of a game is the average mark.
MARKS = {
    GREAT: 100,
    BEST: 100,
    EXCELLENT: 90,
    GOOD: 65,
    INACCURACY: 40,
    MISTAKE: 20,
    MISS: 10,
    BLUNDER: 0,
}


def win_chance(centipawns: int) -> float:
    """White's winning chance from 0 to 100. The score is seen from White's side."""
    score = max(-SCORE_LIMIT, min(SCORE_LIMIT, centipawns))
    return 100 / (1 + math.exp(-0.00368208 * score))


def chance_for(color: chess.Color, centipawns: int) -> float:
    """The same chance, seen from the side that is asked for."""
    chance = win_chance(centipawns)
    return chance if color == chess.WHITE else 100 - chance


def move_label(
    lost: float,
    is_best: bool = False,
    second_loses: float = 0,
    opponent_lost: float = 0,
    chance_after: float = 0,
) -> str:
    """Names a move. All numbers are points of winning chance, seen from the mover.

    lost: given away by this move. second_loses: given away by the second best move.
    opponent_lost: given away by the opponent one move earlier. chance_after: what is left.
    """
    if is_best:
        return GREAT if second_loses >= 10 else BEST
    if lost >= 10 and opponent_lost >= 10 and chance_after >= 40:
        return MISS  # the opponent's mistake was not used, but nothing more is broken
    if lost >= 20:
        return BLUNDER
    if lost >= 10:
        return MISTAKE
    if lost >= 5:
        return INACCURACY
    if lost >= 2:
        return GOOD
    return EXCELLENT


def game_accuracy(labels: list[str]) -> Optional[float]:
    """The average mark of one side, from 0 to 100."""
    if not labels:
        return None
    return sum(MARKS[label] for label in labels) / len(labels)
