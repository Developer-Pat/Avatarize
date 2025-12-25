"""
Comprehensive Test Suite for Avatarize

This module provides comprehensive test coverage for all major
Avatarize functionality including edge cases and error scenarios.
"""

import pytest
import tempfile
import os
from pathlib import Path
from PIL import Image
import io

from avatarize.core import AvatarCreator
from avatarize.core.async_creator import AsyncAvatarCreator
from avatarize.database import DatabaseAdapterFactory
from avatarize.database.models import Avatar, AvatarVariant, AvatarCollection
from avatarize.importers.file_importer import FileImporter
from avatarize.exporters.file_exporter import FileExporter
from avatarize.utils.image_utils import ImageUtils
from avatarize.utils.hash_utils import HashUtils
from avatarize.utils.duplicate_detector import DuplicateDetector


class TestAvatarCreator:
    """Comprehensive tests for AvatarCreator."""
    
    @pytest.fixture
    def test_image(self):
        """Create a test image for testing."""
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            # Create a simple test image
            img = Image.new('RGB', (100, 100), color='red')
            img.save(f.name, format='JPEG', quality=90)
            yield f.name
            Path(f.name).unlink()
    
    @pytest.fixture
    def test_image_png(self):
        """Create a test PNG image with transparency."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            img = Image.new('RGBA', (100, 100), color=(255, 0, 0, 128))
            img.save(f.name, format='PNG')
            yield f.name
            Path(f.name).unlink()
    
    def test_avatar_creator_initialization(self):
        """Test AvatarCreator initialization with various parameters."""
        # Test default initialization
        creator = AvatarCreator()
        assert creator.output_format == 'JPEG'
        assert creator.quality == 85
        assert creator.optimize is True
        
        # Test custom initialization
        custom_sizes = {'custom': (200, 200)}
        creator = AvatarCreator(
            sizes=custom_sizes,
            output_format='PNG',
            quality=95,
            optimize=False
        )
        assert creator.sizes == custom_sizes
        assert creator.output_format == 'PNG'
        assert creator.quality == 95
        assert creator.optimize is False
    
    def test_avatar_creator_invalid_parameters(self):
        """Test AvatarCreator with invalid parameters."""
        # Test invalid format
        with pytest.raises(ValueError, match="Unsupported format"):
            AvatarCreator(output_format='INVALID')
        
        # Test invalid JPEG quality
        with pytest.raises(ValueError, match="Quality must be between"):
            AvatarCreator(output_format='JPEG', quality=0)
        
        with pytest.raises(ValueError, match="Quality must be between"):
            AvatarCreator(output_format='JPEG', quality=101)
    
    def test_create_variants_basic(self, test_image):
        """Test basic avatar variant creation."""
        creator = AvatarCreator()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            variants, source_hash = creator.create_variants(test_image, temp_dir)
            
            # Check that variants were created
            assert isinstance(variants, dict)
            assert len(variants) == len(creator.sizes)
            assert source_hash is not None
            
            # Check that files were created
            output_path = Path(temp_dir)
            files = list(output_path.glob("avatar_*"))
            assert len(files) == len(creator.sizes)
            
            # Check variant content
            for size_name, variant_bytes in variants.items():
                assert isinstance(variant_bytes, bytes)
                assert len(variant_bytes) > 0
                
                # Verify it's a valid image
                img = Image.open(io.BytesIO(variant_bytes))
                assert img.size == creator.sizes[size_name]
    
    def test_create_variants_different_formats(self, test_image):
        """Test avatar creation with different formats."""
        formats = ['JPEG', 'PNG', 'WEBP']
        
        for format_name in formats:
            creator = AvatarCreator(output_format=format_name)
            variants, source_hash = creator.create_variants(test_image)
            
            for size_name, variant_bytes in variants.items():
                img = Image.open(io.BytesIO(variant_bytes))
                # Note: PIL might report different format names
                assert img is not None
    
    def test_create_variants_nonexistent_file(self):
        """Test avatar creation with non-existent file."""
        creator = AvatarCreator()
        
        with pytest.raises(FileNotFoundError):
            creator.create_variants("nonexistent.jpg")
    
    def test_get_available_sizes(self):
        """Test getting available sizes."""
        creator = AvatarCreator()
        sizes = creator.get_available_sizes()
        
        expected_sizes = ['tiny', 'small', 'medium', 'large', 'xlarge', 'xxlarge', 'hd']
        assert sizes == expected_sizes
    
    def test_get_size_dimensions(self):
        """Test getting dimensions for specific sizes."""
        creator = AvatarCreator()
        
        assert creator.get_size_dimensions('tiny') == (16, 16)
        assert creator.get_size_dimensions('hd') == (1024, 1024)
        
        with pytest.raises(ValueError, match="Unknown size"):
            creator.get_size_dimensions('invalid_size')


class TestDatabaseOperations:
    """Comprehensive tests for database operations."""
    
    @pytest.fixture
    def test_db(self):
        """Create a test database."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
            yield db_path
            if os.path.exists(db_path):
                os.remove(db_path)
    
    def test_database_adapter_factory(self, test_db):
        """Test database adapter factory."""
        # Test SQLite adapter creation
        adapter = DatabaseAdapterFactory.create_adapter(test_db)
        assert adapter is not None
        
        # Test connection
        assert adapter.connect() is True
        
        # Test table creation
        adapter.ensure_tables()
        
        # Test disconnection
        adapter.disconnect()
    
    def test_database_operations_comprehensive(self, test_db):
        """Test comprehensive database operations."""
        db = DatabaseAdapterFactory.create_adapter(test_db)
        db.connect()
        db.ensure_tables()
        
        # Test saving avatar
        from datetime import datetime
        
        avatar = Avatar(
            original_filename="test.jpg",
            source_hash="test_hash_123",
            file_size=1024,
            created_at=datetime.now()
        )
        
        variants = [
            AvatarVariant(
                size_type="small",
                image_data=b"test_image_data",
                file_size=512,
                width=32,
                height=32,
                format="JPEG"
            )
        ]
        
        avatar_id = db.save_avatar(avatar, variants)
        assert avatar_id is not None
        
        # Test retrieving avatar
        collection = db.get_avatar(avatar_id)
        assert collection is not None
        assert collection.avatar.id == avatar_id
        assert len(collection.variants) == 1
        
        # Test finding avatar by hash
        found_avatar = db.find_avatar_by_hash("test_hash_123")
        assert found_avatar is not None
        
        # Test listing avatars
        avatars = db.list_avatars(limit=10)
        assert len(avatars) == 1
        
        # Test database statistics
        stats = db.get_database_stats()
        assert stats['total_avatars'] == 1
        assert stats['total_variants'] == 1
        
        # Test deleting avatar
        success = db.delete_avatar(avatar_id)
        assert success is True
        
        # Verify deletion
        collection_after_delete = db.get_avatar(avatar_id)
        assert collection_after_delete is None
        
        db.disconnect()


