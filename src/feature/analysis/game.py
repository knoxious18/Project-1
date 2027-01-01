from __future__ import annotations

import io
from dataclasses import dataclass, replace
from typing import Optional

import chess
import chess.pgn

from src.feature.analysis.accuracy import chance_for, game_accuracy, move_label, win_chance
from src.feature.offline_play.ai.lines import PositionScore


@dataclass(frozen=True)
class MoveView:
    key: int
    text: str
    label: str


@dataclass(frozen=True)
class MoveListRow:
    kind: str
    indent: int
    number: str
    white: MoveView | None = None
    black: MoveView | None = None
    moves: tuple[MoveView, ...] = ()


@dataclass(frozen=True)
class ScoredPosition:
    """One position of the main line, as the graph draws it."""

    key: int
    text: str
    chance: Optional[float]  # White's winning chance, None until Stockfish has scored it
    label: str
    lost: Optional[float]
    best: str  # the move Stockfish would have played instead
    current: bool


@dataclass(frozen=True)
class SideReport:
    accuracy: Optional[float]
    labels: tuple[str, ...]


class AnalysisGame:
    def __init__(self, fen: str) -> None:
        self.scores: dict[chess.pgn.GameNode, PositionScore] = {}
        self._sans: dict[chess.pgn.GameNode, str] = {}
        self._best_sans: dict[chess.pgn.GameNode, str] = {}
        self.reset(fen)

    def reset(self, fen: str) -> None:
        board = chess.Board(fen)
        self.game = chess.pgn.Game()
        self.game.setup(board)
        self.node: chess.pgn.GameNode = self.game
        self._forget_scores()

    def load_pgn(self, pgn_text: str) -> None:
        """Takes over a played game: its moves become the main line, the cursor waits at the start."""
        game = chess.pgn.read_game(io.StringIO(pgn_text))
        if game is None:
            raise ValueError("Không thể đọc dữ liệu PGN.")
        self.game = game
        self.node = game
        self._forget_scores()

    def clear_moves(self) -> None:
        self.game.variations.clear()
        self.node = self.game
        self._forget_scores()

    def _forget_scores(self) -> None:
        self.scores.clear()
        self._sans.clear()
        self._best_sans.clear()

    def main_line(self) -> list[chess.pgn.GameNode]:
        """Every position of the main line, from the start position to the last move."""
        return [self.game, *self.game.mainline()]

    def positions_to_score(self) -> list[chess.pgn.GameNode]:
        return [node for node in self.main_line() if node not in self.scores]

    def set_score(self, node: chess.pgn.GameNode, found: PositionScore) -> None:
        """Stores what Stockfish thinks of a position. The position before it comes first.

        A move that Stockfish itself would play is never a mistake. A lower score after it
        only means that this short search saw less than the one before, so that one stays.
        """
        before = self.scores.get(node.parent)
        if before is not None and node.move.uci() == before.best_move:
            better_for_mover = max if node.parent.turn() == chess.WHITE else min
            found = replace(found, score=better_for_mover(found.score, before.score))
        self.scores[node] = found

    def lost_by(self, node: chess.pgn.GameNode) -> Optional[float]:
        """Winning chance given away by the move that led to this position. A gain counts as 0."""
        before, after = self.scores.get(node.parent), self.scores.get(node)
        if before is None or after is None:
            return None
        mover = not node.turn()
        return max(0.0, chance_for(mover, before.score) - chance_for(mover, after.score))

    def label(self, node: chess.pgn.GameNode) -> str:
        lost = self.lost_by(node)
        if lost is None:
            return ""
        mover, before = not node.turn(), self.scores[node.parent]
        return move_label(
            lost,
            is_best=node.move.uci() == before.best_move or self._san(node).endswith("#"),
            second_loses=0 if self._takes_back(node) else self._second_loses(node.parent),
            opponent_lost=self.lost_by(node.parent) or 0,
            chance_after=chance_for(mover, self.scores[node].score),
        )

    def _second_loses(self, node: chess.pgn.GameNode) -> float:
        """How much worse the second best move of a position is than the best one."""
        found, mover = self.scores[node], node.turn()
        if found.second_score is None:
            return 0
        return chance_for(mover, found.score) - chance_for(mover, found.second_score)

    def _takes_back(self, node: chess.pgn.ChildNode) -> bool:
        """Recapturing on the same square is too obvious to be a great move."""
        previous = node.parent
        if not isinstance(previous, chess.pgn.ChildNode):
            return False
        both_capture = "x" in self._san(node) and "x" in self._san(previous)
        return both_capture and node.move.to_square == previous.move.to_square

    def scored_positions(self) -> list[ScoredPosition]:
        """The main line for the graph. The start position has no move, so no text."""
        found = []
        for node in self.main_line():
            text = ""
            if isinstance(node, chess.pgn.ChildNode):
                dots = "..." if node.turn() == chess.WHITE else "."
                text = f"{(node.ply() + 1) // 2}{dots} {self._san(node)}"
            chance = win_chance(self.scores[node].score) if node in self.scores else None
            found.append(
                ScoredPosition(
                    key=id(node),
                    text=text,
                    chance=chance,
                    label=self.label(node),
                    lost=self.lost_by(node),
                    best=self._best_san(node),
                    current=node is self.node,
                )
            )
        return found

    def report(self, color: chess.Color) -> SideReport:
        """Accuracy and labels of one side, over the moves scored so far."""
        labels = [self.label(node) for node in self.game.mainline() if node.turn() != color]
        scored = [label for label in labels if label]
        return SideReport(game_accuracy(scored), tuple(scored))

    def root_fen(self) -> str:
        return self.game.board().fen()

    def fen(self) -> str:
        return self.node.board().fen()

    def play_uci(self, uci: str) -> bool:
        board = self.node.board()
        move = chess.Move.from_uci(uci)
        if move not in board.legal_moves:
            return False
        for child in self.node.variations:
            if child.move == move:
                self.node = child
                return True
        self.node = self.node.add_variation(move)
        return True

    def play_ucis(self, ucis: list[str]) -> None:
        for uci in ucis:
            if not self.play_uci(str(uci)):
                return

    def navigate(self, action: str) -> bool:
        changed = False
        if action == "start":
            if self.node is self.game:
                return False
            self.node = self.game
            changed = True
        elif action == "back":
            if self.node.parent is None:
                return False
            self.node = self.node.parent
            changed = True
        elif action == "forward":
            nxt = self.node.next()
            if nxt is None:
                return False
            self.node = nxt
            changed = True
        elif action == "end":
            while self.node.variations:
                self.node = self.node.variations[0]
                changed = True
            if not changed:
                return False
        else:
            return False
        return changed

    def goto(self, key: int) -> bool:
        found = self.find(key)
        if found is None or found is self.node:
            return found is self.node
        self.node = found
        return True

    def delete(self, key: int) -> bool:
        node = self.find(key)
        if node is None or node.parent is None:
            return False
        parent = node.parent
        if self._cursor_inside(node):
            self.node = parent
        parent.remove_variation(node)
        return True

    def promote(self, key: int) -> bool:
        node = self.find(key)
        if node is None or node.parent is None:
            return False
        current = node
        while current.parent is not None:
            current.parent.promote_to_main(current)
            current = current.parent
        return True

    def set_comment(self, key: int, text: str) -> bool:
        node = self.find(key)
        if not isinstance(node, chess.pgn.ChildNode):
            return False
        node.comment = text.strip()
        return True

    def find(self, key: int) -> chess.pgn.GameNode | None:
        found: list[chess.pgn.GameNode] = []

        def walk(node: chess.pgn.GameNode) -> None:
            if id(node) == key:
                found.append(node)
                return
            for child in node.variations:
                if not found:
                    walk(child)

        walk(self.game)
        return found[0] if found else None

    def rows(self, show_notes: bool = True) -> list[MoveListRow]:
        start = self.game.board()
        ply0 = (start.fullmove_number - 1) * 2 + (0 if start.turn == chess.WHITE else 1)
        moves: list[tuple[chess.pgn.ChildNode, int, list[chess.pgn.ChildNode]]] = []
        node: chess.pgn.GameNode = self.game
        ply = ply0
        while node.variations:
            main = node.variations[0]
            moves.append((main, ply, list(node.variations[1:])))
            node = main
            ply += 1

        rows: list[MoveListRow] = []
        index = 0
        while index < len(moves):
            current, ply, sidelines = moves[index]
            if ply % 2 == 1:
                number = f"{ply // 2 + 1}..."
                rows.append(
                    MoveListRow(
                        kind="pair",
                        indent=0,
                        number=number,
                        black=self._view(current, "", show_notes),
                    )
                )
                index += 1
                for alt in sidelines:
                    rows.extend(self._var_rows(alt, ply, 1, show_notes))
                continue
            white = self._view(current, "", show_notes)
            black = None
            black_sides: list[chess.pgn.ChildNode] = []
            black_ply = ply + 1
            if index + 1 < len(moves) and moves[index + 1][1] == ply + 1:
                black = self._view(moves[index + 1][0], "", show_notes)
                black_sides = moves[index + 1][2]
                index += 2
            else:
                index += 1
            rows.append(
                MoveListRow(
                    kind="pair",
                    indent=0,
                    number=f"{ply // 2 + 1}.",
                    white=white,
                    black=black,
                )
            )
            for alt in sidelines:
                rows.extend(self._var_rows(alt, ply, 1, show_notes))
            for alt in black_sides:
                rows.extend(self._var_rows(alt, black_ply, 1, show_notes))
        return rows

    def _var_rows(
        self,
        node: chess.pgn.ChildNode,
        ply: int,
        indent: int,
        show_notes: bool,
    ) -> list[MoveListRow]:
        spine: list[MoveView] = []
        nested: list[tuple[chess.pgn.ChildNode, int, int]] = []
        current: chess.pgn.GameNode | None = node
        current_ply = ply
        first = True
        while isinstance(current, chess.pgn.ChildNode):
            number = current_ply // 2 + 1
            if first:
                prefix = f"{number}. " if current_ply % 2 == 0 else f"{number}... "
                first = False
            elif current_ply % 2 == 0:
                prefix = f"{number}. "
            else:
                prefix = ""
            spine.append(self._view(current, prefix, show_notes))
            for alt in current.variations[1:]:
                nested.append((alt, current_ply + 1, indent + 1))
            if not current.variations:
                break
            current = current.variations[0]
            current_ply += 1
        rows = [
            MoveListRow(kind="var", indent=indent, number="", moves=tuple(spine)),
        ]
        for alt, alt_ply, alt_indent in nested:
            rows.extend(self._var_rows(alt, alt_ply, alt_indent, show_notes))
        return rows

    def _view(self, node: chess.pgn.ChildNode, prefix: str, show_notes: bool) -> MoveView:
        text = f"{prefix}{self._san(node)}"
        if show_notes and node.comment:
            text += f" {node.comment}"
        return MoveView(key=id(node), text=text, label=self.label(node))

    def _san(self, node: chess.pgn.ChildNode) -> str:
        """python-chess replays the game from move one to write a move, so each is kept."""
        if node not in self._sans:
            self._sans[node] = node.san()
        return self._sans[node]

    def _best_san(self, node: chess.pgn.GameNode) -> str:
        """Stockfish's choice in the position before this move, written like a move."""
        before = self.scores.get(node.parent)
        if before is None or not before.best_move:
            return ""
        if node not in self._best_sans:
            self._best_sans[node] = node.parent.board().san(chess.Move.from_uci(before.best_move))
        return self._best_sans[node]

    def _cursor_inside(self, node: chess.pgn.GameNode) -> bool:
        current: chess.pgn.GameNode | None = self.node
        while current is not None:
            if current is node:
                return True
            current = current.parent
        return False
