"""UI-independent UCI engine manager wrapping python-chess SimpleEngine."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional, Protocol

import chess
import chess.engine

from .lines import PositionScore, lines_from_infos
from .difficulty import (
    DEFAULT_DIFFICULTY_LEVEL,
    DifficultyPreset,
    RatedPlayStyle,
    preset_for_level,
)

logger = logging.getLogger(__name__)

MATE_SCORE = 10000  # a forced mate, written as centipawns


def _project_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "main.py").is_file():
            return parent
    return here.parents[4]


def resource_path(relative_path: str) -> Path:
    """Resolves a path relative to the PyInstaller bundle or project root."""
    candidate = Path(relative_path)
    if candidate.is_absolute():
        return candidate
    base = Path(getattr(sys, "_MEIPASS", _project_root()))
    return base / candidate


def default_thread_count() -> int:
    """Returns a safe default CPU thread count for Stockfish."""
    cpus = os.cpu_count() or 2
    return max(1, min(4, cpus // 2))


class PlayStyle(Protocol):
    """Strategy interface for selecting a move from MultiPV candidate lines."""

    name: str

    def select_move(
        self,
        board: chess.Board,
        candidates: list[dict[str, Any]],
        difficulty_level: int,
    ) -> chess.Move:
        """Picks one legal move from engine analysis info dictionaries."""


class StandardPlayStyle:
    """Default play style: always picks the top-scoring engine move."""

    name = "standard"

    def select_move(
        self,
        board: chess.Board,
        candidates: list[dict[str, Any]],
        difficulty_level: int,
    ) -> chess.Move:
        for info in candidates:
            pv = info.get("pv")
            if pv:
                return pv[0]
        raise RuntimeError("Engine không trả về nước đi hợp lệ nào.")


class EngineManager:
    """Manages lifecycle, UCI options, search, and cancellation for Stockfish."""

    def __init__(
        self,
        engine_path: str,
        threads: int = 0,
        hash_mb: int = 64,
        play_style: Optional[PlayStyle] = None,
        engine_factory: Optional[Callable[[str], Any]] = None,
    ) -> None:
        self._raw_path = engine_path
        self._threads = threads if threads > 0 else default_thread_count()
        self._hash_mb = max(16, min(1024, hash_mb))
        self._play_style: PlayStyle = play_style or RatedPlayStyle()
        self._engine_factory = engine_factory or self._default_popen_uci
        self._engine: Any = None
        self._lock = threading.Lock()
        self._active_analysis: Any = None
        self._cancelled = False

    @staticmethod
    def _default_popen_uci(resolved_path: str) -> chess.engine.SimpleEngine:
        kwargs: dict[str, Any] = {}
        if sys.platform == "win32":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        return chess.engine.SimpleEngine.popen_uci(resolved_path, **kwargs)

    def resolved_path(self) -> Path:
        return resource_path(self._raw_path)

    def set_engine_path(self, new_path: str) -> None:
        self._raw_path = new_path

    def update_resources(self, threads: int, hash_mb: int) -> None:
        self._threads = threads if threads > 0 else default_thread_count()
        self._hash_mb = max(16, min(1024, hash_mb))
        if self.is_running():
            self._apply_resource_options()

    def is_running(self) -> bool:
        return self._engine is not None

    def start(self) -> None:
        """Starts the UCI engine process if not already running."""
        if self._engine is not None:
            return
        path = self.resolved_path()
        if not path.is_file():
            raise FileNotFoundError(f"Không tìm thấy tệp engine tại: {path}")

        logger.info("Starting UCI engine: %s", path)
        self._engine = self._engine_factory(str(path))
        self._apply_resource_options()
        logger.info("UCI engine started. Options available: %d", len(self._engine.options))

    def stop(self) -> None:
        """Cancels any running search and terminates the engine process."""
        self.cancel_search()
        if self._engine is not None:
            try:
                self._engine.quit()
            except Exception as exc:
                logger.warning("Error while quitting engine: %s", exc)
            finally:
                self._engine = None

    def restart(self) -> None:
        """Restarts the engine process cleanly."""
        logger.warning("Restarting UCI engine...")
        self.stop()
        self.start()

    def _apply_resource_options(self) -> None:
        if self._engine is None:
            return
        opts: dict[str, Any] = {}
        if "Threads" in self._engine.options:
            opt = self._engine.options["Threads"]
            max_t = opt.max if opt.max is not None else 64
            min_t = opt.min if opt.min is not None else 1
            opts["Threads"] = max(min_t, min(max_t, self._threads))
        if "Hash" in self._engine.options:
            opt = self._engine.options["Hash"]
            max_h = opt.max if opt.max is not None else 2048
            min_h = opt.min if opt.min is not None else 1
            opts["Hash"] = max(min_h, min(max_h, self._hash_mb))
        if opts:
            self._engine.configure(opts)
            logger.debug("Configured engine resources: %s", opts)

    def get_elo_bounds(self) -> tuple[int, int]:
        """Reads UCI_Elo min and max dynamically from engine.options."""
        if self._engine is not None and "UCI_Elo" in self._engine.options:
            opt = self._engine.options["UCI_Elo"]
            elo_min = int(opt.min) if opt.min is not None else 1320
            elo_max = int(opt.max) if opt.max is not None else 3190
            return elo_min, elo_max
        return 1320, 3190

    def map_difficulty_to_options(self, level: int) -> tuple[DifficultyPreset, dict[str, Any]]:
        preset = preset_for_level(level)
        elo_min, elo_max = self.get_elo_bounds()
        available = None if self._engine is None else self._engine.options

        def allows(name: str) -> bool:
            return available is None or name in available

        uci_opts: dict[str, Any] = {}
        if preset.limit_strength:
            target = preset.uci_elo if preset.uci_elo is not None else preset.elo
            target = max(elo_min, min(elo_max, target))
            if allows("UCI_LimitStrength"):
                uci_opts["UCI_LimitStrength"] = True
            if allows("UCI_Elo"):
                uci_opts["UCI_Elo"] = target
        else:
            if allows("UCI_LimitStrength"):
                uci_opts["UCI_LimitStrength"] = False
            if allows("Skill Level"):
                uci_opts["Skill Level"] = 20
        return preset, uci_opts

    def cancel_search(self) -> None:
        """Signals any active engine search to stop immediately."""
        self._cancelled = True
        with self._lock:
            analysis = self._active_analysis
        if analysis is not None:
            try:
                analysis.stop()
            except Exception as exc:
                logger.debug("Ignored stop error during cancellation: %s", exc)

    def choose_move(
        self,
        board: chess.Board,
        difficulty_level: int = DEFAULT_DIFFICULTY_LEVEL,
        wtime_ms: Optional[int] = None,
        btime_ms: Optional[int] = None,
        winc_ms: int = 0,
        binc_ms: int = 0,
        multipv: int = 0,
    ) -> Optional[chess.Move]:
        """Runs a cancellable UCI search and returns the chosen move (or None if cancelled)."""
        self._cancelled = False  # before start(): a cancel while Stockfish loads must count
        if self._engine is None:
            self.start()

        preset, uci_opts = self.map_difficulty_to_options(difficulty_level)
        if uci_opts:
            self._engine.configure(uci_opts)

        search_multipv = multipv if multipv > 0 else preset.multipv
        limit_kwargs: dict[str, Any] = {}
        if preset.depth is not None:
            limit_kwargs["depth"] = preset.depth
        if wtime_ms is not None and btime_ms is not None:
            safe_w = max(50, wtime_ms - 50) / 1000.0
            safe_b = max(50, btime_ms - 50) / 1000.0
            limit = chess.engine.Limit(
                white_clock=safe_w,
                black_clock=safe_b,
                white_inc=winc_ms / 1000.0,
                black_inc=binc_ms / 1000.0,
                **limit_kwargs,
            )
        else:
            limit = chess.engine.Limit(
                time=preset.movetime_ms / 1000.0,
                **limit_kwargs,
            )

        logger.debug("Searching move: level=%d multipv=%d limit=%s", difficulty_level, search_multipv, limit)
        analysis = self._engine.analysis(board, limit, multipv=search_multipv)
        with self._lock:
            self._active_analysis = analysis

        try:
            analysis.wait()
        finally:
            with self._lock:
                self._active_analysis = None

        if self._cancelled:
            logger.debug("Search result discarded due to cancellation.")
            return None

        candidates = [info for info in analysis.multipv if info.get("pv")]
        if not candidates and analysis.info.get("pv"):
            candidates = [analysis.info]
        return self._play_style.select_move(board, candidates, difficulty_level)

    def _use_full_strength(self, threads: int) -> None:
        """Undoes the weaker settings that a bot game may have left in the engine."""
        full_strength: dict[str, Any] = {}
        if "UCI_LimitStrength" in self._engine.options:
            full_strength["UCI_LimitStrength"] = False
        if "Skill Level" in self._engine.options:
            full_strength["Skill Level"] = 20
        if threads > 0 and "Threads" in self._engine.options:
            opt = self._engine.options["Threads"]
            min_t = opt.min if opt.min is not None else 1
            max_t = opt.max if opt.max is not None else 64
            full_strength["Threads"] = max(min_t, min(max_t, threads))
        if full_strength:
            self._engine.configure(full_strength)

    def score_position(
        self, board: chess.Board, time_ms: int = 300, threads: int = 0
    ) -> Optional[PositionScore]:
        """Finds the two best moves and their scores (None if stopped too early)."""
        outcome = board.outcome()
        if outcome is not None:  # a finished game needs no search
            return PositionScore({chess.WHITE: MATE_SCORE, chess.BLACK: -MATE_SCORE, None: 0}[outcome.winner])
        if self._engine is None:
            self.start()
        self._use_full_strength(threads)
        analysis = self._engine.analysis(board, chess.engine.Limit(time=time_ms / 1000), multipv=2)
        with self._lock:
            self._active_analysis = analysis
        try:
            analysis.wait()
        finally:
            with self._lock:
                self._active_analysis = None
        lines = [info for info in analysis.multipv if info.get("pv") and "score" in info]
        if not lines:
            return None
        scores = [info["score"].white().score(mate_score=MATE_SCORE) for info in lines]
        return PositionScore(scores[0], lines[0]["pv"][0].uci(), scores[1] if len(scores) > 1 else None)

    def analyze_lines(
        self,
        board: chess.Board,
        time_ms: int = 5000,
        multipv: int = 3,
        threads: int = 0,
        on_update: Optional[Callable[[list[dict[str, Any]]], None]] = None,
    ) -> Optional[list[dict[str, Any]]]:
        self._cancelled = False  # before start(): a cancel while Stockfish loads must count
        if self._engine is None:
            self.start()

        self._use_full_strength(threads)
        seconds = max(0.1, time_ms / 1000)
        analysis = self._engine.analysis(board, chess.engine.Limit(time=seconds), multipv=multipv)
        with self._lock:
            self._active_analysis = analysis

        latest: list[dict[str, Any]] = []
        expected = min(multipv, sum(1 for _ in board.legal_moves))
        deadline = time.monotonic() + seconds
        try:
            while time.monotonic() < deadline:
                if self._cancelled:
                    analysis.stop()
                    return None
                if expected == 0:
                    break
                infos = [info for info in analysis.multipv if info.get("pv")]
                latest = lines_from_infos(board, infos)
                if on_update is not None and latest:
                    on_update(latest)
                time.sleep(0.25)
        finally:
            with self._lock:
                self._active_analysis = None
            try:
                analysis.stop()
            except Exception as exc:
                logger.debug("Ignored stop after analysis: %s", exc)

        if self._cancelled:
            return None
        return latest
