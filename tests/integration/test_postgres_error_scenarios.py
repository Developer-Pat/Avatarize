"""
Integration tests for PostgreSQL error scenarios and edge cases.

This module tests error handling, connection failures, and edge cases
for the PostgreSQL database adapter using Docker containers.
"""

import pytest
import time
import psycopg
from unittest.mock import patch, MagicMock
from typing import Dict, Any

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.models import Avatar, AvatarVariant
from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from tests.utils.connection_helpers import ConnectionRetry, HealthChecker
from docker.test_config import TestDatabaseConfig


class TestPostgreSQLErrorScenarios:
    """Test PostgreSQL adapter error scenarios and edge cases."""
    
    def test_connection_failure_handling(self, connection_string: str):
        """Test handling of connection failures."""
        # Create invalid connection string
        invalid_connection_string = "postgresql://invalid_user:wrong_password@localhost:9999/nonexistent_db"
        
        adapter = PostgreSQLAdapter(invalid_connection_string)
        
        # Connection should fail
        assert not adapter.connect()
        assert adapter.connection is None
    
    def test_connection_retry_logic(self, connection_string: str):
        """Test connection retry logic with exponential backoff."""
        # Mock the connect method to fail first few times
        original_connect = PostgreSQLAdapter.connect
        
        call_count = 0
        def mock_connect(self):
            nonlocal call_count
            call_count += 1
            if call_count <= 3:
                raise psycopg.OperationalError("Connection failed")
            return original_connect(self)
        
        with patch.object(PostgreSQLAdapter, 'connect', mock_connect):
            # Use ConnectionRetry decorator
            @ConnectionRetry(max_attempts=5, delay=0.1)
            def connect_with_retry():
                adapter = PostgreSQLAdapter(connection_string)
                return adapter.connect()
            
            # Should succeed after retries
            result = connect_with_retry()
            assert result is True
            assert call_count == 4  # 3 failures + 1 success
    
    def test_database_unavailable_scenario(self, connection_string: str):
        """Test behavior when database becomes unavailable."""
        adapter = PostgreSQLAdapter(connection_string)
        assert adapter.connect()
        
        # Simulate database becoming unavailable by closing connection
        adapter.connection.close()
        
        # Operations should handle the closed connection gracefully
        with pytest.raises(Exception):
            adapter.get_database_stats()
    
    def test_invalid_avatar_data(self, test_database: PostgreSQLAdapter):
        """Test handling of invalid avatar data."""
        # Create avatar with invalid data
        invalid_avatar = Avatar(
            id=None,
            original_filename="",  # Empty filename
            source_image_hash="",  # Empty hash
            created_at=None,
            updated_at=None
        )
        
        invalid_variants = [
            AvatarVariant(
                id=None,
                avatar_id=None,
                size_type="",  # Empty size type
                width=-1,  # Invalid width
                height=-1,  # Invalid height
                image_data=b"",  # Empty image data
                file_size=-1,  # Invalid file size
                format=""  # Empty format
            )
        ]
        
        # Should raise appropriate exceptions
        with pytest.raises(Exception):
            test_database.save_avatar(invalid_avatar, invalid_variants)
    
    def test_duplicate_avatar_constraint(self, test_database: PostgreSQLAdapter):
        """Test unique constraint on source image hash."""
        generator = TestAvatarGenerator()
        collection1 = create_test_avatar_collection(1)
        
        # Save first avatar
        avatar_id1 = test_database.save_avatar(collection1.avatar, collection1.variants)
        
        # Try to save avatar with same hash (should work due to upsert)
        avatar_id2 = test_database.save_avatar(collection1.avatar, collection1.variants)
        
        # Should be the same ID (upsert behavior)
        assert avatar_id1 == avatar_id2
        
        # Verify only one avatar exists
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 1
    
    def test_foreign_key_constraint_violation(self, test_database: PostgreSQLAdapter):
        """Test foreign key constraint violations."""
        # Try to create variant for non-existent avatar
        generator = TestAvatarGenerator()
        variant = generator.generate_avatar_variants(999, b"test_image")[0]  # Non-existent avatar_id
        
        # This should fail due to foreign key constraint
        with pytest.raises(Exception):
            # We need to bypass the normal save_avatar method to test this
            with test_database.connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO avatar_variants 
                    (avatar_id, size_type, width, height, image_data, file_size, format)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    variant.avatar_id, variant.size_type, variant.width, variant.height,
                    variant.image_data, variant.file_size, variant.format
                ))
    
    def test_transaction_rollback_on_error(self, test_database: PostgreSQLAdapter):
        """Test transaction rollback when errors occur."""
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        # Get initial state
        initial_stats = test_database.get_database_stats()
        
        try:
            # Start a transaction and cause an error
            with test_database.connection.cursor() as cursor:
                # Insert avatar
                cursor.execute("""
                    INSERT INTO avatars (original_filename, source_image_hash)
                    VALUES (%s, %s)
                    RETURNING id
                """, (collection.avatar.original_filename, collection.avatar.source_image_hash))
                avatar_id = cursor.fetchone()[0]
                
                # Insert variant with invalid data to cause error
                cursor.execute("""
                    INSERT INTO avatar_variants 
                    (avatar_id, size_type, width, height, image_data, file_size, format)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    avatar_id, "invalid_size", -1, -1, b"", -1, ""
                ))
                
                # This should raise an exception
                test_database.connection.commit()
        except Exception:
            # Transaction should be rolled back
            test_database.connection.rollback()
        
        # Verify no data was persisted
        final_stats = test_database.get_database_stats()
        assert final_stats['total_avatars'] == initial_stats['total_avatars']
        assert final_stats['total_variants'] == initial_stats['total_variants']
    
    def test_connection_pool_exhaustion(self, connection_string: str):
        """Test connection pool exhaustion scenario."""
        from tests.utils.connection_helpers import ConnectionPool
        
        # Create small pool
        pool = ConnectionPool(connection_string, min_connections=1, max_connections=2)
        
        # Get all available connections
        conn1 = pool.get_connection()
        conn2 = pool.get_connection()
        
        # Try to get another connection (should fail)
        with pytest.raises(ConnectionError):
            pool.get_connection()
        
        # Return connections
        pool.return_connection(conn1)
        pool.return_connection(conn2)
        
        # Clean up
        pool.close_all()
    
    def test_database_corruption_scenario(self, test_database: PostgreSQLAdapter):
        """Test handling of potential database corruption scenarios."""
        # This test simulates scenarios that might indicate database issues
        
        # Test with extremely large image data
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        # Create variant with very large image data
        large_image_data = b"x" * (10 * 1024 * 1024)  # 10MB of data
        
        # Modify a variant to have large data
        collection.variants[0].image_data = large_image_data
        collection.variants[0].file_size = len(large_image_data)
        
        # This should work (PostgreSQL can handle large BYTEA data)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        assert avatar_id is not None
        
        # Verify data can be retrieved
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is not None
        assert len(retrieved.variants[0].image_data) == len(large_image_data)
    
    def test_concurrent_connection_issues(self, connection_string: str):
        """Test scenarios with multiple concurrent connections."""
        from tests.utils.connection_helpers import ConnectionPool
        
        pool = ConnectionPool(connection_string, min_connections=2, max_connections=5)
        
        # Simulate multiple concurrent operations
        connections = []
        for i in range(3):
            conn = pool.get_connection()
            connections.append(conn)
            
            # Perform some operations
            stats = conn.get_database_stats()
            assert isinstance(stats, dict)
        
        # Return connections
        for conn in connections:
            pool.return_connection(conn)
        
        pool.close_all()
    
    def test_health_checker_failure_scenarios(self, test_database: PostgreSQLAdapter):
        """Test health checker with various failure scenarios."""
        health_checker = HealthChecker(test_database)
        
        # Initially should be healthy
        assert health_checker.is_healthy()
        
        # Simulate connection failure
        original_connection = test_database.connection
        test_database.connection = None
        
        # Health check should fail
        assert not health_checker.is_healthy()
        
        # Restore connection
        test_database.connection = original_connection
        
        # Test wait_for_healthy with immediate success
        assert health_checker.wait_for_healthy(timeout=5, interval=1)
    
    def test_performance_degradation_detection(self, test_database: PostgreSQLAdapter):
        """Test detection of performance degradation."""
        from tests.utils.performance_monitoring import PerformanceMonitor, QueryProfiler
        
        monitor = PerformanceMonitor()
        profiler = QueryProfiler(test_database)
        
        monitor.start_monitoring()
        
        # Simulate slow operation
        with profiler.profile_query("slow_operation"):
            time.sleep(0.1)  # Simulate slow query
            test_database.get_database_stats()
        
        metrics = monitor.stop_monitoring()
        
        # Should detect the slow operation
        assert metrics.execution_time > 0.1
        assert metrics.query_count >= 1
        
        # Check query statistics
        stats = profiler.get_query_statistics()
        assert "slow_operation" in stats
        assert stats["slow_operation"]["avg_time"] > 0.1


class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_empty_database_operations(self, test_database: PostgreSQLAdapter):
        """Test operations on empty database."""
        # List avatars on empty database
        avatars = test_database.list_avatars()
        assert len(avatars) == 0
        
        # Get non-existent avatar
        avatar = test_database.get_avatar(999)
        assert avatar is None
        
        # Get non-existent variant
        variant = test_database.get_avatar_variant(999, "small")
        assert variant is None
        
        # Find by non-existent hash
        avatar_by_hash = test_database.find_avatar_by_hash("nonexistent_hash")
        assert avatar_by_hash is None
        
        # Delete non-existent avatar
        deleted = test_database.delete_avatar(999)
        assert deleted is False
    
    def test_pagination_edge_cases(self, test_database: PostgreSQLAdapter):
        """Test pagination with edge cases."""
        # Generate some test data
        generator = TestAvatarGenerator()
        for i in range(5):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Test various pagination scenarios
        # Zero limit
        avatars = test_database.list_avatars(limit=0)
        assert len(avatars) == 0
        
        # Large offset beyond data
        avatars = test_database.list_avatars(limit=10, offset=100)
        assert len(avatars) == 0
        
        # Negative offset (should be treated as 0)
        avatars = test_database.list_avatars(limit=10, offset=-10)
        assert len(avatars) == 5  # All avatars
    
    def test_batch_operations_edge_cases(self, test_database: PostgreSQLAdapter):
        """Test batch operations with edge cases."""
        # Empty batch
        empty_stats = test_database.batch_save_avatars([])
        assert empty_stats['total_processed'] == 0
        assert empty_stats['successful'] == 0
        assert empty_stats['failed'] == 0
        
        # Empty delete batch
        empty_delete_stats = test_database.batch_delete_avatars([])
        assert empty_delete_stats['total_requested'] == 0
        assert empty_delete_stats['deleted'] == 0
        assert empty_delete_stats['failed'] == 0
        
        # Batch with mixed valid and invalid data
        generator = TestAvatarGenerator()
        collections = []
        
        # Add some valid collections
        for i in range(3):
            collections.append(create_test_avatar_collection(i + 1))
        
        # Add collection with invalid data (empty avatar)
        invalid_avatar = Avatar(
            id=None,
            original_filename="",
            source_image_hash="",
            created_at=None,
            updated_at=None
        )
        invalid_collection = type('AvatarCollection', (), {
            'avatar': invalid_avatar,
            'variants': []
        })()
        collections.append(invalid_collection)
        
        # Batch save should handle mixed data
        stats = test_database.batch_save_avatars(collections)
        assert stats['total_processed'] == 4
        assert stats['successful'] == 3  # Only valid ones should succeed
        assert stats['failed'] == 1
        assert len(stats['errors']) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])