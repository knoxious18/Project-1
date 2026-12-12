import chess
from chess.engine import Cp, Mate, PovScore

from src.chess import BoardManager
from src.feature.offline_play.ai.lines import (
    format_played,
    format_pv,
    format_white_eval,
    lines_from_infos,
    position_is_analyzable,
)


def test_editor_places_a_piece_and_can_clear_the_board() -> None:
    manager = BoardManager()
    manager.clear_pieces()
    assert manager.get_fen().startswith("8/8/8/8/8/8/8/8")
    manager.place_piece(chess.E4, chess.Piece.from_symbol("Q"))
    assert "Q" in manager.get_fen().split()[0]


def test_castling_checkboxes_round_trip_through_fen() -> None:
    manager = BoardManager()
    manager.set_castling_rights(True, False, False, True)
    castle = manager.get_fen().split()[2]
    assert "K" in castle
    assert "Q" not in castle
    assert "q" in castle
    assert "k" not in castle


def test_line_text_uses_white_point_of_view() -> None:
    assert format_white_eval(PovScore(Cp(39), chess.WHITE)) == "+0.39"
    assert format_white_eval(PovScore(Cp(39), chess.BLACK)) == "-0.39"
    assert format_white_eval(PovScore(Mate(2), chess.WHITE)) == "#2"

    board = chess.Board()
    text = format_pv(board, [chess.Move.from_uci("e2e4"), chess.Move.from_uci("e7e6")])
    assert text == "1. e4 e6"


def test_played_moves_are_written_from_the_root() -> None:
    text = format_played(
        chess.STARTING_FEN,
        ["e2e4", "e7e5", "g1f3"],
    )
    assert text == "1. e4 e5 2. Nf3"


def test_invalid_position_is_rejected() -> None:
    assert position_is_analyzable("8/8/8/8/8/8/8/8 w - - 0 1") is not None
    assert position_is_analyzable(chess.STARTING_FEN) is None
    infos = [
        {
            "pv": [chess.Move.from_uci("e2e4")],
            "score": PovScore(Cp(20), chess.WHITE),
            "depth": 8,
        }
    ]
    lines = lines_from_infos(chess.Board(), infos)
    assert lines[0]["pv"] == ["e2e4"]
    assert lines[0]["eval"] == "+0.20"
