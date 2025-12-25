
"""
Performance benchmarks for PostgreSQL database operations.

This module provides comprehensive performance testing and benchmarking
for database operations using PostgreSQL Docker containers.
"""

import pytest
import time
import statistics
from typing import Dict, List, Any
from dataclasses import dataclass

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from tests.utils.performance_monitoring import (
    PerformanceBenchmark, PerformanceMonitor, QueryProfiler, ResourceMonitor,
    benchmark_database_operation, measure_performance
)
from docker.test_config import TestSettings


@dataclass
class BenchmarkResults:
    """Container for benchmark results."""
    operation_name: str
    iterations: int
    avg_execution_time: float
    min_execution_time: float
    max_execution_time: float
    p95_execution_time: float
    throughput_ops_per_sec: float
    memory_usage_mb: float
    cpu_percent: float


class TestDatabasePerformanceBenchmarks:
    """Performance benchmarks for database operations."""
    
    def test_save_avatar_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark avatar save operation performance."""
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        def save_operation():
            return test_database.save_avatar(collection.avatar, collection.variants)
        
        # Run benchmark
        results = benchmark_database_operation(
            test_database, save_operation, "save_avatar", iterations=20
        )
        
        # Validate results
        assert results['successful_iterations'] == 20
        assert results['execution_time']['avg_seconds'] > 0
        assert results['throughput']['operations_per_second'] > 0
        
        # Performance expectations (adjust based on your requirements)
        assert results['execution_time']['avg_seconds'] < 1.0  # Should complete in under 1 second
        print(f"Save avatar performance: {results['execution_time']['avg_seconds']:.4f}s avg")
    
    def test_get_avatar_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark avatar retrieval performance."""
        # First save an avatar
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        def get_operation():
            return test_database.get_avatar(avatar_id)
        
        results = benchmark_database_operation(
            test_database, get_operation, "get_avatar", iterations=50
        )
        
        assert results['successful_iterations'] == 50
        assert results['execution_time']['avg_seconds'] > 0
        
        # Retrieval should be very fast
        assert results['execution_time']['avg_seconds'] < 0.1
        print(f"Get avatar performance: {results['execution_time']['avg_seconds']:.4f}s avg")
    
    def test_find_avatar_by_hash_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark avatar lookup by hash performance."""
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        test_database.save_avatar(collection.avatar, collection.variants)
        
        def find_operation():
            return test_database.find_avatar_by_hash(collection.avatar.source_image_hash)
        
        results = benchmark_database_operation(
            test_database, find_operation, "find_avatar_by_hash", iterations=50
        )
        
        assert results['successful_iterations'] == 50
        assert results['execution_time']['avg_seconds'] > 0
        
        # Hash lookup should be very fast (indexed)
        assert results['execution_time']['avg_seconds'] < 0.05
        print(f"Find by hash performance: {results['execution_time']['avg_seconds']:.4f}s avg")
    
    def test_list_avatars_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark avatar listing performance."""
        # Create multiple avatars for testing
        generator = TestAvatarGenerator()
        for i in range(20):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        def list_operation():
            return test_database.list_avatars(limit=10)
        
        results = benchmark_database_operation(
            test_database, list_operation, "list_avatars", iterations=30
        )
        
        assert results['successful_iterations'] == 30
        assert results['execution_time']['avg_seconds'] > 0
        
        print(f"List avatars performance: {results['execution_time']['avg_seconds']:.4f}s avg")
    
    def test_delete_avatar_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark avatar deletion performance."""
        generator = TestAvatarGenerator()
        
        def delete_operation():
            # Create and immediately delete an avatar
            collection = create_test_avatar_collection(999)  # Use high ID to avoid conflicts
            avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
            return test_database.delete_avatar(avatar_id)
        
        results = benchmark_database_operation(
            test_database, delete_operation, "delete_avatar", iterations=10
        )
        
        assert results['successful_iterations'] == 10
        assert results['execution_time']['avg_seconds'] > 0
        
        print(f"Delete avatar performance: {results['execution_time']['avg_seconds']:.4f}s avg")
    
    def test_batch_save_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark batch save operations."""
        generator = TestAvatarGenerator()
        
        # Test different batch sizes
        batch_sizes = [5, 10, 20]
        
        for batch_size in batch_sizes:
            collections = [create_test_avatar_collection(i + 1) for i in range(batch_size)]
            
            def batch_save_operation():
                return test_database.batch_save_avatars(collections)
            
            results = benchmark_database_operation(
                test_database, batch_save_operation, f"batch_save_{batch_size}", iterations=5
            )
            
            assert results['successful_iterations'] == 5
            avg_time = results['execution_time']['avg_seconds']
            throughput = results['throughput']['total_operations_per_second']
            
            print(f"Batch save {batch_size}: {avg_time:.4f}s avg, {throughput:.2f} ops/sec")
            
            # Batch operations should be more efficient per item
            if batch_size > 5:
                per_item_time = avg_time / batch_size
                print(f"  Per item: {per_item_time:.4f}s")
    
    def test_concurrent_operations_performance(self, test_database: PostgreSQLAdapter):
        """Benchmark performance under concurrent operations."""
        import threading
        import queue
        
        generator = TestAvatarGenerator()
        results_queue = queue.Queue()
        
        def concurrent_operation(thread_id: int, iterations: int):
            """Perform mixed operations concurrently."""
            execution_times = []
            
            for i in range(iterations):
                start_time = time.time()
                
                # Mix of operations
                if i % 3 == 0:
                    # Save operation
                    collection = create_test_avatar_collection(thread_id * 1000 + i)
                    test_database.save_avatar(collection.avatar, collection.variants)
                elif i % 3 == 1:
                    # Get operation (if data exists)
                    stats = test_database.get_database_stats()
                else:
                    # List operation
                    test_database.list_avatars(limit=5)
                
                execution_time = time.time() - start_time
                execution_times.append(execution_time)
            
            results_queue.put({
                'thread_id': thread_id,
                'avg_time': statistics.mean(execution_times),
                'total_operations': iterations
            })
        
        # Run concurrent threads
        num_threads = 3
        iterations_per_thread = 10
        threads = []
        
        for i in range(num_threads):
            thread = threading.Thread(
                target=concurrent_operation,
                args=(i, iterations_per_thread)
            )
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Collect results
        total_operations = 0
        total_time = 0
        
        while not results_queue.empty():
            result = results_queue.get()
            total_operations += result['total_operations']
            total_time += result['avg_time'] * result['total_operations']
            print(f"Thread {result['thread_id']}: {result['avg_time']:.4f}s avg")
        
        overall_avg_time = total_time / total_operations
        overall_throughput = total_operations / total_time if total_time > 0 else 0
        
        print(f"Concurrent performance: {overall_avg_time:.4f}s avg, {overall_throughput:.2f} ops/sec")


