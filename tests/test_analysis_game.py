import chess

from src.feature.analysis.game import AnalysisGame


def _texts(game: AnalysisGame) -> list[str]:
    found: list[str] = []
    for row in game.rows():
        if row.white is not None:
            found.append(row.white.text)
        if row.black is not None:
            found.append(row.black.text)
        found.extend(move.text for move in row.moves)
    return found


def test_moves_stay_visible_when_stepping_back() -> None:
    game = AnalysisGame(chess.STARTING_FEN)
    game.play_uci("e2e4")
    game.play_uci("e7e5")
    game.play_uci("g1f3")
    assert game.navigate("back")
    texts = _texts(game)
    assert texts == ["e4", "e5", "Nf3"]
    assert game.node.san() == "e5"


def test_another_move_becomes_a_side_line() -> None:
    game = AnalysisGame(chess.STARTING_FEN)
    game.play_uci("e2e4")
    game.play_uci("e7e5")
    game.play_uci("g1f3")
    game.play_uci("d7d5")
    assert game.navigate("back")
    assert game.play_uci("g8f6")
    texts = _texts(game)
    assert "d5" in texts
    assert any(text.startswith("2... Nf6") for text in texts)
    assert game.node.san() == "Nf6"
    assert game.navigate("back")
    assert game.navigate("forward")
    assert game.node.san() == "d5"


def test_end_follows_the_main_line() -> None:
    game = AnalysisGame(chess.STARTING_FEN)
    game.play_uci("e2e4")
    game.play_uci("c7c5")
    game.navigate("back")
    game.play_uci("e7e5")
    game.navigate("start")
    assert game.navigate("end")
    assert game.node.san() == "c5"


def test_clicking_a_move_returns_to_that_position() -> None:
    game = AnalysisGame(chess.STARTING_FEN)
    game.play_uci("e2e4")
    game.play_uci("e7e5")
    e4 = game.node.parent
    assert e4 is not None
    game.set_eval("+0.32")
    assert game.navigate("back")
    assert game.rows()[0].white is not None
    assert game.rows()[0].white.eval_text == ""
    assert game.navigate("forward")
    assert game.goto(id(e4))
    assert game.node.san() == "e4"
    assert game.fen().split()[1] == "b"


def test_delete_and_promote() -> None:
    game = AnalysisGame(chess.STARTING_FEN)
    game.play_uci("e2e4")
    game.play_uci("e7e5")
    game.navigate("back")
    game.play_uci("c7c5")
    side = game.node
    assert game.promote(id(side))
    game.navigate("start")
    game.navigate("end")
    assert game.node.san() == "c5"
    assert game.delete(id(game.node))
    assert "c5" not in _texts(game)
    assert "e5" in _texts(game)
