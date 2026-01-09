import logging
import threading
from dataclasses import dataclass
from typing import Callable

from rich.console import Group
from rich.live import Live
from rich.progress import (
    BarColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.rule import Rule
from rich.text import Text

from .console import console

logger = logging.getLogger("streamrip")


class ProgressManager:
    def __init__(self):
        self._lock = threading.Lock()
        self.started = False
        
        # Tracks in GREEN
        self.progress = Progress(
            TextColumn("[green]{task.description}"),
            BarColumn(bar_width=None),
            "[progress.percentage]{task.percentage:>3.1f}%",
            "•",
            TransferSpeedColumn(),
            "•",
            TimeRemainingColumn(),
            console=console,
        )

        self.task_titles = []
        self.completed_count = 0
        
        # Title with "Downloading" in cyan
        self.prefix = Text.assemble(("Downloading ", "bold cyan"), overflow="ellipsis")
        self._text_cache = self.gen_title_text()
        
        # Live with auto_refresh
        self.live = Live(
            Group(self._text_cache, self.progress),
            console=console,
            refresh_per_second=10,
            transient=False  # ← Don't clear on finish
        )

    def get_callback(self, total: int, desc: str):
        with self._lock:
            if not self.started:
                try:
                    self.live.start()
                    self.started = True
                except Exception as e:
                    logger.debug(f"Failed to start Live display: {e}")

        task = self.progress.add_task(desc, total=total)

        def _callback_update(x: int):
            try:
                # Only update progress, not the full Live display
                self.progress.update(task, advance=x)
            except Exception as e:
                logger.debug(f"Progress update failed: {e}")

        def _callback_done():
            try:
                # Hide and remove completed task
                self.progress.update(task, visible=False)
                self.progress.remove_task(task)
                with self._lock:
                    self.completed_count += 1
            except Exception as e:
                logger.debug(f"Progress task completion cleanup failed: {e}")

        return Handle(_callback_update, _callback_done)

    def cleanup(self):
        with self._lock:
            if self.started:
                try:
                    self.live.stop()
                    self.started = False
                except Exception as e:
                    logger.debug(f"Failed to stop Live display: {e}")

    def add_title(self, title: str):
        title = title.strip()
        if not title:
            return

        with self._lock:
            if title not in self.task_titles:
                self.task_titles.append(title)
                self._text_cache = self.gen_title_text()
                
                # Update Live only when title changes
                if self.started:
                    try:
                        self.live.update(Group(self._text_cache, self.progress))
                    except Exception as e:
                        logger.debug(f"Live update (add_title) failed: {e}")

    def remove_title(self, title: str):
        title = title.strip()
        with self._lock:
            if title in self.task_titles:
                self.task_titles.remove(title)
                self._text_cache = self.gen_title_text()
                
                # Update Live only when title changes
                if self.started:
                    try:
                        self.live.update(Group(self._text_cache, self.progress))
                    except Exception as e:
                        logger.debug(f"Live update (remove_title) failed: {e}")

    def gen_title_text(self) -> Rule:
        """Generates title with horizontal line."""
        titles = ", ".join(self.task_titles[:3])
        if len(self.task_titles) > 3:
            titles += "..."
        
        # Album title in WHITE
        title_text = Text.assemble(
            ("Downloading ", "bold cyan"),
            (titles, "bold white"),
            overflow="ellipsis"
        )
        
        return Rule(title_text, style="dim")

    def get_title_text(self) -> Rule:
        return self._text_cache


@dataclass(slots=True)
class Handle:
    update: Callable[[int], None]
    done: Callable[[], None]

    def __enter__(self):
        return self.update

    def __exit__(self, *_):
        self.done()


# Global instance
_p = ProgressManager()


def get_progress_callback(enabled: bool, total: int, desc: str) -> Handle:
    global _p
    if not enabled:
        return Handle(lambda _: None, lambda: None)
    return _p.get_callback(total, desc)


def add_title(title: str):
    global _p
    _p.add_title(title)


def remove_title(title: str):
    global _p
    _p.remove_title(title)


def clear_progress():
    global _p
    _p.cleanup()