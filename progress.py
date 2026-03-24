"""Simple terminal progress bar using only stdlib."""

import sys


class ProgressBar:
    """Renders a text-based progress bar to stderr.

    Parameters
    ----------
    total : int
        Total number of items to process.
    bar_length : int
        Character width of the bar (default 30).
    """

    def __init__(self, total: int, bar_length: int = 30) -> None:
        self.total = max(total, 1)  # avoid division by zero
        self.bar_length = bar_length
        self.current = 0

    def update(self, step: int = 1) -> None:
        """Advance the progress bar by *step* items and redraw."""
        self.current = min(self.current + step, self.total)
        self._draw()

    def _draw(self) -> None:
        fraction = self.current / self.total
        filled = int(self.bar_length * fraction)
        bar = "#" * filled + "-" * (self.bar_length - filled)
        pct = fraction * 100
        sys.stderr.write(
            f"\r  Processing: [{bar}] {pct:5.1f}% ({self.current}/{self.total})"
        )
        sys.stderr.flush()
        if self.current >= self.total:
            sys.stderr.write("\n")
            sys.stderr.flush()
