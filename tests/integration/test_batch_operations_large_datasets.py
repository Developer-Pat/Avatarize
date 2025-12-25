
"""
Integration tests for batch operations with large datasets.

This module tests the system's ability to handle large volumes of data
efficiently through batch operations, including performance, memory usage,
and data integrity verification.
"""

import pytest
import time
import statistics
from typing import Dict, List, Any
from dataclasses import dataclass

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.models import Avatar, AvatarVariant, AvatarCollection
from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from tests.utils.performance_monitoring import (
    PerformanceMonitor, ResourceMonitor, benchmark_database_operation, measure_performance
)
from tests.utils.state_verification import DataIntegrityChecker, verify_database_empty
from docker.test_config import TestSettings


@dataclass
class BatchOperationMetrics:
    """Metrics for batch operation performance."""
    batch_size: int
    total_processed: int
    successful: int
    failed: int
    execution_time: float
    memory_usage_mb: float
    throughput_ops_per_sec: float


class TestLargeBatchOperations:
    """Test batch operations with large datasets."""
    
    def test_large_batch_save_operations(self, test_database: PostgreSQLAdapter):
        """Test saving large batches of avatars."""
        generator = TestAvatarGenerator()
        
        # Test different batch sizes
        batch_sizes = [50, 100, 200]
        
        for batch_size in batch_sizes:
            # Generate large batch
            collections = [create_test_avatar_collection(i + 1) for i in range(batch_size)]
            
            with measure_performance(f"batch_save_{batch_size}") as monitor:
                stats = test_database.batch_save_avatars(collections)
                monitor.increment_query_count()
            
            # Verify operation results
            assert stats['total_processed'] == batch_size
            assert stats['successful'] == batch_size
            assert stats['failed'] == 0
            assert len(stats['errors']) == 0
            
            # Verify data was saved
            db_stats = test_database.get_database_stats()
            assert db_stats['total_avatars'] == batch_size
            
            print(f"Large batch save ({batch_size}): {stats}")
            
            # Clean up for next test
            self._clean_database(test_database)
    
    def test_very_large_batch_performance(self, test_database: PostgreSQLAdapter):
        """Test performance with very large batch operations."""
        generator = TestAvatarGenerator()
        
        # Use a substantial batch size
        large_batch_size = 500
        collections = [create_test_avatar_collection(i + 1) for i in range(large_batch_size)]
        
        # Monitor resources during operation
        resource_monitor = ResourceMonitor(interval=0.5)
        resource_monitor.start_monitoring()
        
        try:
            with measure_performance("very_large_batch_save") as monitor:
                stats = test_database.batch_save_avatars(collections)
                monitor.increment_query_count()
            
            # Verify operation
            assert stats['total_processed'] == large_batch_size
            assert stats['successful'] == large_batch_size
            assert stats['failed'] == 0
            
            # Verify data integrity
            db_stats = test_database.get_database_stats()
            assert db_stats['total_avatars'] == large_batch_size
            
            print(f"Very large batch ({large_batch_size}): {stats['successful']} successful")
            
        finally:
            resource_metrics = resource_monitor.stop_monitoring()
            resource_summary = resource_monitor.get_resource_summary()
            
            print(f"Resource usage: {resource_summary['process']['avg_memory_mb']:.1f} MB memory, "
                  f"{resource_summary['process']['avg_cpu_percent']:.1f}% CPU")
    
    def test_batch_operations_with_large_images(self, test_database: PostgreSQLAdapter):
        """Test batch operations with large image data."""
        generator = TestAvatarGenerator()
        
        batch_size = 20
        collections = []
        
        # Create collections with large image data
        for i in range(batch_size):
            collection = create_test_avatar_collection(i + 1)
            
            # Replace variant images with larger data
            for variant in collection.variants:
                # Create larger image data (simulating high-resolution images)
                large_image_data = b"x" * (2 * 1024 * 1024)  # 2MB per variant
                variant.image_data = large_image_data
                variant.file_size = len(large_image_data)
            
            collections.append(collection)
        
        with measure_performance("batch_large_images") as monitor:
            stats = test_database.batch_save_avatars(collections)
            monitor.increment_query_count()
        
        # Verify operation
        assert stats['total_processed'] == batch_size
        assert stats['successful'] == batch_size
        
        # Verify storage usage reflects large images
        db_stats = test_database.get_database_stats()
        assert db_stats['total_storage_bytes'] > (batch_size * 2 * 1024 * 1024)  # At least 2MB per avatar
        
        print(f"Batch with large images: {db_stats['total_storage_bytes']} bytes total storage")
    
    def test_batch_delete_large_datasets(self, test_database: PostgreSQLAdapter):
        """Test batch deletion of large datasets."""
        generator = TestAvatarGenerator()
        
        # First create a large dataset
        dataset_size = 100
        avatar_ids = []
        
        for i in range(dataset_size):
            collection = create_test_avatar_collection(i + 1)
            avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
            avatar_ids.append(avatar_id)
        
        # Verify initial state
        initial_stats = test_database.get_database_stats()
        assert initial_stats['total_avatars'] == dataset_size
        
        # Perform batch deletion
        with measure_performance("batch_delete_large") as monitor:
            stats = test_database.batch_delete_avatars(avatar_ids)
            monitor.increment_query_count()
        
        # Verify deletion results
        assert stats['total_requested'] == dataset_size
        assert stats['deleted'] == dataset_size
        assert stats['failed'] == 0
        
        # Verify database is empty
        final_stats = test_database.get_database_stats()
        assert final_stats['total_avatars'] == 0
        assert final_stats['total_variants'] == 0
        
        print(f"Batch delete large dataset: {stats['deleted']} avatars deleted")
    
    def test_partial_batch_failures(self, test_database: PostgreSQLAdapter):
        """Test handling of partial batch operation failures."""
        generator = TestAvatarGenerator()
        
        # Create mix of valid and invalid collections
        collections = []
        
        # Add valid collections
        for i in range(5):
            collections.append(create_test_avatar_collection(i + 1))
        
        # Add collections that will cause failures
        for i in range(3):
            # Create invalid avatar (empty required fields)
            invalid_avatar = Avatar(
                id=None,
                original_filename="",  # Empty filename
                source_image_hash="",  # Empty hash
                created_at=None,
                updated_at=None
            )
            invalid_collection = type('AvatarCollection', (), {
                'avatar': invalid_avatar,
                'variants': []
            })()
            collections.append(invalid_collection)
        
        # Perform batch save
        stats = test_database.batch_save_avatars(collections)
        
        # Verify partial success
        assert stats['total_processed'] == 8
        assert stats['successful'] == 5  # Only valid ones should succeed
        assert stats['failed'] == 3
        assert len(stats['errors']) == 3
        
        # Verify successful data was saved
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == 5
        
        print(f"Partial batch failures: {stats['successful']} successful, {stats['failed']} failed")
    
    def test_batch_operation_memory_efficiency(self, test_database: PostgreSQLAdapter):
        """Test memory efficiency of batch operations."""
        from tests.utils.performance_monitoring import monitor_resources_during_test
        
        generator = TestAvatarGenerator()
        
        @monitor_resources_during_test(interval=0.1)
        def test_memory_efficient_batch():
            # Create and process multiple batches
            total_processed = 0
            
            for batch_num in range(3):
                batch_size = 30
                collections = [create_test_avatar_collection(batch_num * 100 + i + 1) 
                              for i in range(batch_size)]
                
                stats = test_database.batch_save_avatars(collections)
                total_processed += stats['successful']
                
                # Small delay between batches to observe memory patterns
                time.sleep(0.5)
            
            return total_processed
        
        total_processed = test_memory_efficient_batch()
        
        # Verify all batches were processed
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == total_processed
        
        print(f"Memory-efficient batch processing: {total_processed} avatars processed")


