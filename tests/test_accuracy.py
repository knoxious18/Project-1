"""The rules behind the graph, the labels and the accuracy, checked with numbers done by hand."""

import chess
import pytest

from src.feature.analysis.accuracy import (
    BEST,
    BLUNDER,
    EXCELLENT,
    GOOD,
    GREAT,
    INACCURACY,
    MARKS,
    MISS,
    MISTAKE,
    chance_for,
    game_accuracy,
    move_label,
    win_chance,
)
from src.feature.analysis.game import AnalysisGame
from src.feature.analysis.review_box import LABEL_NAMES, explain
from src.feature.offline_play.ai.lines import PositionScore


def test_an_equal_position_is_fifty_percent_and_both_sides_mirror_each_other() -> None:
    assert win_chance(0) == 50
    assert win_chance(100) == pytest.approx(59.1, abs=0.1)
    assert win_chance(300) + win_chance(-300) == pytest.approx(100)
    assert chance_for(chess.BLACK, 300) == pytest.approx(win_chance(-300))


def test_a_forced_mate_counts_the_same_as_ten_pawns() -> None:
    assert win_chance(10000) == win_chance(1000)
    assert win_chance(-10000) == win_chance(-1000)


def test_one_pawn_matters_less_when_the_game_is_already_won() -> None:
    assert win_chance(100) - win_chance(0) > 9
    assert win_chance(900) - win_chance(800) < 2


@pytest.mark.parametrize(
    ("lost", "label"),
    [
        (0, EXCELLENT),
        (1.9, EXCELLENT),
        (2, GOOD),
        (4.9, GOOD),
        (5, INACCURACY),
        (9.9, INACCURACY),
        (10, MISTAKE),
        (19.9, MISTAKE),
        (20, BLUNDER),
        (95, BLUNDER),
    ],
)
def test_the_label_follows_the_chance_that_was_lost(lost: float, label: str) -> None:
    assert move_label(lost) == label


def test_the_engine_move_is_best_and_great_when_nothing_else_works() -> None:
    assert move_label(0, is_best=True, second_loses=9.9) == BEST
    assert move_label(0, is_best=True, second_loses=10) == GREAT
    assert move_label(0, is_best=False, second_loses=50) == EXCELLENT


def test_a_miss_needs_a_mistake_of_the_opponent_and_a_position_that_still_holds() -> None:
    assert move_label(25, opponent_lost=10, chance_after=40) == MISS
    assert move_label(25, opponent_lost=9.9, chance_after=40) == BLUNDER
    assert move_label(25, opponent_lost=30, chance_after=39) == BLUNDER
    assert move_label(9, opponent_lost=30, chance_after=60) == INACCURACY


def test_accuracy_is_the_average_mark() -> None:
    # (100 + 90 + 65 + 40 + 20 + 0) / 6 = 52.5
    assert game_accuracy([BEST, EXCELLENT, GOOD, INACCURACY, MISTAKE, BLUNDER]) == 52.5
    assert game_accuracy([GREAT, BEST]) == 100
    assert game_accuracy([]) is None


def test_one_blunder_in_a_good_game_costs_only_its_own_share() -> None:
    """The first formula gave about 55 here: a single blunder dragged the whole game down."""
    assert game_accuracy([BEST] * 24 + [BLUNDER]) == 96


def test_every_label_has_a_mark_and_a_name() -> None:
    assert list(MARKS) == list(LABEL_NAMES)


def _game(*ucis: str, scores: list[PositionScore], fen: str = chess.STARTING_FEN) -> AnalysisGame:
    game = AnalysisGame(fen)
    game.play_ucis(list(ucis))
    for node, found in zip(game.main_line(), scores):
        game.set_score(node, found)
    return game


def _scored_game() -> AnalysisGame:
    """1. e4 g5 2. a3, where g5 throws away a lot and a3 gives a little of it back."""
    return _game(
        "e2e4", "g7g5", "a2a3",
        scores=[PositionScore(20, "d2d4"), PositionScore(30, "e7e5"), PositionScore(300, "d2d4"), PositionScore(220, "h7h6")],
    )