class TestImageUtils:
    """Comprehensive tests for image utilities."""
    
    def test_image_format_conversion(self):
        """Test image format conversion."""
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
    
    def test_image_optimization(self):
        """Test image optimization."""
        img = Image.new('RGB', (100, 100), color='green')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG', quality=95)
        original_bytes = img_bytes.getvalue()
        
        # Test optimization presets
        for preset in ['web', 'mobile', 'archive']:
            optimized = ImageUtils.optimize_image(original_bytes, 'JPEG', preset=preset)
            assert len(optimized) > 0
    
    def test_metadata_stripping(self):
        """Test metadata stripping."""
        img = Image.new('RGB', (50, 50), color='purple')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG', quality=90, exif=b'Test EXIF data')
        original_bytes = img_bytes.getvalue()
        
        stripped_bytes = ImageUtils.strip_metadata(original_bytes)
        assert len(stripped_bytes) > 0
        
        # Verify image is still valid
        stripped_img = Image.open(io.BytesIO(stripped_bytes))
        assert stripped_img.format == 'JPEG'


class TestHashUtils:
    """Comprehensive tests for hash utilities."""
    
    @pytest.fixture
    def test_image_file(self):
        """Create a test image file for hashing."""
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            img = Image.new('RGB', (50, 50), color='red')
            img.save(f.name, format='JPEG', quality=90)
            yield f.name
            Path(f.name).unlink()
    
    def test_file_hash_calculation(self, test_image_file):
        """Test file hash calculation."""
        hash_value = HashUtils.calculate_file_hash(test_image_file)
        assert isinstance(hash_value, str)
        assert len(hash_value) == 64  # SHA-256 is 64 characters
    
    def test_perceptual_hash_calculation(self, test_image_file):
        """Test perceptual hash calculation."""
        hash_value = HashUtils.calculate_perceptual_hash(test_image_file)
        assert isinstance(hash_value, str)
        assert len(hash_value) > 0
    
    def test_hash_comparison(self):
        """Test hash comparison."""
        # Same hashes should have high similarity
        similarity = HashUtils.compare_hashes("abc123", "abc123")
        assert similarity == 1.0
        
        # Different hashes should have low similarity
        similarity = HashUtils.compare_hashes("abc123", "def456")
        assert similarity < 1.0