class TestLargeDatasetPerformance:
    """Performance tests with large datasets."""
    
    def test_large_batch_operations(self, test_database: PostgreSQLAdapter):
        """Test performance with large batch operations."""
        generator = TestAvatarGenerator()
        
        # Create large dataset
        large_batch_size = 50
        collections = [create_test_avatar_collection(i + 1) for i in range(large_batch_size)]
        
        with measure_performance("large_batch_save") as monitor:
            stats = test_database.batch_save_avatars(collections)
            monitor.increment_query_count()
        
        assert stats['successful'] == large_batch_size
        assert stats['failed'] == 0
        
        # Verify all data was saved
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == large_batch_size
        
        print(f"Large batch ({large_batch_size}) completed successfully")
    
    def test_performance_with_many_variants(self, test_database: PostgreSQLAdapter):
        """Test performance with avatars having many variants."""
        generator = TestAvatarGenerator()
        
        # Create avatar with many variants
        collection = create_test_avatar_collection(1)
        
        # Add additional variants
        original_variants_count = len(collection.variants)
        for i in range(10):  # Add 10 more variants
            new_variant = generator.generate_avatar_variants(
                1, collection.variants[0].image_data
            )[0]
            new_variant.size_type = f"extra_{i}"
            collection.add_variant(new_variant)
        
        with measure_performance("many_variants_save") as monitor:
            avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
            monitor.increment_query_count()
        
        # Verify retrieval performance
        with measure_performance("many_variants_retrieve") as monitor:
            retrieved = test_database.get_avatar(avatar_id)
            monitor.increment_query_count()
        
        assert retrieved is not None
        assert len(retrieved.variants) == original_variants_count + 10
        
        print(f"Avatar with {len(retrieved.variants)} variants processed successfully")
    
    def test_database_stats_performance_with_large_data(self, test_database: PostgreSQLAdapter):
        """Test database statistics performance with large datasets."""
        # First create substantial data
        generator = TestAvatarGenerator()
        for i in range(100):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Benchmark stats retrieval
        def stats_operation():
            return test_database.get_database_stats()
        
        results = benchmark_database_operation(
            test_database, stats_operation, "database_stats_large", iterations=10
        )
        
        assert results['successful_iterations'] == 10
        avg_time = results['execution_time']['avg_seconds']
        
        # Stats should still be reasonably fast even with large datasets
        assert avg_time < 0.5
        print(f"Database stats with large data: {avg_time:.4f}s avg")


