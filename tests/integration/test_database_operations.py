"""
Integration tests for database operations using PostgreSQL Docker fixtures.

This module tests the actual database adapter operations using the
PostgreSQL Docker testing infrastructure.
"""

import pytest
import tempfile
from pathlib import Path

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.base import DatabaseAdapterFactory
from src.avatarize.database.models import Avatar, AvatarVariant, AvatarCollection

from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from tests.utils.state_verification import DataIntegrityChecker, verify_avatar_completeness
from tests.utils.performance_monitoring import benchmark_database_operation


class TestDatabaseAdapterOperations:
    """Test database adapter operations using PostgreSQL Docker fixtures."""
    
    def test_save_and_retrieve_avatar(self, test_database: PostgreSQLAdapter):
        """Test saving and retrieving avatar with variants."""
        # Generate test data
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        # Save avatar
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        assert avatar_id is not None
        assert avatar_id > 0
        
        # Retrieve avatar
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is not None
        assert retrieved.avatar.id == avatar_id
        assert retrieved.avatar.original_filename == collection.avatar.original_filename
        assert retrieved.avatar.source_image_hash == collection.avatar.source_image_hash
        
        # Verify variants
        assert len(retrieved.variants) == len(collection.variants)
        for variant in retrieved.variants:
            assert variant.avatar_id == avatar_id
            assert variant.size_type is not None
            assert variant.width > 0
            assert variant.height > 0
            assert len(variant.image_data) > 0
            assert variant.file_size > 0
    
    def test_find_avatar_by_hash(self, test_database: PostgreSQLAdapter):
        """Test finding avatar by source image hash."""
        # Generate and save test data
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        # Find by hash
        found_avatar = test_database.find_avatar_by_hash(collection.avatar.source_image_hash)
        assert found_avatar is not None
        assert found_avatar.id == avatar_id
        assert found_avatar.source_image_hash == collection.avatar.source_image_hash
        
        # Test non-existent hash
        non_existent = test_database.find_avatar_by_hash("nonexistent_hash")
        assert non_existent is None
    
    def test_get_avatar_variant(self, test_database: PostgreSQLAdapter):
        """Test retrieving specific avatar variant."""
        # Generate and save test data
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        # Get specific variant
        for variant in collection.variants:
            retrieved_variant = test_database.get_avatar_variant(avatar_id, variant.size_type)
            assert retrieved_variant is not None
            assert retrieved_variant.size_type == variant.size_type
            assert retrieved_variant.width == variant.width
            assert retrieved_variant.height == variant.height
            assert len(retrieved_variant.image_data) > 0
    
    def test_list_avatars(self, test_database: PostgreSQLAdapter):
        """Test listing avatars with pagination."""
        # Generate and save multiple avatars
        generator = TestAvatarGenerator()
        for i in range(5):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # List avatars
        avatars = test_database.list_avatars(limit=10)
        assert len(avatars) == 5
        
        # Test pagination
        avatars_page1 = test_database.list_avatars(limit=3, offset=0)
        avatars_page2 = test_database.list_avatars(limit=3, offset=3)
        assert len(avatars_page1) == 3
        assert len(avatars_page2) == 2
        
        # Verify all avatars are unique
        avatar_ids = [avatar.id for avatar in avatars]
        assert len(set(avatar_ids)) == 5
    
    def test_delete_avatar(self, test_database: PostgreSQLAdapter):
        """Test deleting avatar and its variants."""
        # Generate and save test data
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        # Verify avatar exists
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is not None
        
        # Delete avatar
        deleted = test_database.delete_avatar(avatar_id)
        assert deleted is True
        
        # Verify avatar is gone
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is None
        
        # Verify variants are gone
        for variant in collection.variants:
            retrieved_variant = test_database.get_avatar_variant(avatar_id, variant.size_type)
            assert retrieved_variant is None
        
        # Test deleting non-existent avatar
        deleted = test_database.delete_avatar(999)
        assert deleted is False
    
    def test_get_database_stats(self, test_database: PostgreSQLAdapter):
        """Test database statistics."""
        # Initial stats (should be empty)
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 0
        assert stats['total_variants'] == 0
        assert stats['total_storage_bytes'] == 0
        
        # Add some data
        generator = TestAvatarGenerator()
        for i in range(3):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Check updated stats
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 3
        assert stats['total_variants'] > 0
        assert stats['total_storage_bytes'] > 0
        assert stats['avg_variants_per_avatar'] > 0
        assert 'database_size' in stats
    
    def test_batch_save_avatars(self, test_database: PostgreSQLAdapter):
        """Test batch saving of multiple avatars."""
        # Generate multiple collections
        generator = TestAvatarGenerator()
        collections = [create_test_avatar_collection(i + 1) for i in range(10)]
        
        # Save in batch
        stats = test_database.batch_save_avatars(collections)
        
        assert stats['total_processed'] == 10
        assert stats['successful'] == 10
        assert stats['failed'] == 0
        assert len(stats['errors']) == 0
        
        # Verify data was saved
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == 10
    
    def test_batch_delete_avatars(self, test_database: PostgreSQLAdapter):
        """Test batch deletion of avatars."""
        # Generate and save multiple avatars
        generator = TestAvatarGenerator()
        for i in range(5):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Verify initial state
        assert test_database.get_database_stats()['total_avatars'] == 5
        
        # Delete in batch
        avatar_ids = [1, 2, 3]  # Delete first three
        stats = test_database.batch_delete_avatars(avatar_ids)
        
        assert stats['total_requested'] == 3
        assert stats['deleted'] == 3
        assert stats['failed'] == 0
        assert len(stats['errors']) == 0
        
        # Verify remaining avatars
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == 2
        
        # Verify specific avatars are gone
        for avatar_id in avatar_ids:
            assert test_database.get_avatar(avatar_id) is None