class TestDuplicateDetector:
    """Comprehensive tests for duplicate detection."""
    
    @pytest.fixture
    def test_directory(self):
        """Create a test directory with duplicate images."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create identical images
            for i in range(3):
                img_path = Path(temp_dir) / f"image_{i}.jpg"
                img = Image.new('RGB', (50, 50), color='blue')
                img.save(img_path, format='JPEG', quality=90)
            
            # Create a different image
            different_path = Path(temp_dir) / "different.jpg"
            img = Image.new('RGB', (50, 50), color='red')
            img.save(different_path, format='JPEG', quality=90)
            
            yield temp_dir
    
    def test_duplicate_detection_by_hash(self, test_directory):
        """Test duplicate detection by hash."""
        detector = DuplicateDetector()
        duplicates = detector.detect_duplicates_by_hash(test_directory)
        
        # Should find one group of duplicates (the 3 identical images)
        assert len(duplicates) >= 1
        
        stats = detector.get_duplicate_statistics(duplicates)
        assert stats['total_groups'] >= 1
        assert stats['total_duplicate_files'] >= 3
    
    def test_duplicate_detection_by_perceptual_hash(self, test_directory):
        """Test duplicate detection by perceptual hash."""
        detector = DuplicateDetector()
        duplicates = detector.detect_duplicates_by_perceptual_hash(
            test_directory, similarity=0.9
        )
        
        # Should find similar images
        assert isinstance(duplicates, dict)
        
        stats = detector.get_duplicate_statistics(duplicates)
        assert isinstance(stats, dict)


class TestAsyncOperations:
    """Comprehensive tests for async operations."""
    
    @pytest.fixture
    def test_image(self):
        """Create a test image for async testing."""
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
            img = Image.new('RGB', (100, 100), color='green')
            img.save(f.name, format='JPEG', quality=90)
            yield f.name
            Path(f.name).unlink()
    
    @pytest.mark.asyncio
    async def test_async_avatar_creator(self, test_image):
        """Test async avatar creation."""
        async with AsyncAvatarCreator() as creator:
            variants, source_hash = await creator.create_variants_async(test_image)
            
            assert isinstance(variants, dict)
            assert len(variants) == len(creator.sizes)
            assert source_hash is not None
    
    @pytest.mark.asyncio
    async def test_async_batch_processing(self, test_image):
        """Test async batch processing."""
        # Create multiple test images
        test_images = [test_image]  # Using the same image for simplicity
        
        async with AsyncAvatarCreator() as creator:
            results = await creator.create_variants_batch_async(test_images)
            
            assert len(results) == len(test_images)
            for variants, source_hash in results:
                assert isinstance(variants, dict)
                assert source_hash is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])