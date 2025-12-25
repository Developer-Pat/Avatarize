"""
Core avatar creation and processing functionality.

This module contains the main classes for creating avatar variants
from source images and managing avatar data.
"""

from .creator import AvatarCreator
from .async_creator import AsyncAvatarCreator, create_avatar_variants_async, create_avatar_variants_batch_async
from .processor import ImageProcessor
from .variants import AvatarVariants

__all__ = [
    "AvatarCreator",
    "AsyncAvatarCreator",
    "create_avatar_variants_async",
    "create_avatar_variants_batch_async",
    "ImageProcessor",
    "AvatarVariants"
]