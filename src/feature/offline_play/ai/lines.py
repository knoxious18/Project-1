from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import chess


@dataclass(frozen=True)
class PositionScore:
    """What one short search says about a position. Scores are centipawns from White's side."""

    score: int
    best_move: str = ""
    second_score: Optional[int] = None  # None when there is no second legal move


def format_white_eval(score: Any) -> str:
    white = score.white() if hasattr(score, "white") else score
    if white.is_mate():
        mate = white.mate()
        if not mate:
            return "0.00"
        return f"#{mate}" if mate > 0 else f"#-{abs(mate)}"
    cp = white.score(mate_score=10000)
    if cp is None:
        return "0.00"
    return f"{cp / 100:+.2f}"


def format_pv(board: chess.Board, pv: list[chess.Move]) -> str:
    scratch = board.copy(stack=False)
    parts: list[str] = []
    for move in pv:
        if move not in scratch.legal_moves:
            break
        if scratch.turn == chess.WHITE:
            parts.append(f"{scratch.fullmove_number}. {scratch.san(move)}")
        elif not parts:
            parts.append(f"{scratch.fullmove_number}... {scratch.san(move)}")
        else:
            parts.append(scratch.san(move))
        scratch.push(move)
    return " ".join(parts)


def lines_from_infos(board: chess.Board, infos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    for info in infos:
        pv = list(info.get("pv") or [])
        if not pv:
            continue
        score = info.get("score")
        lines.append(
            {
                "eval": format_white_eval(score) if score is not None else "0.00",
                "san": format_pv(board, pv),
                "pv": [move.uci() for move in pv],
                "depth": int(info.get("depth") or 0),
            }
        )
    return lines


def format_played(root_fen: str, ucis: list[str]) -> str:
    board = chess.Board(root_fen)
    moves: list[chess.Move] = []
    for uci in ucis:
        move = chess.Move.from_uci(uci)
        if move not in board.legal_moves:
            break
        moves.append(move)
        board.push(move)
    if not moves:
        return ""
    return format_pv(chess.Board(root_fen), moves)


def position_is_analyzable(fen: str) -> Optional[str]:
    try:
        board = chess.Board(fen.strip())
    except ValueError as exc:
        return f"FEN không hợp lệ: {exc}"
    if board.is_valid():
        return None
    return (
        "Thế cờ không hợp lệ. Cần đúng một vua mỗi bên, "
        "tốt không đứng ở hàng cuối, và chỉ một bên đang bị chiếu."
    )
