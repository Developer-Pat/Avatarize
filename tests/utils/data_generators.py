"""
Test data generators for PostgreSQL testing.

This module provides utilities for generating realistic test data
for avatar images, metadata, database operations, and advanced
testing scenarios for Phase 3 requirements.
"""

import io
import hashlib
import random
import string
import logging
from typing import Dict, List, Any, Optional, Tuple, Callable
from datetime import datetime, timedelta
from PIL import Image
import numpy as np

from src.avatarize.database.models import Avatar, AvatarVariant, AvatarMetadata, AvatarCollection
from src.avatarize.utils.hash_utils import HashUtils
from docker.test_config import TestSettings


logger = logging.getLogger(__name__)


class TestImageGenerator:
    """Generate test images for avatar testing."""
    
    def __init__(self):
        self.colors = ['red', 'green', 'blue', 'yellow', 'purple', 'orange', 'pink', 'brown']
        self.formats = TestSettings.TEST_FORMATS
        self.sizes = TestSettings.TEST_IMAGE_SIZES
    
    def generate_test_image(self, width: int = 100, height: int = 100, 
                          color: Optional[str] = None, format: str = 'JPEG') -> bytes:
        """
        Generate a test image with specified parameters.
        
        Args:
            width: Image width
            height: Image height
            color: Background color (random if None)
            format: Image format (JPEG, PNG, WEBP)
        
        Returns:
            Image bytes
        """
        # Generate random color if not specified
        if color is None:
            color = random.choice(self.colors)
        
        # Create image
        img = Image.new('RGB', (width, height), color)
        
        # Convert to bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format=format, quality=90)
        
        return img_bytes.getvalue()
    
    def generate_variant_images(self, source_image: bytes, sizes: Optional[List[int]] = None) -> Dict[str, bytes]:
        """
        Generate variant images from source image.
        
        Args:
            source_image: Source image bytes
            sizes: List of sizes to generate (default: TestSettings.TEST_IMAGE_SIZES)
        
        Returns:
            Dictionary mapping size names to image bytes
        """
        if sizes is None:
            sizes = self.sizes
        
        variants = {}
        source_img = Image.open(io.BytesIO(source_image))
        
        for size in sizes:
            # Resize image
            resized_img = source_img.resize((size, size), Image.Resampling.LANCZOS)
            
            # Convert to bytes
            img_bytes = io.BytesIO()
            resized_img.save(img_bytes, format='JPEG', quality=85)
            
            variants[f"{size}x{size}"] = img_bytes.getvalue()
        
        return variants
    
    def generate_random_image_sequence(self, count: int = 5) -> List[bytes]:
        """
        Generate a sequence of random test images.
        
        Args:
            count: Number of images to generate
        
        Returns:
            List of image bytes
        """
        images = []
        for i in range(count):
            width = random.choice([64, 128, 256, 512])
            height = width  # Square images
            color = random.choice(self.colors)
            format = random.choice(self.formats)
            
            image = self.generate_test_image(width, height, color, format)
            images.append(image)
        
        return images


