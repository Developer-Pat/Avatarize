"""
Test suite for Phase 3: Advanced Features.

This module tests the async operations, additional image formats,
advanced optimization, progress tracking, and other Phase 3 features.
"""

import asyncio
import tempfile
import io
import pytest
from pathlib import Path
from PIL import Image

from src.avatarize.core.async_creator import AsyncAvatarCreator, create_avatar_variants_async
from src.avatarize.utils.progress_tracker import (
    ProgressTracker, AsyncProgressTracker, ConsoleProgressCallback, track_progress, ProgressUpdate
)
from src.avatarize.utils.image_utils import ImageUtils


class TestAsyncOperations:
    """Test async avatar creation operations."""
    
    @pytest.fixture
    def test_image(self):
        """Create a test image for testing."""
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            # Create a simple test image
            img = Image.new('RGB', (100, 100), color='red')
            img.save(f.name, format='JPEG', quality=90)
            yield f.name
            Path(f.name).unlink()
    
    @pytest.mark.asyncio
    async def test_async_avatar_creator_basic(self, test_image):
        """Test basic async avatar creation."""
        async with AsyncAvatarCreator() as creator:
            variants, source_hash = await creator.create_variants_async(test_image)
            
            assert isinstance(variants, dict)
            assert len(variants) == len(creator.sizes)
            assert source_hash is not None
            
            # Check that all variants were created
            for size_name, variant_bytes in variants.items():
                assert isinstance(variant_bytes, bytes)
                assert len(variant_bytes) > 0
    
    @pytest.mark.asyncio
    async def test_async_avatar_creator_with_output_dir(self, test_image):
        """Test async avatar creation with output directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            async with AsyncAvatarCreator() as creator:
                variants, source_hash = await creator.create_variants_async(
                    test_image, output_dir=temp_dir
                )
                
                # Check that files were created
                output_path = Path(temp_dir)
                files = list(output_path.glob("avatar_*"))
                assert len(files) == len(creator.sizes)
    
    @pytest.mark.asyncio
    async def test_async_batch_processing(self, test_image):
        """Test async batch processing of multiple images."""
        # Create multiple test images
        test_images = []
        for i in range(3):
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
                img = Image.new('RGB', (100, 100), color=f'rgb({i*80}, {i*80}, {i*80})')
                img.save(f.name, format='JPEG', quality=90)
                test_images.append(f.name)
        
        try:
            async with AsyncAvatarCreator() as creator:
                results = await creator.create_variants_batch_async(test_images)
                
                assert len(results) == len(test_images)
                for variants, source_hash in results:
                    assert isinstance(variants, dict)
                    assert source_hash is not None
        finally:
            # Clean up test images
            for img_path in test_images:
                Path(img_path).unlink()
    
    @pytest.mark.asyncio
    async def test_convenience_functions(self, test_image):
        """Test convenience async functions."""
        variants, source_hash = await create_avatar_variants_async(test_image)
        
        assert isinstance(variants, dict)
        assert len(variants) > 0
        assert source_hash is not None


class TestProgressTracking:
    """Test progress tracking functionality."""
    
    def test_progress_tracker_basic(self):
        """Test basic progress tracking."""
        tracker = ProgressTracker(total=100, description="Test progress")
        
        assert tracker.current == 0
        assert tracker.total == 100
        assert tracker.percentage == 0.0
        
        tracker.update(50)
        assert tracker.current == 50
        assert tracker.percentage == 50.0
        
        tracker.complete()
        assert tracker.current == 100
        assert tracker.percentage == 100.0
    
    def test_progress_tracker_context_manager(self):
        """Test progress tracker as context manager."""
        with track_progress(10, "Testing") as tracker:
            for i in range(10):
                tracker.update()
        
        assert tracker.current == 10
        assert tracker.percentage == 100.0
    
    @pytest.mark.asyncio
    async def test_async_progress_tracker(self):
        """Test async progress tracking."""
        tracker = AsyncProgressTracker(total=5, description="Async test")
        
        for i in range(5):
            await tracker.update_async()
        
        await tracker.complete_async()
        assert tracker.current == 5
        assert tracker.percentage == 100.0
    
    def test_console_progress_callback(self):
        """Test console progress callback."""
        callback = ConsoleProgressCallback()
        
        # This should not raise any exceptions
        callback.update(ProgressUpdate(current=5, total=10, description="Test"))
        callback.complete()
        callback.error("Test error")


class TestAdvancedImageFormats:
    """Test advanced image format support."""
    
    def test_webp_format_support(self):
        """Test WebP format support."""
        # Create test image
        img = Image.new('RGB', (50, 50), color='blue')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        original_bytes = img_bytes.getvalue()
        
        # Convert to WebP
        webp_bytes = ImageUtils.convert_image_format(original_bytes, 'WEBP', quality=80)
        assert len(webp_bytes) > 0
        
        # Verify it's valid WebP
        webp_img = Image.open(io.BytesIO(webp_bytes))
        assert webp_img.format == 'WEBP'
    
    def test_png_format_with_transparency(self):
        """Test PNG format with transparency support."""
        # Create test image with transparency
        img = Image.new('RGBA', (50, 50), color=(255, 0, 0, 128))  # Semi-transparent red
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        original_bytes = img_bytes.getvalue()
        
        # Convert using our utility
        png_bytes = ImageUtils.convert_image_format(original_bytes, 'PNG')
        assert len(png_bytes) > 0
        
        # Verify transparency is preserved
        png_img = Image.open(io.BytesIO(png_bytes))
        assert png_img.format == 'PNG'
        assert png_img.mode == 'RGBA'
    
    def test_format_info(self):
        """Test format information retrieval."""
        jpeg_info = ImageUtils.get_format_info('JPEG')
        assert jpeg_info['supports_alpha'] is False
        assert '.jpg' in jpeg_info['extensions']
        
        png_info = ImageUtils.get_format_info('PNG')
        assert png_info['supports_alpha'] is True
        
        webp_info = ImageUtils.get_format_info('WEBP')
        assert webp_info['supports_animation'] is True


class TestAdvancedOptimization:
    """Test advanced optimization features."""
    
    def test_optimization_presets(self):
        """Test optimization presets."""
        # Create test image
        img = Image.new('RGB', (100, 100), color='green')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG', quality=95)
        original_bytes = img_bytes.getvalue()
        
        # Test web preset
        web_optimized = ImageUtils.optimize_image(original_bytes, 'JPEG', preset='web')
        assert len(web_optimized) > 0
        
        # Test mobile preset
        mobile_optimized = ImageUtils.optimize_image(original_bytes, 'JPEG', preset='mobile')
        assert len(mobile_optimized) > 0
        
        # Test archive preset
        archive_optimized = ImageUtils.optimize_image(original_bytes, 'JPEG', preset='archive')
        assert len(archive_optimized) > 0
        
        # Verify file size reduction (mobile should be smallest)
        web_size = len(web_optimized)
        mobile_size = len(mobile_optimized)
        archive_size = len(archive_optimized)
        
        # Mobile preset should produce smallest files
        assert mobile_size <= web_size
        assert mobile_size <= archive_size
    
    def test_file_size_reduction_calculation(self):
        """Test file size reduction calculation."""
        # Create test images with different qualities
        img = Image.new('RGB', (100, 100), color='yellow')
        
        # High quality (larger file)
        high_quality_bytes = io.BytesIO()
        img.save(high_quality_bytes, format='JPEG', quality=95)
        high_quality = high_quality_bytes.getvalue()
        
        # Low quality (smaller file)
        low_quality_bytes = io.BytesIO()
        img.save(low_quality_bytes, format='JPEG', quality=50)
        low_quality = low_quality_bytes.getvalue()
        
        # Calculate reduction
        stats = ImageUtils.get_file_size_reduction(high_quality, low_quality)
        
        assert stats['original_size'] == len(high_quality)
        assert stats['optimized_size'] == len(low_quality)
        assert stats['reduction_bytes'] > 0
        assert stats['reduction_percent'] > 0
        assert stats['compression_ratio'] > 1.0
    
    def test_metadata_stripping(self):
        """Test metadata stripping functionality."""
        # Create test image with metadata
        img = Image.new('RGB', (50, 50), color='purple')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG', quality=90, exif=b'Test EXIF data')
        original_bytes = img_bytes.getvalue()
        
        # Strip metadata
        stripped_bytes = ImageUtils.strip_metadata(original_bytes)
        assert len(stripped_bytes) > 0
        
        # Verify image is still valid
        stripped_img = Image.open(io.BytesIO(stripped_bytes))
        assert stripped_img.format == 'JPEG'
    
    def test_recommended_format_selection(self):
        """Test recommended format selection."""
        # Test web use case
        web_format = ImageUtils.get_recommended_format('web')
        assert web_format in ['JPEG', 'WEBP']
        
        # Test mobile use case with transparency
        mobile_transparent = ImageUtils.get_recommended_format('mobile', require_transparency=True)
        assert mobile_transparent == 'WEBP'
        
        # Test archive use case
        archive_format = ImageUtils.get_recommended_format('archive')
        assert archive_format in ['PNG', 'JPEG']


class TestIntegration:
    """Integration tests for Phase 3 features."""
    
    @pytest.fixture
    def test_image(self):
        """Create a test image for testing."""
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            # Create a simple test image
            img = Image.new('RGB', (100, 100), color='red')
            img.save(f.name, format='JPEG', quality=90)
            yield f.name
            Path(f.name).unlink()
    
    @pytest.mark.asyncio
    async def test_async_with_progress_tracking(self, test_image):
        """Test async operations with progress tracking."""
        progress_updates = []
        
        async def progress_callback(update):
            progress_updates.append(update)
        
        async with AsyncAvatarCreator() as creator:
            variants, source_hash = await creator.create_variants_async(
                test_image, progress_callback=progress_callback
            )
        
        # Should have received progress updates for each variant
        assert len(progress_updates) == len(creator.sizes)
        for update in progress_updates:
            assert update.current > 0
            assert update.total == len(creator.sizes)
    
    def test_optimization_with_async_creator(self, test_image):
        """Test optimization features with async creator."""
        # This test verifies that the async creator can use advanced optimization
        async def test_optimization():
            async with AsyncAvatarCreator(
                output_format='WEBP',
                quality=75,
                optimize=True
            ) as creator:
                variants, source_hash = await creator.create_variants_async(test_image)
                
                # All variants should be in WebP format
                for size_name, variant_bytes in variants.items():
                    img = Image.open(io.BytesIO(variant_bytes))
                    assert img.format == 'WEBP'
        
        # Run the async test
        asyncio.run(test_optimization())


if __name__ == "__main__":
    pytest.main([__file__, "-v"])