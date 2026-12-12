import random

import chess
from chess.engine import Cp, PovScore

from src.feature.offline_play.ai.difficulty import (
    DIFFICULTY_PRESETS,
    RatedPlayStyle,
    preset_for_level,
    weighted_pick,
)
from src.feature.offline_play.ai.engine_manager import EngineManager

EXPECTED_ELOS = [
    250, 400, 550, 700, 850,
    1000, 1100, 1200, 1300, 1400, 1500,
    1600, 1700, 1800, 1900,
    2000, 2100, 2200, 2300,
    2400, 2500,
    2600, 2700,
    2900,
    3200,
]


def test_twenty_five_levels_match_chesscom_bands() -> None:
    elos = [preset.elo for preset in DIFFICULTY_PRESETS.values()]
    assert elos == EXPECTED_ELOS
    assert len(DIFFICULTY_PRESETS) == 25
    assert preset_for_level(1).group == "Beginner"
    assert preset_for_level(6).group == "Intermediate"
    assert preset_for_level(25).group == "Maximum"
    assert preset_for_level(25).name_vi == "Maximum — 3200"


def test_floor_split_uses_engine_elo_only_inside_stockfish_range() -> None:
    manager = EngineManager("unused.exe")

    weak, weak_opts = manager.map_difficulty_to_options(preset_for_level(1).level)
    assert weak.elo == 250
    assert weak.limit_strength is False
    assert weak_opts["UCI_LimitStrength"] is False
    assert weak_opts["Skill Level"] == 20
    assert "UCI_Elo" not in weak_opts
    assert weak.multipv > 1

    just_under, under_opts = manager.map_difficulty_to_options(9)
    assert just_under.elo == 1300
    assert "UCI_Elo" not in under_opts

    limited, limited_opts = manager.map_difficulty_to_options(10)
    assert limited.elo == 1400
    assert limited_opts["UCI_LimitStrength"] is True
    assert limited_opts["UCI_Elo"] == 1400

    top, top_opts = manager.map_difficulty_to_options(25)
    assert top.elo == 3200
    assert top_opts["UCI_LimitStrength"] is False
    assert top_opts["Skill Level"] == 20
    assert "UCI_Elo" not in top_opts


def test_engine_band_plays_the_highest_score() -> None:
    board = chess.Board()
    weaker = chess.Move.from_uci("d2d4")
    stronger = chess.Move.from_uci("e2e4")
    candidates = [
        {"pv": [weaker], "score": PovScore(Cp(10), chess.WHITE)},
        {"pv": [stronger], "score": PovScore(Cp(80), chess.WHITE)},
    ]
    move = RatedPlayStyle(rng=random.Random(0)).select_move(board, candidates, 25)
    assert move == stronger


def test_beginner_can_ignore_the_engine_move() -> None:
    board = chess.Board()
    engine_move = chess.Move.from_uci("e2e4")

    class AlwaysBlunder:
        def random(self) -> float:
            return 0.0

        def choice(self, seq):
            return list(seq)[0]

    move = RatedPlayStyle(rng=AlwaysBlunder()).select_move(
        board,
        [{"pv": [engine_move], "score": PovScore(Cp(300), chess.WHITE)}],
        1,
    )
    assert move == next(iter(board.legal_moves))
    assert move != engine_move


def test_weighted_pick_leans_toward_the_better_score() -> None:
    worse = chess.Move.from_uci("a2a3")
    better = chess.Move.from_uci("e2e4")

    class Tail:
        def random(self) -> float:
            return 0.99

    picked = weighted_pick([(worse, 0), (better, 500)], 100.0, Tail())
    assert picked == better