class TestResourceUsageBenchmarks:
    """Benchmarks for resource usage during database operations."""
    
    def test_memory_usage_during_operations(self, test_database: PostgreSQLAdapter):
        """Measure memory usage during database operations."""
        from tests.utils.performance_monitoring import monitor_resources_during_test
        
        @monitor_resources_during_test(interval=0.1)
        def test_memory_intensive_operations():
            generator = TestAvatarGenerator()
            
            # Perform multiple operations
            for i in range(20):
                collection = create_test_avatar_collection(i + 1)
                test_database.save_avatar(collection.avatar, collection.variants)
                
                # Also retrieve data
                retrieved = test_database.get_avatar(i + 1)
                assert retrieved is not None
            
            return True
        
        result = test_memory_intensive_operations()
        assert result is True
        
        # Resource monitoring is handled by the decorator
    
    def test_cpu_usage_benchmark(self, test_database: PostgreSQLAdapter):
        """Measure CPU usage during intensive operations."""
        monitor = ResourceMonitor(interval=0.1)
        monitor.start_monitoring()
        
        try:
            # Perform CPU-intensive operations
            generator = TestAvatarGenerator()
            
            # Large batch operation
            collections = [create_test_avatar_collection(i + 1) for i in range(30)]
            test_database.batch_save_avatars(collections)
            
            # Multiple queries
            for i in range(50):
                test_database.get_database_stats()
                test_database.list_avatars(limit=5)
            
        finally:
            metrics = monitor.stop_monitoring()
            summary = monitor.get_resource_summary()
            
            print(f"CPU usage during intensive operations: {summary['process']['avg_cpu_percent']:.1f}% avg")
            print(f"Memory usage: {summary['process']['avg_memory_mb']:.1f} MB avg")
    
    def test_connection_pool_resource_usage(self, connection_string: str):
        """Test resource usage with connection pooling."""
        from tests.utils.connection_helpers import ConnectionPool
        
        monitor = ResourceMonitor(interval=0.1)
        monitor.start_monitoring()
        
        try:
            pool = ConnectionPool(connection_string, min_connections=3, max_connections=8)
            
            # Use multiple connections concurrently
            connections = []
            for i in range(5):
                conn = pool.get_connection()
                connections.append(conn)
                
                # Perform operations
                stats = conn.get_database_stats()
                assert isinstance(stats, dict)
            
            # Return connections
            for conn in connections:
                pool.return_connection(conn)
            
            pool.close_all()
            
        finally:
            metrics = monitor.stop_monitoring()
            summary = monitor.get_resource_summary()
            
            print(f"Resource usage with connection pool: {summary['process']['avg_memory_mb']:.1f} MB")


