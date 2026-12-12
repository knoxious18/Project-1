from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, Optional, Sequence

import chess

STOCKFISH_ELO_FLOOR = 1320
STOCKFISH_ELO_CEILING = 3190

_GROUPS: tuple[tuple[str, tuple[int, ...]], ...] = (
    ("Beginner", (250, 400, 550, 700, 850)),
    ("Intermediate", (1000, 1100, 1200, 1300, 1400, 1500)),
    ("Advanced", (1600, 1700, 1800, 1900)),
    ("Expert", (2000, 2100, 2200, 2300)),
    ("Master", (2400, 2500)),
    ("Grandmaster", (2600, 2700)),
    ("Super Grandmaster", (2900,)),
    ("Maximum", (3200,)),
)

_WEAK_BELOW_FLOOR: dict[int, tuple[int, int, int, float, float]] = {
    250: (1, 80, 12, 0.62, 600.0),
    400: (1, 100, 12, 0.45, 420.0),
    550: (2, 120, 10, 0.30, 280.0),
    700: (2, 150, 8, 0.18, 190.0),
    850: (3, 180, 8, 0.10, 140.0),
    1000: (4, 220, 6, 0.06, 100.0),
    1100: (5, 260, 5, 0.035, 75.0),
    1200: (6, 320, 4, 0.02, 55.0),
    1300: (8, 400, 4, 0.01, 40.0),
}


def _engine_movetime_ms(elo: int) -> int:
    if elo >= 3200:
        return 1500
    if elo >= 2600:
        return 1200
    if elo >= 2000:
        return 800
    if elo >= 1600:
        return 550
    return 400


@dataclass(frozen=True)
class DifficultyPreset:
    level: int
    group: str
    elo: int
    limit_strength: bool
    uci_elo: Optional[int]
    depth: Optional[int]
    movetime_ms: int
    multipv: int
    random_move_prob: float
    temperature_cp: float

    @property
    def name_vi(self) -> str:
        return f"{self.group} — {self.elo}"


def _build_presets() -> dict[int, DifficultyPreset]:
    presets: dict[int, DifficultyPreset] = {}
    level = 1
    for group, elos in _GROUPS:
        for elo in elos:
            if elo >= 3200:
                preset = DifficultyPreset(
                    level=level,
                    group=group,
                    elo=elo,
                    limit_strength=False,
                    uci_elo=None,
                    depth=None,
                    movetime_ms=_engine_movetime_ms(elo),
                    multipv=1,
                    random_move_prob=0.0,
                    temperature_cp=0.0,
                )
            elif elo >= STOCKFISH_ELO_FLOOR:
                preset = DifficultyPreset(
                    level=level,
                    group=group,
                    elo=elo,
                    limit_strength=True,
                    uci_elo=min(elo, STOCKFISH_ELO_CEILING),
                    depth=None,
                    movetime_ms=_engine_movetime_ms(elo),
                    multipv=1,
                    random_move_prob=0.0,
                    temperature_cp=0.0,
                )
            else:
                depth, movetime_ms, multipv, random_move_prob, temperature_cp = _WEAK_BELOW_FLOOR[elo]
                preset = DifficultyPreset(
                    level=level,
                    group=group,
                    elo=elo,
                    limit_strength=False,
                    uci_elo=None,
                    depth=depth,
                    movetime_ms=movetime_ms,
                    multipv=multipv,
                    random_move_prob=random_move_prob,
                    temperature_cp=temperature_cp,
                )
            presets[level] = preset
            level += 1
    return presets


DIFFICULTY_PRESETS: dict[int, DifficultyPreset] = _build_presets()
DEFAULT_DIFFICULTY_LEVEL = next(
    preset.level for preset in DIFFICULTY_PRESETS.values() if preset.elo == 1000
)


def preset_for_level(level: int) -> DifficultyPreset:
    last = max(DIFFICULTY_PRESETS)
    return DIFFICULTY_PRESETS[max(1, min(last, level))]


def relative_cp(info: dict[str, Any]) -> Optional[int]:
    score = info.get("score")
    relative = getattr(score, "relative", None)
    if relative is None:
        return None
    return relative.score(mate_score=10000)


def weighted_pick(
    ranked: Sequence[tuple[chess.Move, int]],
    temperature_cp: float,
    rng: random.Random,
) -> chess.Move:
    cap = max(1.0, temperature_cp * 4.0)
    weighted: list[tuple[chess.Move, float]] = []
    for move, cp in ranked:
        bounded = max(-cap, min(cap, float(cp)))
        weighted.append((move, math.exp(bounded / temperature_cp)))
    total = sum(weight for _, weight in weighted)
    threshold = rng.random() * total
    walked = 0.0
    for move, weight in weighted:
        walked += weight
        if walked >= threshold:
            return move
    return weighted[-1][0]


class RatedPlayStyle:
    name = "rated"

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._rng = rng or random.Random()

    def select_move(
        self,
        board: chess.Board,
        candidates: list[dict[str, Any]],
        difficulty_level: int,
    ) -> chess.Move:
        preset = preset_for_level(difficulty_level)
        ranked: list[tuple[chess.Move, int]] = []
        seen: set[chess.Move] = set()
        for info in candidates:
            pv = info.get("pv") or []
            if not pv:
                continue
            move = pv[0]
            if move in seen or move not in board.legal_moves:
                continue
            seen.add(move)
            cp = relative_cp(info)
            ranked.append((move, 0 if cp is None else cp))

        legal = list(board.legal_moves)
        if not legal:
            raise RuntimeError("Engine không trả về nước đi hợp lệ nào.")

        if preset.random_move_prob > 0 and self._rng.random() < preset.random_move_prob:
            return self._rng.choice(legal)
        if not ranked:
            return self._rng.choice(legal)
        if preset.temperature_cp <= 0 or len(ranked) == 1:
            return max(ranked, key=lambda item: item[1])[0]
        return weighted_pick(ranked, preset.temperature_cp, self._rng)
