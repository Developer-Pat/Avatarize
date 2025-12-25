"""
Progress tracking and reporting utilities.

This module provides classes for tracking progress of operations
and displaying progress bars in the CLI.
"""

import asyncio
import time
from typing import Callable, Optional, Dict, Any
from dataclasses import dataclass
from contextlib import contextmanager
from abc import ABC, abstractmethod


@dataclass
class ProgressUpdate:
    """Data class for progress updates."""
    current: int
    total: int
    description: str
    unit: str = "items"
    speed: Optional[float] = None
    eta: Optional[float] = None


class ProgressCallback(ABC):
    """Abstract base class for progress callbacks."""
    
    @abstractmethod
    def update(self, progress: ProgressUpdate) -> None:
        """Update progress with current status."""
        pass
    
    @abstractmethod
    def complete(self) -> None:
        """Mark progress as complete."""
        pass
    
    @abstractmethod
    def error(self, message: str) -> None:
        """Report an error during progress."""
        pass


class ConsoleProgressCallback(ProgressCallback):
    """Simple console-based progress callback."""
    
    def __init__(self):
        self.start_time = time.time()
        self.last_update = self.start_time
    
    def update(self, progress: ProgressUpdate) -> None:
        """Update progress with current status."""
        elapsed = time.time() - self.start_time
        percentage = (progress.current / progress.total) * 100 if progress.total > 0 else 0
        
        # Calculate speed and ETA
        if elapsed > 0:
            speed = progress.current / elapsed
            eta = (progress.total - progress.current) / speed if speed > 0 else 0
        else:
            speed = 0
            eta = 0
        
        print(f"\r{progress.description}: {progress.current}/{progress.total} "
              f"({percentage:.1f}%) - {speed:.1f} {progress.unit}/s - ETA: {eta:.1f}s", 
              end="", flush=True)
        self.last_update = time.time()
    
    def complete(self) -> None:
        """Mark progress as complete."""
        elapsed = time.time() - self.start_time
        print(f"\nCompleted in {elapsed:.2f}s")
    
    def error(self, message: str) -> None:
        """Report an error during progress."""
        print(f"\nError: {message}")


class RichProgressCallback(ProgressCallback):
    """Rich library-based progress callback with progress bars."""
    
    def __init__(self):
        try:
            from rich.progress import Progress, TextColumn, BarColumn, TaskProgressColumn
            from rich.progress import TimeRemainingColumn, TransferSpeedColumn
            from rich.console import Console
            
            self.console = Console()
            self.progress = Progress(
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                TimeRemainingColumn(),
                TransferSpeedColumn(),
                console=self.console
            )
            self.task_id = None
            self._started = False
        except ImportError:
            raise ImportError("Rich library is required for RichProgressCallback")
    
    def update(self, progress: ProgressUpdate) -> None:
        """Update progress with current status."""
        if not self._started:
            self.progress.start()
            self._started = True
        
        if self.task_id is None:
            self.task_id = self.progress.add_task(
                progress.description,
                total=progress.total
            )
        
        self.progress.update(
            self.task_id,
            completed=progress.current,
            description=progress.description
        )
    
    def complete(self) -> None:
        """Mark progress as complete."""
        if self._started:
            self.progress.stop()
    
    def error(self, message: str) -> None:
        """Report an error during progress."""
        if self._started:
            self.progress.stop()
        self.console.print(f"[red]Error: {message}[/red]")


class ProgressTracker:
    """
    Main progress tracking class.
    
    This class tracks progress of operations and provides callbacks
    for updating progress displays.
    """
    
    def __init__(
        self,
        total: int,
        description: str = "Processing",
        unit: str = "items",
        callback: Optional[ProgressCallback] = None
    ):
        self.total = total
        self.current = 0
        self.description = description
        self.unit = unit
        self.callback = callback or ConsoleProgressCallback()
        self.start_time = time.time()
        self.last_update_time = self.start_time
    
    def update(self, increment: int = 1, description: Optional[str] = None) -> None:
        """Update progress by increment."""
        self.current += increment
        if self.current > self.total:
            self.current = self.total
        
        # Calculate speed and ETA
        elapsed = time.time() - self.start_time
        if elapsed > 0:
            speed = self.current / elapsed
            eta = (self.total - self.current) / speed if speed > 0 else 0
        else:
            speed = 0
            eta = 0
        
        # Update description if provided
        current_description = description or self.description
        
        progress_update = ProgressUpdate(
            current=self.current,
            total=self.total,
            description=current_description,
            unit=self.unit,
            speed=speed,
            eta=eta
        )
        
        self.callback.update(progress_update)
        self.last_update_time = time.time()
    
    def complete(self) -> None:
        """Mark progress as complete."""
        self.current = self.total
        self.callback.complete()
    
    def error(self, message: str) -> None:
        """Report an error."""
        self.callback.error(message)
    
    @property
    def percentage(self) -> float:
        """Get current progress percentage."""
        return (self.current / self.total) * 100 if self.total > 0 else 0
    
    @property
    def elapsed_time(self) -> float:
        """Get elapsed time in seconds."""
        return time.time() - self.start_time


class AsyncProgressTracker(ProgressTracker):
    """Async version of ProgressTracker."""
    
    async def update_async(self, increment: int = 1, description: Optional[str] = None) -> None:
        """Async version of update method."""
        self.update(increment, description)
        await asyncio.sleep(0)  # Yield control to event loop
    
    async def complete_async(self) -> None:
        """Async version of complete method."""
        self.complete()
        await asyncio.sleep(0)


@contextmanager
def track_progress(total: int, description: str = "Processing", unit: str = "items"):
    """
    Context manager for tracking progress.
    
    Usage:
        with track_progress(100, "Processing images") as tracker:
            for i in range(100):
                # Process item
                tracker.update()
    """
    tracker = ProgressTracker(total, description, unit)
    try:
        yield tracker
        tracker.complete()
    except Exception as e:
        tracker.error(str(e))
        raise


async def track_progress_async(total: int, description: str = "Processing", unit: str = "items"):
    """
    Async context manager for tracking progress.
    
    Usage:
        async with track_progress_async(100, "Processing images") as tracker:
            for i in range(100):
                # Process item
                await tracker.update_async()
    """
    tracker = AsyncProgressTracker(total, description, unit)
    try:
        yield tracker
        await tracker.complete_async()
    except Exception as e:
        tracker.error(str(e))
        raise


def create_progress_callback(use_rich: bool = True) -> ProgressCallback:
    """
    Create a progress callback instance.
    
    Args:
        use_rich: Whether to use Rich library for enhanced display
        
    Returns:
        ProgressCallback instance
    """
    if use_rich:
        try:
            return RichProgressCallback()
        except ImportError:
            print("Rich library not available, falling back to console progress")
            return ConsoleProgressCallback()
    else:
        return ConsoleProgressCallback()