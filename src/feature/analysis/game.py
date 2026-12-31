from __future__ import annotations

import io
from dataclasses import dataclass

import chess
import chess.pgn

GLYPHS: list[tuple[str, int]] = [
    ("!!", 3),
    ("!", 1),
    ("!?", 5),
    ("?!", 6),
    ("?", 2),
    ("??", 4),
    ("□", 7),
    ("+-", 18),
    ("±", 16),
    ("⩲", 14),
    ("=", 10),
    ("⩱", 15),
    ("∓", 17),
    ("-+", 19),
    ("∞", 13),
    ("=/∞", 44),
    ("N", 146),
    ("⊕", 22),
    ("⊗", 23),
    ("↑↑", 36),
    ("↑", 40),
    ("→", 136),
    ("⇄", 132),
]

_GLYPH_NAGS = {nag for _symbol, nag in GLYPHS}


@dataclass(frozen=True)
class MoveView:
    key: int
    text: str
    eval_text: str
    current: bool


@dataclass(frozen=True)
class MoveListRow:
    kind: str
    indent: int
    number: str
    white: MoveView | None = None
    black: MoveView | None = None
    moves: tuple[MoveView, ...] = ()


class AnalysisGame:
    def __init__(self, fen: str) -> None:
        self.evals: dict[int, str] = {}
        self._symbols: dict[int, str] = {}
        self.reset(fen)

    def reset(self, fen: str) -> None:
        board = chess.Board(fen)
        self.game = chess.pgn.Game()
        self.game.setup(board)
        self.node: chess.pgn.GameNode = self.game
        self.evals.clear()
        self._symbols.clear()

    def load_pgn(self, pgn_text: str) -> None:
        """Takes over a played game: its moves become the main line, the cursor waits at the start."""
        game = chess.pgn.read_game(io.StringIO(pgn_text))
        if game is None:
            raise ValueError("Không thể đọc dữ liệu PGN.")
        self.game = game
        self.node = game
        self.evals.clear()
        self._symbols.clear()

    def clear_moves(self) -> None:
        self.game.variations.clear()
        self.node = self.game
        self.evals.clear()
        self._symbols.clear()

    def root_fen(self) -> str:
        return self.game.board().fen()

    def fen(self) -> str:
        return self.node.board().fen()

    def play_uci(self, uci: str) -> bool:
        board = self.node.board()
        move = chess.Move.from_uci(uci)
        if move not in board.legal_moves:
            return False
        self.evals.clear()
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
        self.evals.clear()
        return changed

    def goto(self, key: int) -> bool:
        found = self.find(key)
        if found is None or found is self.node:
            return found is self.node
        self.evals.clear()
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

    def set_glyph(self, key: int, nag: int, symbol: str) -> bool:
        node = self.find(key)
        if not isinstance(node, chess.pgn.ChildNode):
            return False
        node.nags.difference_update(_GLYPH_NAGS)
        if nag:
            node.nags.add(nag)
        if symbol:
            self._symbols[id(node)] = symbol
        else:
            self._symbols.pop(id(node), None)
        return True

    def clear_glyph(self, key: int) -> bool:
        node = self.find(key)
        if not isinstance(node, chess.pgn.ChildNode):
            return False
        node.nags.difference_update(_GLYPH_NAGS)
        self._symbols.pop(id(node), None)
        return True

    def set_eval(self, text: str) -> None:
        if isinstance(self.node, chess.pgn.ChildNode):
            self.evals[id(self.node)] = text

    def clear_evals(self) -> None:
        self.evals.clear()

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
        text = f"{prefix}{node.san()}"
        if show_notes:
            symbol = self._symbols.get(id(node), "")
            if symbol:
                text += symbol
            if node.comment:
                text += f" {node.comment}"
        return MoveView(
            key=id(node),
            text=text,
            eval_text=self.evals.get(id(node), ""),
            current=node is self.node,
        )

    def _cursor_inside(self, node: chess.pgn.GameNode) -> bool:
        current: chess.pgn.GameNode | None = self.node
        while current is not None:
            if current is node:
                return True
            current = current.parent
        return False