def test_each_move_is_judged_from_the_side_that_played_it() -> None:
    game = _scored_game()
    assert [position.label for position in game.scored_positions()] == ["", EXCELLENT, BLUNDER, INACCURACY]
    assert [position.text for position in game.scored_positions()] == ["", "1. e4", "1... g5", "2. a3"]
    white, black = game.report(chess.WHITE), game.report(chess.BLACK)
    assert white.labels == (EXCELLENT, INACCURACY)
    assert white.accuracy == (90 + 40) / 2
    assert (black.labels, black.accuracy) == ((BLUNDER,), 0)


def test_a_move_is_explained_in_one_sentence() -> None:
    sentences = [explain(position) for position in _scored_game().scored_positions()]
    assert sentences[0] == ""
    assert sentences[2] == "1... g5: Blunder, mất 22 điểm. Máy chọn e5."


def test_labels_show_in_the_move_table_and_unscored_moves_have_none() -> None:
    game = _scored_game()
    game.play_uci("b8c6")
    rows = game.rows()
    assert (rows[0].white.label, rows[0].black.label) == (EXCELLENT, BLUNDER)
    assert (rows[1].white.label, rows[1].black.label) == (INACCURACY, "")
    assert game.positions_to_score() == [game.node]


def test_an_unused_mistake_of_the_opponent_is_a_miss() -> None:
    """2. a3 again, but now it gives back everything that 1... g5 had thrown away."""
    game = _game(
        "e2e4", "g7g5", "a2a3",
        scores=[PositionScore(20, "d2d4"), PositionScore(30, "e7e5"), PositionScore(300, "d2d4"), PositionScore(0, "h7h6")],
    )
    assert game.label(game.node) == MISS


def test_taking_back_is_not_a_great_move_even_if_it_is_the_only_good_one() -> None:
    scores = [
        PositionScore(0, "d4e5", -20),
        PositionScore(0, "d6e5", 400),  # Black must take back, everything else loses a pawn and more
        PositionScore(0, "a2a3", -10),
    ]
    fen = "4k3/8/3p4/4p3/3P4/8/P7/4K3 w - - 0 1"
    game = _game("d4e5", "d6e5", scores=scores, fen=fen)
    assert game.label(game.node) == BEST
    quiet = _game("e1e2", "d6d5", scores=[scores[0], PositionScore(0, "d6d5", 400), scores[2]], fen=fen)
    assert quiet.label(quiet.node) == GREAT


def test_giving_mate_is_always_best() -> None:
    """Two moves may give mate, and the engine names only one of them."""
    game = _game(
        "a1a8",
        scores=[PositionScore(10000, "b1b8", 10000), PositionScore(10000)],
        fen="6k1/5ppp/8/8/8/8/5PPP/RR4K1 w - - 0 1",
    )
    assert game.label(game.node) == BEST


def test_a_move_that_the_engine_wanted_is_never_a_mistake() -> None:
    """Opera Game, 15. Bxd7+: best move of the search before it, yet the next search missed why."""
    game = _game(
        "b5d7", "e7d7",
        scores=[PositionScore(993, "b5d7"), PositionScore(397, "f6d7"), PositionScore(1200, "b3b8")],
        fen="4kb1r/p2rqppp/5n2/1B2p1B1/4P3/1Q6/PPP2PPP/2KR4 w k - 0 1",
    )
    _start, white_move, black_move = game.main_line()
    assert game.label(white_move) == BEST
    assert game.label(black_move) == EXCELLENT  # and the reply is not blamed for the wrong score


def test_the_same_rule_works_for_black() -> None:
    game = _game(
        "g2g4", "e7e5",
        scores=[PositionScore(30, "e2e4"), PositionScore(-120, "e7e5"), PositionScore(300, "a2a3")],
    )
    assert game.label(game.node) == BEST
    assert game.scores[game.node].score == -120


def test_a_new_game_forgets_the_old_scores() -> None:
    game = _scored_game()
    game.reset(chess.STARTING_FEN)
    assert game.scores == {}
    assert game.report(chess.WHITE).accuracy is None
