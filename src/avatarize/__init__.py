"""
Avatarize - A Python package for managing and generating avatars.

This package provides tools for creating, manipulating, and managing
avatar images and data with database portability.
"""

from .core import AvatarCreator
from .utils import ImageUtils, HashUtils

__version__ = "0.1.0"
__all__ = ["AvatarCreator", "ImageUtils", "HashUtils"]

def main() -> None:
    """Main entry point for the CLI interface."""
    from .cli import main as cli_main
    cli_main()
