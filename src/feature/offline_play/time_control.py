"""The time limits a game can be played with."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TimeControl:
    minutes: int  # 0 = no clock
    increment: int = 0  # seconds given back after each move

    @property
    def label(self) -> str:
        if self.minutes == 0:
            return "∞"
        if self.increment:
            return f"{self.minutes} | {self.increment}"
        return f"{self.minutes} phút"

    @property
    def hint(self) -> str:
        if self.minutes == 0:
            return "Không giới hạn thời gian"
        text = f"Mỗi bên {self.minutes} phút"
        if self.increment:
            text += f", cộng {self.increment} giây sau mỗi nước"
        return text


NO_CLOCK = TimeControl(0)

# Bullet 1, blitz 3-5, rapid 10-15
TIME_CONTROLS = (
    NO_CLOCK,
    TimeControl(1),
    TimeControl(3, 2),
    TimeControl(5),
    TimeControl(10),
    TimeControl(15, 10),
)