class TestDatabaseAdapterFactory:
    """Test database adapter factory with PostgreSQL Docker."""
    
    def test_create_adapter_from_connection_string(self, connection_string: str):
        """Test creating adapter from connection string."""
        adapter = DatabaseAdapterFactory.create_adapter(connection_string)
        assert isinstance(adapter, PostgreSQLAdapter)
        assert adapter.connection_string == connection_string
        
        # Verify connection works
        assert adapter.connect()
        adapter.disconnect()
    
    def test_create_adapter_by_type_postgresql(self, connection_string: str):
        """Test creating PostgreSQL adapter by type."""
        # Parse connection string to get parameters
        # Format: postgresql://user:password@host:port/database
        parts = connection_string.replace('postgresql://', '').split('@')
        user_pass = parts[0].split(':')
        host_port_db = parts[1].split('/')
        host_port = host_port_db[0].split(':')
        
        adapter = DatabaseAdapterFactory.create_adapter_by_type(
            'postgresql',
            host=host_port[0],
            port=int(host_port[1]),
            database=host_port_db[1],
            user=user_pass[0],
            password=user_pass[1]
        )
        
        assert isinstance(adapter, PostgreSQLAdapter)
        assert adapter.connect()
        adapter.disconnect()


class TestDataIntegrity:
    """Test data integrity with PostgreSQL Docker."""
    
    def test_avatar_completeness(self, test_database: PostgreSQLAdapter):
        """Test avatar data completeness."""
        # Generate and save test data
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        # Verify completeness
        assert verify_avatar_completeness(test_database, avatar_id)
        
        # Run full integrity check
        checker = DataIntegrityChecker(test_database)
        integrity_results = checker.run_full_integrity_check()
        assert integrity_results['overall_integrity']
    
    def test_duplicate_prevention(self, test_database: PostgreSQLAdapter):
        """Test duplicate avatar prevention by hash."""
        # Generate and save first avatar
        generator = TestAvatarGenerator()
        collection1 = create_test_avatar_collection(1)
        avatar_id1 = test_database.save_avatar(collection1.avatar, collection1.variants)
        
        # Try to save same avatar again (should work due to upsert)
        avatar_id2 = test_database.save_avatar(collection1.avatar, collection1.variants)
        
        # Should be the same avatar ID (upsert behavior)
        assert avatar_id1 == avatar_id2
        
        # Verify only one avatar exists
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 1


class TestPerformanceBenchmarks:
    """Test performance benchmarks with PostgreSQL Docker."""
    
    def test_save_avatar_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark avatar save operation."""
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        def save_operation():
            test_database.save_avatar(collection.avatar, collection.variants)
        
        results = benchmark_database_operation(
            test_database, save_operation, "save_avatar", iterations=5
        )
        
        assert 'execution_time' in results
        assert results['successful_iterations'] == 5
        assert results['execution_time']['avg_seconds'] > 0
    
    def test_get_avatar_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark avatar retrieval operation."""
        # First save an avatar
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        def get_operation():
            return test_database.get_avatar(avatar_id)
        
        results = benchmark_database_operation(
            test_database, get_operation, "get_avatar", iterations=5
        )
        
        assert 'execution_time' in results
        assert results['successful_iterations'] == 5
        assert results['execution_time']['avg_seconds'] > 0
    
    def test_batch_operations_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark batch operations."""
        generator = TestAvatarGenerator()
        collections = [create_test_avatar_collection(i + 1) for i in range(10)]
        
        def batch_save_operation():
            return test_database.batch_save_avatars(collections)
        
        results = benchmark_database_operation(
            test_database, batch_save_operation, "batch_save_avatars", iterations=3
        )
        
        assert 'execution_time' in results
        assert results['successful_iterations'] == 3
        assert results['execution_time']['avg_seconds'] > 0


class TestMultiVersionCompatibility:
    """Test compatibility across different PostgreSQL versions."""
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_basic_operations_all_versions(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test basic operations work on all PostgreSQL versions."""
        # Save operation
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        assert avatar_id is not None
        
        # Retrieve operation
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is not None
        assert retrieved.avatar.id == avatar_id
        
        # Stats operation
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 1
        assert stats['total_variants'] > 0
        
        # Delete operation
        deleted = test_database.delete_avatar(avatar_id)
        assert deleted is True
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_data_integrity_all_versions(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test data integrity on all PostgreSQL versions."""
        # Generate and save test data
        generator = TestAvatarGenerator()
        collections = [create_test_avatar_collection(i + 1) for i in range(3)]
        
        for collection in collections:
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Run integrity check
        checker = DataIntegrityChecker(test_database)
        integrity_results = checker.run_full_integrity_check()
        
        # All versions should maintain data integrity
        assert integrity_results['overall_integrity']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])