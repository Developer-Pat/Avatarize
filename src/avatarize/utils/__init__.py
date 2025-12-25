"""
Utility functions and helpers for avatar processing.

This module provides common utilities for image manipulation,
hashing, progress tracking, and other shared functionality.
"""

from .image_utils import ImageUtils
from .hash_utils import HashUtils
from .duplicate_detector import DuplicateDetector
from .logging_config import LoggingConfig, ErrorHandler
from .progress_tracker import (
    ProgressTracker,
    AsyncProgressTracker,
    ProgressCallback,
    ConsoleProgressCallback,
    RichProgressCallback,
    track_progress,
    track_progress_async,
    create_progress_callback
)

__all__ = [
    "ImageUtils",
    "HashUtils",
    "DuplicateDetector",
    "LoggingConfig",
    "ErrorHandler",
    "ProgressTracker",
    "AsyncProgressTracker",
    "ProgressCallback",
    "ConsoleProgressCallback",
    "RichProgressCallback",
    "track_progress",
    "track_progress_async",
    "create_progress_callback"
]