class TestSequentialLargeOperations:
    """Test sequential operations with large datasets."""
    
    def test_sequential_large_saves(self, test_database: PostgreSQLAdapter):
        """Test sequential save operations with large dataset."""
        generator = TestAvatarGenerator()
        
        total_avatars = 200
        execution_times = []
        
        for i in range(total_avatars):
            start_time = time.time()
            
            collection = create_test_avatar_collection(i + 1)
            avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
            
            execution_time = time.time() - start_time
            execution_times.append(execution_time)
            
            assert avatar_id is not None
        
        # Verify all saves completed
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == total_avatars
        
        # Analyze performance
        avg_time = statistics.mean(execution_times)
        max_time = max(execution_times)
        
        print(f"Sequential large saves: {total_avatars} avatars, "
              f"{avg_time:.4f}s avg, {max_time:.4f}s max")
        
        # Performance should be consistent
        assert max_time < 1.0  # No single operation should take too long
    
    def test_mixed_operations_large_dataset(self, test_database: PostgreSQLAdapter):
        """Test mixed operations on large dataset."""
        generator = TestAvatarGenerator()
        
        # Create initial large dataset
        initial_size = 150
        for i in range(initial_size):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Perform mixed operations
        operation_times = {
            'save': [],
            'retrieve': [],
            'list': [],
            'stats': []
        }
        
        # Additional saves
        for i in range(20):
            start_time = time.time()
            collection = create_test_avatar_collection(initial_size + i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
            operation_times['save'].append(time.time() - start_time)
        
        # Retrieval operations
        for i in range(30):
            start_time = time.time()
            avatar = test_database.get_avatar((i % initial_size) + 1)
            operation_times['retrieve'].append(time.time() - start_time)
        
        # List operations
        for i in range(10):
            start_time = time.time()
            avatars = test_database.list_avatars(limit=20, offset=i * 20)
            operation_times['list'].append(time.time() - start_time)
        
        # Stats operations
        for i in range(5):
            start_time = time.time()
            stats = test_database.get_database_stats()
            operation_times['stats'].append(time.time() - start_time)
        
        # Verify final state
        final_stats = test_database.get_database_stats()
        assert final_stats['total_avatars'] == initial_size + 20
        
        # Print performance summary
        for op_type, times in operation_times.items():
            if times:
                avg_time = statistics.mean(times)
                print(f"Mixed operations - {op_type}: {avg_time:.4f}s avg")
        
        print(f"Mixed operations completed on dataset of {final_stats['total_avatars']} avatars")


class TestDataIntegrityLargeDatasets:
    """Test data integrity with large datasets."""
    
    def test_data_integrity_large_batch(self, test_database: PostgreSQLAdapter):
        """Verify data integrity after large batch operations."""
        generator = TestAvatarGenerator()
        
        # Create large dataset
        batch_size = 100
        collections = [create_test_avatar_collection(i + 1) for i in range(batch_size)]
        
        # Save in batch
        stats = test_database.batch_save_avatars(collections)
        assert stats['successful'] == batch_size
        
        # Run comprehensive integrity check
        checker = DataIntegrityChecker(test_database)
        integrity_results = checker.run_full_integrity_check()
        
        # Verify all integrity checks pass
        assert integrity_results['overall_integrity']
        assert integrity_results['table_counts']['avatars'] == batch_size
        
        # Check individual integrity aspects
        assert all(integrity_results['checks'].values())
        
        print(f"Data integrity verified for {batch_size} avatars")
    
    def test_consistency_after_multiple_batches(self, test_database: PostgreSQLAdapter):
        """Test data consistency after multiple batch operations."""
        generator = TestAvatarGenerator()
        
        # Perform multiple batch operations
        batch_sizes = [20, 30, 25]
        total_expected = sum(batch_sizes)
        
        for i, batch_size in enumerate(batch_sizes):
            collections = [create_test_avatar_collection(i * 100 + j + 1) 
                          for j in range(batch_size)]
            
            stats = test_database.batch_save_avatars(collections)
            assert stats['successful'] == batch_size
            
            # Verify intermediate state
            intermediate_stats = test_database.get_database_stats()
            expected_intermediate = sum(batch_sizes[:i+1])
            assert intermediate_stats['total_avatars'] == expected_intermediate
        
        # Final verification
        final_stats = test_database.get_database_stats()
        assert final_stats['total_avatars'] == total_expected
        
        # Run integrity check
        checker = DataIntegrityChecker(test_database)
        integrity_results = checker.run_full_integrity_check()
        assert integrity_results['overall_integrity']
        
        print(f"Consistency verified after {len(batch_sizes)} batches, {total_expected} total avatars")
    
    def test_large_dataset_query_performance(self, test_database: PostgreSQLAdapter):
        """Test query performance with large datasets."""
        generator = TestAvatarGenerator()
        
        # Create large dataset
        dataset_size = 200
        for i in range(dataset_size):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Benchmark various queries
        queries = [
            ('list_avatars_10', lambda: test_database.list_avatars(limit=10)),
            ('list_avatars_50', lambda: test_database.list_avatars(limit=50)),
            ('get_stats', lambda: test_database.get_database_stats()),
            ('find_by_hash', lambda: test_database.find_avatar_by_hash(
                create_test_avatar_collection(1).avatar.source_image_hash
            )),
        ]
        
        for query_name, query_func in queries:
            results = benchmark_database_operation(
                test_database, query_func, query_name, iterations=5
            )
            
            avg_time = results['execution_time']['avg_seconds']
            print(f"Query '{query_name}' on {dataset_size} avatars: {avg_time:.4f}s avg")
            
            # Queries should remain performant even with large datasets
            if query_name != 'get_stats':  # Stats might be slower with large data
                assert avg_time < 0.5


class TestResourceManagementLargeDatasets:
    """Test resource management with large datasets."""
    
    def test_memory_management_large_operations(self, test_database: PostgreSQLAdapter):
        """Test memory management during large operations."""
        monitor = ResourceMonitor(interval=0.2)
        monitor.start_monitoring()
        
        try:
            generator = TestAvatarGenerator()
            
            # Perform memory-intensive operations
            large_batch_size = 80
            collections = [create_test_avatar_collection(i + 1) for i in range(large_batch_size)]
            
            # Save large batch
            test_database.batch_save_avatars(collections)
            
            # Perform multiple queries
            for i in range(20):
                test_database.list_avatars(limit=50)
                test_database.get_database_stats()
            
        finally:
            resource_metrics = monitor.stop_monitoring()
            summary = monitor.get_resource_summary()
            
            memory_usage = summary['process']['max_memory_mb']
            cpu_usage = summary['process']['max_cpu_percent']
            
            print(f"Resource usage - Memory: {memory_usage:.1f} MB max, CPU: {cpu_usage:.1f}% max")
            
            # Memory usage should be reasonable
            assert memory_usage < 500  # Should not exceed 500MB
    
    def test_connection_handling_large_operations(self, connection_string: str):
        """Test connection handling during large operations."""
        from tests.utils.connection_helpers import ConnectionPool
        
        pool = ConnectionPool(connection_string, min_connections=2, max_connections=8)
        
        try:
            generator = TestAvatarGenerator()
            
            # Use multiple connections for large operations
            connections = []
            for i in range(4):
                conn = pool.get_connection()
                connections.append(conn)
                
                # Each connection processes a portion of the data
                batch_size = 25  # 25 avatars per connection
                collections = [create_test_avatar_collection(i * 100 + j + 1)
                              for j in range(batch_size)]
                
                stats = conn.batch_save_avatars(collections)
                assert stats['successful'] == batch_size
            
            # Verify total data
            test_conn = pool.get_connection()
            total_stats = test_conn.get_database_stats()
            pool.return_connection(test_conn)
            
            assert total_stats['total_avatars'] == 4 * 25  # 100 total avatars
            
            print("Connection handling with large operations: 100 avatars processed across 4 connections")
            
        finally:
            # Clean up connections
            for conn in connections:
                pool.return_connection(conn)
            pool.close_all()


class TestDatasetSizeDefinitions:
    """Define and document the dataset sizes used in testing."""
    
    def test_dataset_size_categories(self):
        """Document the dataset size categories used in testing."""
        # Small datasets: 1-50 avatars (typical unit test scenarios)
        # Medium datasets: 50-200 avatars (integration test scenarios)
        # Large datasets: 200-500 avatars (stress test scenarios)
        # Very large datasets: 500+ avatars (performance/load test scenarios)
        
        size_categories = {
            'small': '1-50 avatars (unit tests)',
            'medium': '50-200 avatars (integration tests)',
            'large': '200-500 avatars (stress tests)',
            'very_large': '500+ avatars (performance/load tests)'
        }
        
        print("Dataset size categories for testing:")
        for category, description in size_categories.items():
            print(f"  {category}: {description}")
        
        # These categories help ensure tests are appropriately scoped
        # and don't unnecessarily slow down development workflows


def _clean_database(adapter: PostgreSQLAdapter):
    """Clean all data from the database."""
    try:
        with adapter.connection.cursor() as cursor:
            cursor.execute("DELETE FROM avatar_metadata")
            cursor.execute("DELETE FROM avatar_variants")
            cursor.execute("DELETE FROM avatars")
            adapter.connection.commit()
    except Exception as e:
        adapter.connection.rollback()
        print(f"Warning: Failed to clean database: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
               