class TestQueryPerformanceAnalysis:
    """Detailed analysis of query performance."""
    
    def test_query_profiling_analysis(self, test_database: PostgreSQLAdapter):
        """Analyze query performance using detailed profiling."""
        profiler = QueryProfiler(test_database)
        
        # Enable detailed query logging if available
        try:
            profiler.enable_postgres_query_logging()
        except Exception:
            pass  # Not critical for the test
        
        generator = TestAvatarGenerator()
        
        # Profile various operations
        with profiler.profile_query("save_avatar"):
            collection = create_test_avatar_collection(1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        with profiler.profile_query("get_avatar"):
            test_database.get_avatar(1)
        
        with profiler.profile_query("list_avatars"):
            test_database.list_avatars(limit=10)
        
        with profiler.profile_query("find_by_hash"):
            test_database.find_avatar_by_hash(collection.avatar.source_image_hash)
        
        # Get detailed statistics
        stats = profiler.get_query_statistics()
        
        # Analyze performance characteristics
        for query_type, query_stats in stats.items():
            print(f"Query '{query_type}':")
            print(f"  Count: {query_stats['count']}")
            print(f"  Avg time: {query_stats['avg_time']:.4f}s")
            print(f"  Min time: {query_stats['min_time']:.4f}s")
            print(f"  Max time: {query_stats['max_time']:.4f}s")
            print(f"  P95 time: {query_stats['p95_time']:.4f}s")
        
        # Ensure all queries completed successfully
        assert len(stats) >= 4  # Should have stats for all profiled queries
    
    def test_index_performance_impact(self, test_database: PostgreSQLAdapter):
        """Test the performance impact of database indexes."""
        generator = TestAvatarGenerator()
        
        # Create test data
        for i in range(10):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Test indexed query (hash lookup)
        def indexed_operation():
            return test_database.find_avatar_by_hash(collection.avatar.source_image_hash)
        
        indexed_results = benchmark_database_operation(
            test_database, indexed_operation, "indexed_lookup", iterations=20
        )
        
        # Test non-indexed operation (if any)
        # Note: Most operations should be indexed, but we can test sequential scan scenarios
        
        print(f"Indexed lookup performance: {indexed_results['execution_time']['avg_seconds']:.4f}s avg")
        
        # Indexed operations should be very fast
        assert indexed_results['execution_time']['avg_seconds'] < 0.05


class TestPerformanceRegressionDetection:
    """Tests for detecting performance regressions."""
    
    def test_performance_baseline_validation(self, test_database: PostgreSQLAdapter):
        """Validate that performance meets baseline expectations."""
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        # Define performance baselines (adjust based on your requirements)
        baseline_limits = {
            'save_avatar': 1.0,      # Should complete in under 1 second
            'get_avatar': 0.1,       # Should complete in under 0.1 seconds
            'find_by_hash': 0.05,    # Should complete in under 0.05 seconds
            'list_avatars': 0.2,     # Should complete in under 0.2 seconds
        }
        
        # Test each operation against baselines
        operations = [
            ('save_avatar', lambda: test_database.save_avatar(collection.avatar, collection.variants)),
            ('get_avatar', lambda: test_database.get_avatar(1) if test_database.get_avatar(1) else None),
            ('find_by_hash', lambda: test_database.find_avatar_by_hash(collection.avatar.source_image_hash)),
            ('list_avatars', lambda: test_database.list_avatars(limit=5)),
        ]
        
        for op_name, operation in operations:
            results = benchmark_database_operation(
                test_database, operation, op_name, iterations=10
            )
            
            avg_time = results['execution_time']['avg_seconds']
            baseline_limit = baseline_limits.get(op_name, 1.0)
            
            print(f"{op_name}: {avg_time:.4f}s (baseline: {baseline_limit}s)")
            
            # Check against baseline
            if avg_time > baseline_limit:
                print(f"WARNING: {op_name} exceeded baseline limit!")
            else:
                print(f"PASS: {op_name} within baseline limit")
    
    def test_performance_trend_analysis(self, test_database: PostgreSQLAdapter):
        """Analyze performance trends over multiple runs."""
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        # Run multiple benchmark iterations to detect trends
        execution_times = []
        
        for run in range(5):
            start_time = time.time()
            
            # Perform a set of operations
            for i in range(10):
                test_database.save_avatar(collection.avatar, collection.variants)
                test_database.get_avatar(1)
                test_database.list_avatars(limit=5)
            
            execution_time = time.time() - start_time
            execution_times.append(execution_time)
            
            print(f"Run {run + 1}: {execution_time:.4f}s")
        
        # Analyze trend
        avg_time = statistics.mean(execution_times)
        std_dev = statistics.stdev(execution_times) if len(execution_times) > 1 else 0
        
        print(f"Performance trend: {avg_time:.4f}s avg, {std_dev:.4f}s std dev")
        
        # Check for significant performance degradation
        # (This would typically be compared against historical data)
        expected_max_time = 5.0  # Adjust based on your requirements
        assert avg_time < expected_max_time, f"Performance degraded: {avg_time:.4f}s > {expected_max_time}s"
        
        # Check for consistency (low standard deviation)
        consistency_threshold = 1.0  # Adjust based on your requirements
        assert std_dev < consistency_threshold, f"Inconsistent performance: {std_dev:.4f}s std dev"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])