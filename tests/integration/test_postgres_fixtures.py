"""
Integration tests for PostgreSQL Docker fixtures and utilities.

This module tests the functionality of the test fixtures, connection helpers,
data generators, state verification, and performance monitoring utilities.
"""

import pytest
import time
from typing import Dict, Any

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.models import Avatar, AvatarVariant, AvatarCollection

from tests.utils.connection_helpers import (
    DatabaseConnectionManager, HealthChecker, ConnectionPool, test_connection
)
from tests.utils.data_generators import (
    TestAvatarGenerator, create_test_avatar_collection, generate_test_images
)
from tests.utils.state_verification import (
    DatabaseStateVerifier, DataIntegrityChecker, verify_database_empty
)
from tests.utils.performance_monitoring import (
    PerformanceMonitor, QueryProfiler, ResourceMonitor, measure_performance
)


class TestPostgreSQLFixtures:
    """Test PostgreSQL Docker fixtures functionality."""
    
    def test_postgres_container_fixture(self, postgres_container: Dict[str, Any]):
        """Test that PostgreSQL container fixture provides correct information."""
        assert postgres_container is not None
        assert 'versions' in postgres_container
        assert 'configs' in postgres_container
        assert '13' in postgres_container['versions']
        assert '14' in postgres_container['versions']
        assert '15' in postgres_container['versions']
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_postgres_version_fixture(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test PostgreSQL version parameterization."""
        # Verify connection works for all versions
        assert test_database is not None
        assert test_database.connection is not None
        
        # Get PostgreSQL version from database
        with test_database.connection.cursor() as cursor:
            cursor.execute("SELECT version()")
            version_info = cursor.fetchone()[0]
            assert postgres_version in version_info
    
    def test_test_database_fixture_isolation(self, test_database: PostgreSQLAdapter):
        """Test that test_database fixture provides clean database state."""
        # Verify database is empty initially
        assert verify_database_empty(test_database)
        
        # Add some test data
        generator = TestAvatarGenerator()
        collection = generator.generate_avatar_collection(avatar_id=1)
        test_database.save_avatar(collection.avatar, collection.variants)
        
        # Verify data was added
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 1
        assert stats['total_variants'] > 0


class TestConnectionHelpers:
    """Test database connection helper utilities."""
    
    def test_database_connection_manager(self, connection_string: str):
        """Test DatabaseConnectionManager context manager."""
        with DatabaseConnectionManager(connection_string) as adapter:
            assert adapter is not None
            assert adapter.connection is not None
            
            # Verify connection is working
            health_checker = HealthChecker(adapter)
            assert health_checker.is_healthy()
    
    def test_health_checker(self, test_database: PostgreSQLAdapter):
        """Test HealthChecker utility."""
        health_checker = HealthChecker(test_database)
        
        # Test health check
        assert health_checker.is_healthy()
        
        # Test wait for healthy (should be immediate since already healthy)
        assert health_checker.wait_for_healthy(timeout=5)
    
    def test_connection_pool(self, connection_string: str):
        """Test ConnectionPool functionality."""
        pool = ConnectionPool(connection_string, min_connections=2, max_connections=5)
        
        # Get connections from pool
        connections = []
        for i in range(3):
            adapter = pool.get_connection()
            assert adapter is not None
            assert adapter.connection is not None
            connections.append(adapter)
        
        # Return connections to pool
        for adapter in connections:
            pool.return_connection(adapter)
        
        # Clean up
        pool.close_all()
    
    def test_test_connection_utility(self, connection_string: str):
        """Test connection testing utility."""
        assert test_connection(connection_string, timeout=10)


class TestDataGenerators:
    """Test test data generator utilities."""
    
    def test_test_image_generator(self):
        """Test TestImageGenerator."""
        generator = TestAvatarGenerator()
        
        # Test image generation
        image = generator.image_generator.generate_test_image()
        assert isinstance(image, bytes)
        assert len(image) > 0
        
        # Test variant generation
        variants = generator.image_generator.generate_variant_images(image)
        assert isinstance(variants, dict)
        assert len(variants) > 0
        
        # Test random image sequence
        images = generator.image_generator.generate_random_image_sequence(3)
        assert len(images) == 3
        assert all(isinstance(img, bytes) for img in images)
    
    def test_test_avatar_generator(self):
        """Test TestAvatarGenerator."""
        generator = TestAvatarGenerator()
        
        # Test avatar generation
        avatar = generator.generate_avatar()
        assert isinstance(avatar, Avatar)
        assert avatar.original_filename is not None
        assert avatar.source_image_hash is not None
        
        # Test variant generation
        source_image = generator.image_generator.generate_test_image()
        variants = generator.generate_avatar_variants(1, source_image)
        assert isinstance(variants, list)
        assert len(variants) > 0
        assert all(isinstance(v, AvatarVariant) for v in variants)
        
        # Test metadata generation
        metadata = generator.generate_avatar_metadata(1)
        assert isinstance(metadata, list)
        assert len(metadata) > 0
        
        # Test complete collection generation
        collection = generator.generate_avatar_collection(1)
        assert isinstance(collection, AvatarCollection)
        assert collection.avatar is not None
        assert len(collection.variants) > 0
    
    def test_convenience_functions(self):
        """Test convenience data generation functions."""
        # Test create_test_avatar_collection
        collection = create_test_avatar_collection(1)
        assert isinstance(collection, AvatarCollection)
        
        # Test generate_test_images
        images = generate_test_images(3)
        assert len(images) == 3
        assert all(isinstance(img, bytes) for img in images)


class TestStateVerification:
    """Test database state verification utilities."""
    
    def test_database_state_verifier(self, test_database: PostgreSQLAdapter):
        """Test DatabaseStateVerifier."""
        verifier = DatabaseStateVerifier(test_database)
        
        # Test table counts verification
        expected_counts = {
            'avatars': 0,
            'avatar_variants': 0,
            'avatar_metadata': 0
        }
        results = verifier.verify_table_counts(expected_counts)
        assert all(results.values())
        
        # Add test data
        generator = TestAvatarGenerator()
        collection = generator.generate_avatar_collection(1)
        test_database.save_avatar(collection.avatar, collection.variants)
        
        # Test avatar integrity
        avatar_id = 1
        integrity_results = verifier.verify_avatar_integrity(avatar_id)
        assert integrity_results['avatar_exists']
        assert integrity_results['has_variants']
        
        # Test database constraints
        constraint_results = verifier.verify_database_constraints()
        assert all(constraint_results.values())
        
        # Test data consistency
        consistency_results = verifier.verify_data_consistency()
        assert all(consistency_results.values())
    
    def test_data_integrity_checker(self, test_database: PostgreSQLAdapter):
        """Test DataIntegrityChecker."""
        checker = DataIntegrityChecker(test_database)
        
        # Test test isolation verification
        assert checker.verify_test_isolation(expected_empty=True)
        
        # Add test data
        generator = TestAvatarGenerator()
        collection = generator.generate_avatar_collection(1)
        test_database.save_avatar(collection.avatar, collection.variants)
        
        # Test full integrity check
        integrity_results = checker.run_full_integrity_check()
        assert integrity_results['overall_integrity']
        assert 'table_counts' in integrity_results
        assert 'checks' in integrity_results
    
    def test_table_cleaner(self, test_database: PostgreSQLAdapter):
        """Test TableCleaner."""
        from tests.utils.state_verification import TableCleaner
        
        cleaner = TableCleaner(test_database)
        
        # Add test data
        generator = TestAvatarGenerator()
        collection = generator.generate_avatar_collection(1)
        test_database.save_avatar(collection.avatar, collection.variants)
        
        # Verify data exists
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] > 0
        
        # Clean tables
        assert cleaner.clean_all_tables()
        
        # Verify data is gone
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 0


class TestPerformanceMonitoring:
    """Test performance monitoring utilities."""
    
    def test_performance_monitor(self):
        """Test PerformanceMonitor."""
        monitor = PerformanceMonitor()
        
        monitor.start_monitoring()
        
        # Simulate some work
        time.sleep(0.1)
        monitor.increment_query_count()
        monitor.increment_query_count()
        
        metrics = monitor.stop_monitoring()
        
        assert metrics.execution_time > 0
        assert metrics.query_count == 2
        assert metrics.error_count == 0
        assert metrics.timestamp is not None
    
    def test_query_profiler(self, test_database: PostgreSQLAdapter):
        """Test QueryProfiler."""
        profiler = QueryProfiler(test_database)
        
        # Profile a query
        with profiler.profile_query("test_query"):
            with test_database.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        
        # Get statistics
        stats = profiler.get_query_statistics()
        assert 'test_query' in stats
        assert stats['test_query']['count'] == 1
        assert stats['test_query']['total_time'] > 0
    
    def test_resource_monitor(self):
        """Test ResourceMonitor."""
        monitor = ResourceMonitor(interval=0.1)
        
        monitor.start_monitoring()
        time.sleep(0.5)  # Let it collect some samples
        metrics = monitor.stop_monitoring()
        
        assert len(metrics) > 0
        assert 'timestamp' in metrics[0]
        assert 'system' in metrics[0]
        assert 'process' in metrics[0]
        
        # Get summary
        summary = monitor.get_resource_summary()
        assert 'monitoring_duration_seconds' in summary
        assert 'system' in summary
        assert 'process' in summary
    
    def test_measure_performance_context_manager(self, test_database: PostgreSQLAdapter):
        """Test measure_performance context manager."""
        with measure_performance("test_operation") as monitor:
            # Simulate database operation
            with test_database.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            monitor.increment_query_count()
        
        # The context manager automatically logs the performance


class TestIntegrationScenarios:
    """Test integrated scenarios using multiple utilities."""
    
    def test_complete_workflow(self, test_database: PostgreSQLAdapter):
        """Test complete workflow using all utilities."""
        # Verify clean state
        assert verify_database_empty(test_database)
        
        # Generate test data
        generator = TestAvatarGenerator()
        collections = generator.generate_batch_avatars(5)
        
        # Save data with performance monitoring
        with measure_performance("batch_save") as monitor:
            for collection in collections:
                test_database.save_avatar(collection.avatar, collection.variants)
                monitor.increment_query_count()
        
        # Verify data integrity
        checker = DataIntegrityChecker(test_database)
        integrity_results = checker.run_full_integrity_check()
        assert integrity_results['overall_integrity']
        
        # Verify data was saved
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 5
        assert stats['total_variants'] > 0
        
        # Test connection health
        health_checker = HealthChecker(test_database)
        assert health_checker.is_healthy()
        
        # Clean up
        from tests.utils.state_verification import clean_database_for_test
        assert clean_database_for_test(test_database)
        
        # Verify clean state again
        assert verify_database_empty(test_database)
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_multi_version_compatibility(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test compatibility across different PostgreSQL versions."""
        # Generate and save test data
        generator = TestAvatarGenerator()
        collection = generator.generate_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        # Verify data can be retrieved
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is not None
        assert retrieved.avatar.id == avatar_id
        assert len(retrieved.variants) > 0
        
        # Verify database stats work
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 1
        assert stats['total_variants'] > 0
        
        # Clean up
        from tests.utils.state_verification import clean_database_for_test
        assert clean_database_for_test(test_database)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])