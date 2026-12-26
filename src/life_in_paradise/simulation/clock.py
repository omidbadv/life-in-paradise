"""Small deterministic clock for the simulation core."""

from dataclasses import dataclass


@dataclass
class SimulationClock:
    """Tracks in-world elapsed minutes independently of real time."""

    elapsed_minutes: int = 0

    def advance(self, minutes: int) -> int:
        """Advance the clock and return the new elapsed-minute count."""
        if isinstance(minutes, bool) or not isinstance(minutes, int):
            raise TypeError("minutes must be an integer")
        if minutes < 0:
            raise ValueError("minutes cannot be negative")
        self.elapsed_minutes += minutes
        return self.elapsed_minutes

    @property
    def day(self) -> int:
        """One-based in-world day number."""
        return self.elapsed_minutes // 1440 + 1

    @property
    def minute_of_day(self) -> int:
        """Minutes elapsed since the start of the current in-world day."""
        return self.elapsed_minutes % 1440

    @property
    def time_label(self) -> str:
        hour, minute = divmod(self.minute_of_day, 60)
        return f"{hour:02d}:{minute:02d}"
