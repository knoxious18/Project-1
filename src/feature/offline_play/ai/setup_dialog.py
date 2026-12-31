from __future__ import annotations

from dataclasses import dataclass

import chess


@dataclass(frozen=True)
class BotSetup:
    human_color: chess.Color
    difficulty_level: int
    minutes: int
    allow_undo: bool
