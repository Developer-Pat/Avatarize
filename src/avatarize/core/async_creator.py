"""
Async avatar creation logic.

This module contains the AsyncAvatarCreator class which provides
async methods for generating multiple avatar variants from source images.
"""

import asyncio
import hashlib
import io
from pathlib import Path
from typing import Dict, Tuple, Optional, List, Callable, Awaitable
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from .creator import AvatarCreator
from ..utils.image_utils import ImageUtils
from ..utils.hash_utils import HashUtils
from ..utils.progress_tracker import AsyncProgressTracker, ProgressUpdate


class AsyncAvatarCreator(AvatarCreator):
    """
    Async version of AvatarCreator with non-blocking operations.
    
    This class extends AvatarCreator to provide async methods for
    creating avatar variants, with support for progress tracking
    and concurrent processing.
    """
    
    def __init__(
        self,
        sizes: Optional[Dict[str, Tuple[int, int]]] = None,
        output_format: str = 'JPEG',
        quality: int = 85,
        optimize: bool = True,
        max_workers: int = 4
    ):
        """
        Initialize the AsyncAvatarCreator.
        
        Args:
            sizes: Dictionary mapping size names to dimensions.
                   Uses STANDARD_SIZES if None.
            output_format: Output image format ('JPEG', 'PNG', 'WEBP')
            quality: JPEG quality (1-100), ignored for PNG
            optimize: Whether to optimize the output image
            max_workers: Maximum number of worker threads for concurrent processing
        """
        super().__init__(sizes, output_format, quality, optimize)
        self.max_workers = max_workers
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
    
    async def create_variants_async(
        self,
        source_image_path: str,
        output_dir: Optional[str] = None,
        progress_callback: Optional[Callable[[ProgressUpdate], Awaitable[None]]] = None
    ) -> Dict[str, bytes]:
        """
        Create all avatar variants from source image asynchronously.
        
        Args:
            source_image_path: Path to source image file
            output_dir: Optional directory to save variants as files
            progress_callback: Async callback for progress updates
            
        Returns:
            Dictionary mapping size names to image bytes
        """
        source_path = Path(source_image_path)
        if not source_path.exists():
            raise FileNotFoundError(f"Source image not found: {source_image_path}")
        
        # Open and validate source image
        try:
            source_img = await self._run_in_executor(Image.open, source_image_path)
            await self._run_in_executor(source_img.verify)  # Verify file integrity
            source_img = await self._run_in_executor(Image.open, source_image_path)  # Reopen after verify
        except Exception as e:
            raise ValueError(f"Invalid image file: {e}")
        
        # Calculate source hash for deduplication
        source_hash = await self._run_in_executor(
            HashUtils.calculate_file_hash, source_image_path
        )
        
        # Create variants concurrently
        variants = {}
        size_names = list(self.sizes.keys())
        total_sizes = len(size_names)
        
        # Create progress tracker if callback provided
        if progress_callback:
            progress_tracker = AsyncProgressTracker(
                total=total_sizes,
                description="Creating avatar variants",
                unit="variants"
            )
        
        # Process variants concurrently
        tasks = []
        for size_name in size_names:
            task = self._create_variant_async(
                source_img, 
                self.sizes[size_name], 
                size_name,
                output_dir
            )
            tasks.append(task)
        
        # Wait for all variants to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results and update progress
        for i, (size_name, result) in enumerate(zip(size_names, results)):
            if isinstance(result, Exception):
                raise result
            variants[size_name] = result
            
            # Update progress
            if progress_callback:
                await progress_callback(ProgressUpdate(
                    current=i + 1,
                    total=total_sizes,
                    description=f"Created {size_name} variant",
                    unit="variants"
                ))
        
        return variants, source_hash
    
    async def _create_variant_async(
        self,
        source_img: Image.Image,
        size: Tuple[int, int],
        size_name: str,
        output_dir: Optional[str] = None
    ) -> bytes:
        """
        Create a single avatar variant asynchronously.
        
        Args:
            source_img: Source PIL Image object
            size: Target dimensions (width, height)
            size_name: Name of the size variant
            output_dir: Optional directory to save the variant
            
        Returns:
            Image bytes in the specified format
        """
        # Run the synchronous variant creation in executor
        variant_bytes = await self._run_in_executor(
            self._create_variant, source_img, size
        )
        
        # Save to file if output directory specified
        if output_dir:
            await self._run_in_executor(
                self._save_variant_to_file,
                variant_bytes, size_name, size, output_dir
            )
        
        return variant_bytes
    
    async def _run_in_executor(self, func: Callable, *args, **kwargs):
        """
        Run a synchronous function in thread pool executor.
        
        Args:
            func: Synchronous function to run
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor, 
            lambda: func(*args, **kwargs)
        )
    
    async def create_variants_batch_async(
        self,
        source_image_paths: List[str],
        output_dirs: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[ProgressUpdate], Awaitable[None]]] = None
    ) -> List[Dict[str, bytes]]:
        """
        Create avatar variants for multiple source images asynchronously.
        
        Args:
            source_image_paths: List of paths to source image files
            output_dirs: Optional list of output directories (one per source)
            progress_callback: Async callback for progress updates
            
        Returns:
            List of dictionaries mapping size names to image bytes
        """
        if output_dirs and len(output_dirs) != len(source_image_paths):
            raise ValueError("output_dirs must have same length as source_image_paths")
        
        total_images = len(source_image_paths)
        results = []
        
        # Create progress tracker if callback provided
        if progress_callback:
            progress_tracker = AsyncProgressTracker(
                total=total_images,
                description="Processing batch of images",
                unit="images"
            )
        
        # Process images concurrently
        tasks = []
        for i, source_path in enumerate(source_image_paths):
            output_dir = output_dirs[i] if output_dirs else None
            task = self.create_variants_async(source_path, output_dir)
            tasks.append(task)
        
        # Wait for all images to complete
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results and update progress
        for i, result in enumerate(batch_results):
            if isinstance(result, Exception):
                raise result
            results.append(result)
            
            # Update progress
            if progress_callback:
                await progress_callback(ProgressUpdate(
                    current=i + 1,
                    total=total_images,
                    description=f"Processed image {i + 1}/{total_images}",
                    unit="images"
                ))
        
        return results
    
    async def close(self):
        """Clean up resources."""
        self._executor.shutdown(wait=True)
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()


# Convenience functions for common async operations
async def create_avatar_variants_async(
    source_image_path: str,
    output_dir: Optional[str] = None,
    sizes: Optional[Dict[str, Tuple[int, int]]] = None,
    output_format: str = 'JPEG',
    quality: int = 85
) -> Dict[str, bytes]:
    """
    Convenience function to create avatar variants asynchronously.
    
    Args:
        source_image_path: Path to source image file
        output_dir: Optional directory to save variants
        sizes: Dictionary of size names to dimensions
        output_format: Output image format
        quality: JPEG quality
        
    Returns:
        Dictionary mapping size names to image bytes
    """
    async with AsyncAvatarCreator(
        sizes=sizes,
        output_format=output_format,
        quality=quality
    ) as creator:
        return await creator.create_variants_async(source_image_path, output_dir)


async def create_avatar_variants_batch_async(
    source_image_paths: List[str],
    output_dirs: Optional[List[str]] = None,
    sizes: Optional[Dict[str, Tuple[int, int]]] = None,
    output_format: str = 'JPEG',
    quality: int = 85
) -> List[Dict[str, bytes]]:
    """
    Convenience function to create avatar variants for multiple images asynchronously.
    
    Args:
        source_image_paths: List of paths to source image files
        output_dirs: Optional list of output directories
        sizes: Dictionary of size names to dimensions
        output_format: Output image format
        quality: JPEG quality
        
    Returns:
        List of dictionaries mapping size names to image bytes
    """
    async with AsyncAvatarCreator(
        sizes=sizes,
        output_format=output_format,
        quality=quality
    ) as creator:
        return await creator.create_variants_batch_async(
            source_image_paths, output_dirs
        )