class TestAvatarGenerator:
    """Generate test avatar data for database testing."""
    
    def __init__(self):
        self.image_generator = TestImageGenerator()
        self.names = ['alice', 'bob', 'charlie', 'diana', 'eve', 'frank', 'grace', 'henry']
        self.extensions = ['.jpg', '.jpeg', '.png', '.webp', '.gif']
    
    def generate_avatar(self, name: Optional[str] = None, image: Optional[bytes] = None) -> Avatar:
        """
        Generate a test avatar instance.
        
        Args:
            name: Avatar name (random if None)
            image: Source image bytes (random if None)
        
        Returns:
            Avatar instance
        """
        if name is None:
            name = f"{random.choice(self.names)}_{random.randint(1000, 9999)}"
        
        if image is None:
            image = self.image_generator.generate_test_image()
        
        # Generate hash
        source_hash = HashUtils.generate_sha256_hash(image)
        
        # Create filename
        extension = random.choice(self.extensions)
        filename = f"{name}{extension}"
        
        return Avatar(
            original_filename=filename,
            source_image_hash=source_hash,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    def generate_avatar_variants(self, avatar_id: int, source_image: bytes, 
                               sizes: Optional[List[int]] = None) -> List[AvatarVariant]:
        """
        Generate avatar variants from source image.
        
        Args:
            avatar_id: Avatar ID
            source_image: Source image bytes
            sizes: List of sizes to generate
        
        Returns:
            List of AvatarVariant instances
        """
        if sizes is None:
            sizes = TestSettings.TEST_IMAGE_SIZES
        
        variants = []
        variant_images = self.image_generator.generate_variant_images(source_image, sizes)
        
        for size_name, image_data in variant_images.items():
            width = height = int(size_name.split('x')[0])
            file_size = len(image_data)
            
            variant = AvatarVariant(
                avatar_id=avatar_id,
                size_type=size_name,
                width=width,
                height=height,
                image_data=image_data,
                file_size=file_size,
                format='JPEG'  # All variants are JPEG for simplicity
            )
            variants.append(variant)
        
        return variants
    
    def generate_avatar_metadata(self, avatar_id: int, count: int = 3) -> List[AvatarMetadata]:
        """
        Generate random metadata for avatar.
        
        Args:
            avatar_id: Avatar ID
            count: Number of metadata entries to generate
        
        Returns:
            List of AvatarMetadata instances
        """
        metadata_keys = [
            'author', 'description', 'tags', 'category', 'license',
            'created_with', 'source_url', 'color_palette', 'orientation'
        ]
        
        metadata_values = {
            'author': ['AI Generator', 'User Upload', 'System Generated', 'Manual Creation'],
            'description': ['Profile picture', 'Avatar image', 'User icon', 'Profile avatar'],
            'tags': ['avatar', 'profile', 'user', 'image', 'picture'],
            'category': ['personal', 'professional', 'social', 'gaming'],
            'license': ['CC0', 'MIT', 'Apache', 'Proprietary'],
            'created_with': ['avatarize', 'manual', 'auto-generated', 'uploaded'],
            'source_url': ['', 'https://example.com/image.jpg', 'local_file'],
            'color_palette': ['warm', 'cool', 'neutral', 'vibrant'],
            'orientation': ['square', 'portrait', 'landscape']
        }
        
        metadata = []
        selected_keys = random.sample(metadata_keys, min(count, len(metadata_keys)))
        
        for key in selected_keys:
            value = random.choice(metadata_values.get(key, ['unknown']))
            metadata.append(AvatarMetadata(avatar_id=avatar_id, key=key, value=value))
        
        return metadata
    
    def generate_avatar_collection(self, avatar_id: Optional[int] = None) -> AvatarCollection:
        """
        Generate complete avatar collection with variants and metadata.
        
        Args:
            avatar_id: Avatar ID (auto-generated if None)
        
        Returns:
            AvatarCollection instance
        """
        # Generate source image
        source_image = self.image_generator.generate_test_image()
        
        # Generate avatar
        avatar = self.generate_avatar(image=source_image)
        if avatar_id is not None:
            avatar.id = avatar_id
        
        # Generate variants
        variants = self.generate_avatar_variants(avatar.id or 1, source_image)
        
        # Generate metadata
        metadata = self.generate_avatar_metadata(avatar.id or 1)
        
        # Create collection
        collection = AvatarCollection(avatar)
        for variant in variants:
            collection.add_variant(variant)
        for meta in metadata:
            collection.add_metadata(meta)
        
        return collection
    
    def generate_batch_avatars(self, count: int = 10) -> List[AvatarCollection]:
        """
        Generate multiple avatar collections for batch testing.
        
        Args:
            count: Number of avatars to generate
        
        Returns:
            List of AvatarCollection instances
        """
        collections = []
        for i in range(count):
            collection = self.generate_avatar_collection(avatar_id=i + 1)
            collections.append(collection)
        
        return collections


class TestMetadataGenerator:
    """Generate realistic metadata for testing."""
    
    def __init__(self):
        self.templates = {
            'user_profile': {
                'user_id': lambda: f"user_{random.randint(1000, 9999)}",
                'username': lambda: f"user{random.randint(100, 999)}",
                'email': lambda: f"user{random.randint(100, 999)}@example.com",
                'role': lambda: random.choice(['admin', 'user', 'moderator', 'guest']),
                'preferences': lambda: {
                    'theme': random.choice(['light', 'dark', 'auto']),
                    'language': random.choice(['en', 'es', 'fr', 'de']),
                    'notifications': random.choice([True, False])
                }
            },
            'image_analysis': {
                'dominant_colors': lambda: [f"rgb({random.randint(0,255)},{random.randint(0,255)},{random.randint(0,255)})" 
                                          for _ in range(3)],
                'brightness': lambda: round(random.uniform(0.1, 0.9), 2),
                'contrast': lambda: round(random.uniform(1.0, 3.0), 2),
                'sharpness': lambda: round(random.uniform(0.5, 2.0), 2),
                'entropy': lambda: round(random.uniform(1.0, 8.0), 2)
            },
            'processing_info': {
                'processor_version': lambda: f"1.{random.randint(0,5)}.{random.randint(0,20)}",
                'processing_time_ms': lambda: random.randint(50, 500),
                'optimization_level': lambda: random.randint(1, 5),
                'quality_score': lambda: round(random.uniform(0.7, 1.0), 3),
                'compression_ratio': lambda: round(random.uniform(0.1, 0.9), 2)
            }
        }
    
    def generate_metadata(self, template: str = 'user_profile', count: int = 5) -> Dict[str, Any]:
        """
        Generate metadata using specified template.
        
        Args:
            template: Metadata template name
            count: Number of metadata entries to generate
        
        Returns:
            Dictionary with generated metadata
        """
        if template not in self.templates:
            raise ValueError(f"Unknown template: {template}. Available: {list(self.templates.keys())}")
        
        template_data = self.templates[template]
        metadata = {}
        
        selected_keys = random.sample(list(template_data.keys()), min(count, len(template_data)))
        for key in selected_keys:
            metadata[key] = template_data[key]()
        
        return metadata
    
    def generate_avatar_specific_metadata(self, avatar_id: int) -> Dict[str, str]:
        """
        Generate avatar-specific metadata.
        
        Args:
            avatar_id: Avatar ID
        
        Returns:
            Dictionary with avatar metadata
        """
        metadata = {}
        
        # Add basic info
        metadata['avatar_id'] = str(avatar_id)
        metadata['generated_at'] = datetime.now().isoformat()
        metadata['generator'] = 'test_data_generator'
        
        # Add random metadata from different templates
        user_meta = self.generate_metadata('user_profile', 2)
        image_meta = self.generate_metadata('image_analysis', 3)
        processing_meta = self.generate_metadata('processing_info', 2)
        
        metadata.update(user_meta)
        metadata.update(image_meta)
        metadata.update(processing_meta)
        
        return metadata


# Utility functions for common test data generation tasks
def create_test_avatar_with_variants(avatar_id: int = 1) -> Tuple[Avatar, List[AvatarVariant]]:
    """Create a test avatar with variants."""
    generator = TestAvatarGenerator()
    avatar = generator.generate_avatar()
    avatar.id = avatar_id
    source_image = generator.image_generator.generate_test_image()
    variants = generator.generate_avatar_variants(avatar_id, source_image)
    return avatar, variants


def create_test_avatar_collection(avatar_id: int = 1) -> AvatarCollection:
    """Create a complete test avatar collection."""
    generator = TestAvatarGenerator()
    return generator.generate_avatar_collection(avatar_id)


def generate_test_images(count: int = 5) -> List[bytes]:
    """Generate test images."""
    generator = TestImageGenerator()
    return generator.generate_random_image_sequence(count)


class LargeDatasetGenerator:
    """
    Generate large datasets for performance and stress testing.
    """
    
    def __init__(self):
        self.avatar_generator = TestAvatarGenerator()
        self.metadata_generator = TestMetadataGenerator()
    
    def generate_large_avatar_dataset(self, count: int = 1000, batch_size: int = 100) -> List[AvatarCollection]:
        """
        Generate a large dataset of avatars with optimized memory usage.
        
        Args:
            count: Total number of avatars to generate
            batch_size: Number of avatars to generate in each batch
        
        Returns:
            List of AvatarCollection instances
        """
        collections = []
        
        for batch_start in range(0, count, batch_size):
            batch_end = min(batch_start + batch_size, count)
            batch_size_actual = batch_end - batch_start
            
            logger.info(f"Generating batch {batch_start}-{batch_end} of {count} avatars")
            
            batch_collections = self.avatar_generator.generate_batch_avatars(batch_size_actual)
            
            # Update IDs to be sequential
            for i, collection in enumerate(batch_collections):
                collection.avatar.id = batch_start + i + 1
                # Update variant and metadata IDs
                for variant in collection.variants:
                    variant.avatar_id = collection.avatar.id
                for metadata in collection.metadata:
                    metadata.avatar_id = collection.avatar.id
            
            collections.extend(batch_collections)
        
        logger.info(f"Generated {len(collections)} avatars in total")
        return collections
    
    def generate_migration_test_data(self, source_count: int = 500, target_count: int = 300) -> Dict[str, Any]:
        """
        Generate test data for migration scenarios with overlapping and unique records.
        
        Args:
            source_count: Number of records in source database
            target_count: Number of records in target database
        
        Returns:
            Dictionary with source and target test data
        """
        # Generate source data
        source_collections = self.generate_large_avatar_dataset(source_count, 100)
        
        # Generate target data with some overlapping and some unique records
        target_collections = []
        overlap_count = min(source_count, target_count) // 3  # 33% overlap
        
        # Add overlapping records (same IDs)
        for i in range(overlap_count):
            if i < len(source_collections):
                target_collections.append(source_collections[i])
        
        # Add unique records
        remaining_count = target_count - overlap_count
        unique_collections = self.generate_large_avatar_dataset(remaining_count, 50)
        
        # Update IDs for unique records to avoid conflicts
        for i, collection in enumerate(unique_collections):
            collection.avatar.id = source_count + i + 1
            for variant in collection.variants:
                variant.avatar_id = collection.avatar.id
            for metadata in collection.metadata:
                metadata.avatar_id = collection.avatar.id
        
        target_collections.extend(unique_collections)
        
        return {
            'source_data': source_collections,
            'target_data': target_collections,
            'overlap_count': overlap_count,
            'unique_source_count': source_count - overlap_count,
            'unique_target_count': remaining_count
        }


class ConcurrentTestDataGenerator:
    """
    Generate test data specifically designed for concurrent operation testing.
    """
    
    def __init__(self):
        self.avatar_generator = TestAvatarGenerator()
    
    def generate_concurrent_operations(self, operation_count: int = 50) -> List[Callable]:
        """
        Generate a list of concurrent operations for testing.
        
        Args:
            operation_count: Number of operations to generate
        
        Returns:
            List of callable operations
        """
        operations = []
        
        # Operation types with different characteristics
        operation_types = [
            self._create_read_heavy_operation,
            self._create_write_heavy_operation,
            self._create_mixed_operation,
            self._create_batch_operation
        ]
        
        for i in range(operation_count):
            op_type = random.choice(operation_types)
            operations.append(op_type(i))
        
        return operations
    
    def _create_read_heavy_operation(self, op_id: int) -> Callable:
        """Create a read-heavy database operation."""
        def operation():
            # Simulate complex read queries
            logger.debug(f"Read-heavy operation {op_id} started")
            # This would be implemented with actual database queries
            return f"read_result_{op_id}"
        return operation
    
    def _create_write_heavy_operation(self, op_id: int) -> Callable:
        """Create a write-heavy database operation."""
        def operation():
            # Simulate complex write operations
            logger.debug(f"Write-heavy operation {op_id} started")
            # This would be implemented with actual database operations
            return f"write_result_{op_id}"
        return operation
    
    def _create_mixed_operation(self, op_id: int) -> Callable:
        """Create a mixed read/write operation."""
        def operation():
            # Simulate mixed read/write operations
            logger.debug(f"Mixed operation {op_id} started")
            # This would be implemented with actual database operations
            return f"mixed_result_{op_id}"
        return operation
    
    def _create_batch_operation(self, op_id: int) -> Callable:
        """Create a batch processing operation."""
        def operation():
            # Simulate batch processing
            logger.debug(f"Batch operation {op_id} started")
            # This would be implemented with actual batch operations
            return f"batch_result_{op_id}"
        return operation
    
    def generate_stress_test_scenarios(self, scenario_count: int = 10) -> List[Dict[str, Any]]:
        """
        Generate stress test scenarios with varying load patterns.
        
        Args:
            scenario_count: Number of scenarios to generate
        
        Returns:
            List of stress test scenarios
        """
        scenarios = []
        
        scenario_types = [
            'constant_load',
            'spike_load',
            'gradual_increase',
            'burst_traffic',
            'mixed_pattern'
        ]
        
        for i in range(scenario_count):
            scenario_type = random.choice(scenario_types)
            
            if scenario_type == 'constant_load':
                scenario = {
                    'type': 'constant_load',
                    'load_level': random.randint(10, 100),
                    'duration_seconds': random.randint(30, 300),
                    'description': f'Constant load of {random.randint(10, 100)} operations'
                }
            elif scenario_type == 'spike_load':
                scenario = {
                    'type': 'spike_load',
                    'base_load': random.randint(5, 20),
                    'spike_load': random.randint(50, 200),
                    'spike_duration_seconds': random.randint(10, 60),
                    'description': f'Spike load from {random.randint(5, 20)} to {random.randint(50, 200)} operations'
                }
            elif scenario_type == 'gradual_increase':
                scenario = {
                    'type': 'gradual_increase',
                    'start_load': random.randint(5, 20),
                    'end_load': random.randint(50, 100),
                    'increase_steps': random.randint(5, 10),
                    'description': f'Gradual increase from {random.randint(5, 20)} to {random.randint(50, 100)} operations'
                }
            elif scenario_type == 'burst_traffic':
                scenario = {
                    'type': 'burst_traffic',
                    'burst_count': random.randint(3, 8),
                    'burst_size': random.randint(20, 50),
                    'burst_interval_seconds': random.randint(5, 15),
                    'description': f'Burst traffic with {random.randint(3, 8)} bursts of {random.randint(20, 50)} operations'
                }
            else:  # mixed_pattern
                scenario = {
                    'type': 'mixed_pattern',
                    'patterns': random.sample(['constant', 'spike', 'gradual', 'burst'], 2),
                    'duration_seconds': random.randint(60, 300),
                    'description': 'Mixed load pattern scenario'
                }
            
            scenario['id'] = i + 1
            scenarios.append(scenario)
        
        return scenarios


class PerformanceTestDataGenerator:
    """
    Generate data specifically designed for performance benchmarking.
    """
    
    def __init__(self):
        self.avatar_generator = TestAvatarGenerator()
    
    def generate_performance_test_sets(self, sizes: List[int] = None) -> Dict[str, List[AvatarCollection]]:
        """
        Generate test datasets of different sizes for performance comparison.
        
        Args:
            sizes: List of dataset sizes to generate
        
        Returns:
            Dictionary mapping size names to test datasets
        """
        if sizes is None:
            sizes = [10, 50, 100, 500, 1000]  # Small to large datasets
        
        test_sets = {}
        
        for size in sizes:
            logger.info(f"Generating performance test set with {size} avatars")
            dataset = self.avatar_generator.generate_batch_avatars(size)
            test_sets[f"size_{size}"] = dataset
        
        return test_sets
    
    def generate_query_patterns(self, pattern_count: int = 20) -> List[Dict[str, Any]]:
        """
        Generate various query patterns for performance testing.
        
        Args:
            pattern_count: Number of query patterns to generate
        
        Returns:
            List of query pattern definitions
        """
        patterns = []
        
        query_types = [
            'simple_select', 'complex_join', 'aggregate_query', 'subquery',
            'window_function', 'text_search', 'spatial_query', 'temporal_query'
        ]
        
        for i in range(pattern_count):
            query_type = random.choice(query_types)
            complexity = random.choice(['low', 'medium', 'high'])
            
            pattern = {
                'id': i + 1,
                'type': query_type,
                'complexity': complexity,
                'expected_rows': random.randint(10, 10000),
                'join_tables': random.randint(0, 5),
                'filter_conditions': random.randint(1, 10),
                'description': f'{complexity.title()} complexity {query_type}'
            }
            
            patterns.append(pattern)
        
        return patterns


# Enhanced utility functions for Phase 3 requirements
def generate_large_dataset(count: int = 1000) -> List[AvatarCollection]:
    """Generate a large dataset for performance testing."""
    generator = LargeDatasetGenerator()
    return generator.generate_large_avatar_dataset(count)


def generate_migration_test_dataset(source_count: int = 500, target_count: int = 300) -> Dict[str, Any]:
    """Generate test data for migration scenarios."""
    generator = LargeDatasetGenerator()
    return generator.generate_migration_test_data(source_count, target_count)


def generate_concurrent_test_operations(operation_count: int = 50) -> List[Callable]:
    """Generate operations for concurrent testing."""
    generator = ConcurrentTestDataGenerator()
    return generator.generate_concurrent_operations(operation_count)


def generate_performance_test_datasets(sizes: List[int] = None) -> Dict[str, List[AvatarCollection]]:
    """Generate performance test datasets of various sizes."""
    generator = PerformanceTestDataGenerator()
    return generator.generate_performance_test_sets(sizes)


# Export commonly used generators
__all__ = [
    'TestImageGenerator',
    'TestAvatarGenerator',
    'TestMetadataGenerator',
    'LargeDatasetGenerator',
    'ConcurrentTestDataGenerator',
    'PerformanceTestDataGenerator',
    'create_test_avatar_with_variants',
    'create_test_avatar_collection',
    'generate_test_images',
    'generate_large_dataset',
    'generate_migration_test_dataset',
    'generate_concurrent_test_operations',
    'generate_performance_test_datasets'
]