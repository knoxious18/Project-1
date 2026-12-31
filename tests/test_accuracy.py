"""The formulas behind the graph, the labels and the accuracy, checked with numbers done by hand."""

import chess
import pytest

from src.feature.analysis.accuracy import (
    BLUNDER,
    INACCURACY,
    MISTAKE,
    game_accuracy,
    lost_chance,
    move_label,
    move_points,
    win_chance,
)
from src.feature.analysis.game import AnalysisGame


def test_an_equal_position_is_fifty_percent_and_both_sides_mirror_each_other() -> None:
    assert win_chance(0) == 50
    assert win_chance(100) == pytest.approx(59.1, abs=0.1)
    assert win_chance(300) + win_chance(-300) == pytest.approx(100)


def test_a_forced_mate_counts_the_same_as_ten_pawns() -> None:
    assert win_chance(10000) == win_chance(1000)
    assert win_chance(-10000) == win_chance(-1000)


def test_one_pawn_matters_less_when_the_game_is_already_won() -> None:
    assert lost_chance(100, 0, chess.WHITE) > 9
    assert lost_chance(900, 800, chess.WHITE) < 2


def test_a_score_that_goes_up_for_white_is_a_loss_for_black() -> None:
    assert lost_chance(0, 300, chess.BLACK) == pytest.approx(25.1, abs=0.1)
    assert lost_chance(0, 300, chess.WHITE) == 0


@pytest.mark.parametrize(
    ("lost", "label"),
    [(0, ""), (4.9, ""), (5, INACCURACY), (9.9, INACCURACY), (10, MISTAKE), (14.9, MISTAKE), (15, BLUNDER)],
)
def test_labels_start_exactly_at_five_ten_and_fifteen(lost: float, label: str) -> None:
    assert move_label(lost) == label


@pytest.mark.parametrize(
    ("lost", "points"),
    [(0, 100), (1, 96.6), (5, 80.82), (10, 64.58), (15, 51.52), (50, 9.53), (100, 0)],
)
def test_move_points_match_the_published_lichess_formula(lost: float, points: float) -> None:
    assert move_points(lost) == pytest.approx(points, abs=0.02)


def test_accuracy_is_halfway_between_the_two_means() -> None:
    # plain mean 210 / 3 = 70, harmonic mean 3 / (1/100 + 1/100 + 1/10) = 25
    assert game_accuracy([100, 100, 10]) == pytest.approx(47.5)
    assert game_accuracy([100, 100]) == 100
    assert game_accuracy([]) is None


def test_a_move_worth_zero_points_does_not_divide_by_zero() -> None:
    assert game_accuracy([100, 0]) == pytest.approx((50 + 2 / 1.01) / 2)


def _scored_game() -> AnalysisGame:
    """1. e4 g5 2. a3, where g5 throws away a lot and a3 gives a little of it back."""
    game = AnalysisGame(chess.STARTING_FEN)
    game.play_ucis(["e2e4", "g7g5", "a2a3"])
    for node, score in zip(game.main_line(), (20, 30, 250, 180)):
        game.set_score(node, score, "h2h3")
    return game


def test_each_move_is_judged_from_the_side_that_played_it() -> None:
    game = _scored_game()
    assert [position.label for position in game.scored_positions()] == ["", "", BLUNDER, INACCURACY]
    assert [position.text for position in game.scored_positions()] == ["", "1. e4", "1... g5", "2. a3"]
    white, black = game.report(chess.WHITE), game.report(chess.BLACK)
    assert white.labels == ("", INACCURACY)
    assert black.labels == (BLUNDER,)
    assert white.accuracy > black.accuracy


def test_labels_show_in_the_move_table_and_unscored_moves_have_none() -> None:
    game = _scored_game()
    game.play_uci("b8c6")
    rows = game.rows()
    assert (rows[0].white.label, rows[0].black.label) == ("", BLUNDER)
    assert (rows[1].white.label, rows[1].black.label) == (INACCURACY, "")
    assert game.positions_to_score() == [game.node]


def test_a_move_that_the_engine_wanted_is_never_a_mistake() -> None:
    """Opera Game, 15. Bxd7+: best move of the search before it, yet the next search missed why."""
    game = AnalysisGame("4kb1r/p2rqppp/5n2/1B2p1B1/4P3/1Q6/PPP2PPP/2KR4 w k - 0 1")
    game.play_ucis(["b5d7", "e7d7"])
    start, white_move, black_move = game.main_line()
    game.set_score(start, 993, "b5d7")
    game.set_score(white_move, 397, "f6d7")
    game.set_score(black_move, 1200, "b3b8")
    assert game.label(white_move) == ""
    assert game.label(black_move) == ""  # and the reply is not blamed for the wrong score either


def test_the_same_rule_works_for_black() -> None:
    game = AnalysisGame(chess.STARTING_FEN)
    game.play_ucis(["g2g4", "e7e5"])
    for node, score, best in zip(game.main_line(), (30, -120, 300), ("e2e4", "e7e5", "a2a3")):
        game.set_score(node, score, best)
    assert game.label(game.node) == ""
    assert game.scores[game.node] == -120


def test_a_new_game_forgets_the_old_scores() -> None:
    game = _scored_game()
    game.reset(chess.STARTING_FEN)
    assert game.scores == {}
    assert game.report(chess.WHITE).accuracy is None
