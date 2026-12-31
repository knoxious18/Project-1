from __future__ import annotations

from dataclasses import dataclass

import chess

from src.feature.offline_play.time_control import TimeControl


@dataclass(frozen=True)
class BotSetup:
    human_color: chess.Color
    difficulty_level: int
    time: TimeControl
    allow_undo: bool
