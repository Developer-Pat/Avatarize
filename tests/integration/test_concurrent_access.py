
"""
Integration tests for concurrent database access scenarios.

This module tests how the system handles multiple simultaneous operations,
including race conditions, locking behavior, and concurrent data modifications.
"""

import pytest
import time
import threading
import queue
import random
from typing import Dict, List, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.models import Avatar, AvatarVariant, AvatarCollection
from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from tests.utils.state_verification import DataIntegrityChecker, verify_database_empty
from tests.utils.performance_monitoring import PerformanceMonitor, ResourceMonitor
from docker.test_config import TestSettings


class TestConcurrentReadOperations:
    """Test concurrent read operations on the database."""
    
    def test_concurrent_avatar_retrieval(self, test_database: PostgreSQLAdapter):
        """Test multiple threads retrieving avatars concurrently."""
        generator = TestAvatarGenerator()
        
        # Create test data
        avatar_ids = []
        for i in range(10):
            collection = create_test_avatar_collection(i + 1)
            avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
            avatar_ids.append(avatar_id)
        
        results_queue = queue.Queue()
        errors = []
        
        def retrieve_avatar(avatar_id: int, thread_id: int):
            """Retrieve avatar in a thread."""
            try:
                start_time = time.time()
                avatar = test_database.get_avatar(avatar_id)
                execution_time = time.time() - start_time
                
                if avatar:
                    results_queue.put({
                        'thread_id': thread_id,
                        'avatar_id': avatar_id,
                        'execution_time': execution_time,
                        'success': True
                    })
                else:
                    errors.append(f"Thread {thread_id}: Avatar {avatar_id} not found")
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error retrieving avatar {avatar_id}: {e}")
        
        # Launch concurrent retrieval threads
        threads = []
        for i, avatar_id in enumerate(avatar_ids):
            thread = threading.Thread(
                target=retrieve_avatar,
                args=(avatar_id, i)
            )
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=10.0)  # 10 second timeout
        
        # Collect results
        successful_retrievals = 0
        while not results_queue.empty():
            result = results_queue.get()
            successful_retrievals += 1
            print(f"Thread {result['thread_id']}: Retrieved avatar {result['avatar_id']} in {result['execution_time']:.4f}s")
        
        # Verify all retrievals were successful
        assert successful_retrievals == len(avatar_ids)
        assert len(errors) == 0
        
        print(f"Concurrent avatar retrieval: {successful_retrievals} successful retrievals")
    
    def test_concurrent_list_operations(self, test_database: PostgreSQLAdapter):
        """Test multiple threads listing avatars concurrently."""
        generator = TestAvatarGenerator()
        
        # Create substantial test data
        for i in range(50):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        results_queue = queue.Queue()
        errors = []
        
        def list_avatars(thread_id: int, limit: int, offset: int):
            """List avatars in a thread."""
            try:
                start_time = time.time()
                avatars = test_database.list_avatars(limit=limit, offset=offset)
                execution_time = time.time() - start_time
                
                results_queue.put({
                    'thread_id': thread_id,
                    'avatars_count': len(avatars),
                    'execution_time': execution_time,
                    'success': True
                })
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error listing avatars: {e}")
        
        # Launch concurrent list operations with different parameters
        threads = []
        for i in range(8):  # 8 concurrent list operations
            limit = random.randint(5, 20)
            offset = random.randint(0, 30)
            
            thread = threading.Thread(
                target=list_avatars,
                args=(i, limit, offset)
            )
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=10.0)
        
        # Collect results
        successful_operations = 0
        total_avatars_listed = 0
        
        while not results_queue.empty():
            result = results_queue.get()
            successful_operations += 1
            total_avatars_listed += result['avatars_count']
            print(f"Thread {result['thread_id']}: Listed {result['avatars_count']} avatars in {result['execution_time']:.4f}s")
        
        # Verify all operations were successful
        assert successful_operations == len(threads)
        assert len(errors) == 0
        
        print(f"Concurrent list operations: {successful_operations} successful operations, {total_avatars_listed} total avatars listed")
    
    def test_concurrent_stats_operations(self, test_database: PostgreSQLAdapter):
        """Test multiple threads retrieving database statistics concurrently."""
        generator = TestAvatarGenerator()
        
        # Create test data
        for i in range(20):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        results_queue = queue.Queue()
        errors = []
        
        def get_stats(thread_id: int):
            """Get database stats in a thread."""
            try:
                start_time = time.time()
                stats = test_database.get_database_stats()
                execution_time = time.time() - start_time
                
                results_queue.put({
                    'thread_id': thread_id,
                    'total_avatars': stats['total_avatars'],
                    'execution_time': execution_time,
                    'success': True
                })
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error getting stats: {e}")
        
        # Launch concurrent stats operations
        threads = []
        for i in range(12):  # 12 concurrent stats operations
            thread = threading.Thread(target=get_stats, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=10.0)
        
        # Collect results and verify consistency
        successful_operations = 0
        stats_values = []
        
        while not results_queue.empty():
            result = results_queue.get()
            successful_operations += 1
            stats_values.append(result['total_avatars'])
            print(f"Thread {result['thread_id']}: Stats retrieved in {result['execution_time']:.4f}s")
        
        # All stats operations should return the same value
        assert len(set(stats_values)) == 1  # All values should be identical
        assert stats_values[0] == 20  # Should match our test data
        assert successful_operations == len(threads)
        assert len(errors) == 0
        
        print(f"Concurrent stats operations: {successful_operations} successful operations, consistent results")


class TestConcurrentWriteOperations:
    """Test concurrent write operations on the database."""
    
    def test_concurrent_avatar_creation(self, test_database: PostgreSQLAdapter):
        """Test multiple threads creating avatars concurrently."""
        generator = TestAvatarGenerator()
        
        results_queue = queue.Queue()
        errors = []
        created_avatar_ids = set()
        
        def create_avatar(thread_id: int, avatar_number: int):
            """Create avatar in a thread."""
            try:
                collection = create_test_avatar_collection(avatar_number)
                start_time = time.time()
                avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
                execution_time = time.time() - start_time
                
                if avatar_id:
                    created_avatar_ids.add(avatar_id)
                    results_queue.put({
                        'thread_id': thread_id,
                        'avatar_id': avatar_id,
                        'execution_time': execution_time,
                        'success': True
                    })
                else:
                    errors.append(f"Thread {thread_id}: Failed to create avatar {avatar_number}")
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error creating avatar {avatar_number}: {e}")
        
        # Launch concurrent creation threads
        threads = []
        total_avatars = 15
        
        for i in range(total_avatars):
            thread = threading.Thread(
                target=create_avatar,
                args=(i, i + 1)  # thread_id, avatar_number
            )
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=10.0)
        
        # Collect results
        successful_creations = 0
        while not results_queue.empty():
            result = results_queue.get()
            successful_creations += 1
            print(f"Thread {result['thread_id']}: Created avatar {result['avatar_id']} in {result['execution_time']:.4f}s")
        
        # Verify all creations were successful and unique
        assert successful_creations == total_avatars
        assert len(created_avatar_ids) == total_avatars  # All IDs should be unique
        assert len(errors) == 0
        
        # Verify database state
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == total_avatars
        
        print(f"Concurrent avatar creation: {successful_creations} successful creations, {len(created_avatar_ids)} unique avatars")
    
    def test_concurrent_batch_operations(self, test_database: PostgreSQLAdapter):
        """Test multiple threads performing batch operations concurrently."""
        generator = TestAvatarGenerator()
        
        results_queue = queue.Queue()
        errors = []
        
        def batch_operation(thread_id: int, batch_size: int):
            """Perform batch operation in a thread."""
            try:
                collections = [create_test_avatar_collection(thread_id * 100 + i + 1) 
                              for i in range(batch_size)]
                
                start_time = time.time()
                stats = test_database.batch_save_avatars(collections)
                execution_time = time.time() - start_time
                
                results_queue.put({
                    'thread_id': thread_id,
                    'batch_size': batch_size,
                    'successful': stats['successful'],
                    'failed': stats['failed'],
                    'execution_time': execution_time,
                    'success': True
                })
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error in batch operation: {e}")
        
        # Launch concurrent batch operations
        threads = []
        batch_sizes = [5, 8, 6, 7]  # Different batch sizes per thread
        
        for i, batch_size in enumerate(batch_sizes):
            thread = threading.Thread(
                target=batch_operation,
                args=(i, batch_size)
            )
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=30.0)  # Longer timeout for batch operations
        
        # Collect results
        total_successful = 0
        total_failed = 0
        
        while not results_queue.empty():
            result = results_queue.get()
            total_successful += result['successful']
            total_failed += result['failed']
            print(f"Thread {result['thread_id']}: Batch {result['batch_size']} - "
                  f"{result['successful']} successful, {result['failed']} failed in {result['execution_time']:.4f}s")
        
        # Verify all operations completed
        assert len(errors) == 0
        
        # Verify database state
        db_stats = test_database.get_database_stats()
        assert db_stats['total_avatars'] == total_successful
        
        print(f"Concurrent batch operations: {total_successful} total successful, {total_failed} total failed")


class TestMixedConcurrentOperations:
    """Test mixed read and write operations concurrently."""
    
    def test_read_write_concurrency(self, test_database: PostgreSQLAdapter):
        """Test mixed read and write operations running concurrently."""
        generator = TestAvatarGenerator()
        
        # Create initial data
        initial_avatars = 10
        for i in range(initial_avatars):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        results_queue = queue.Queue()
        errors = []
        
        def read_operation(thread_id: int):
            """Perform read operations."""
            try:
                operations = 0
                start_time = time.time()
                
                # Perform multiple read operations
                for i in range(5):
                    # Random read operation
                    op_type = random.choice(['get', 'list', 'stats'])
                    
                    if op_type == 'get':
                        avatar_id = random.randint(1, initial_avatars)
                        test_database.get_avatar(avatar_id)
                    elif op_type == 'list':
                        test_database.list_avatars(limit=random.randint(5, 15))
                    else:  # stats
                        test_database.get_database_stats()
                    
                    operations += 1
                
                execution_time = time.time() - start_time
                results_queue.put({
                    'thread_id': thread_id,
                    'type': 'read',
                    'operations': operations,
                    'execution_time': execution_time,
                    'success': True
                })
            except Exception as e:
                errors.append(f"Read thread {thread_id}: Error: {e}")
        
        def write_operation(thread_id: int):
            """Perform write operations."""
            try:
                operations = 0
                start_time = time.time()
                
                # Perform multiple write operations
                for i in range(3):
                    collection = create_test_avatar_collection(initial_avatars + thread_id * 10 + i + 1)
                    test_database.save_avatar(collection.avatar, collection.variants)
                    operations += 1
                
                execution_time = time.time() - start_time
                results_queue.put({
                    'thread_id': thread_id,
                    'type': 'write',
                    'operations': operations,
                    'execution_time': execution_time,
                    'success': True
                })
            except Exception as e:
                errors.append(f"Write thread {thread_id}: Error: {e}")
        
        # Launch mixed operations
        threads = []
        
        # Read threads
        for i in range(6):
            thread = threading.Thread(target=read_operation, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Write threads  
        for i in range(4):
            thread = threading.Thread(target=write_operation, args=(i + 10,))  # Different thread IDs
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=20.0)
        
        # Collect results
        read_operations = 0
        write_operations = 0
        
        while not results_queue.empty():
            result = results_queue.get()
            if result['type'] == 'read':
                read_operations += result['operations']
            else:
                write_operations += result['operations']
            
            print(f"Thread {result['thread_id']} ({result['type']}): "
                  f"{result['operations']} operations in {result['execution_time']:.4f}s")
        
        # Verify operations completed
        assert len(errors) == 0
        
        # Verify final database state
        final_stats = test_database.get_database_stats()
        expected_avatars = initial_avatars + (4 * 3)  # 4 write threads * 3 operations each
        assert final_stats['total_avatars'] == expected_avatars
        
        print(f"Mixed concurrent operations: {read_operations} read operations, {write_operations} write operations")
    
    def test_concurrent_updates_same_avatar(self, test_database: PostgreSQLAdapter):
        """Test concurrent updates to the same avatar."""
        generator = TestAvatarGenerator()
        
        # Create initial avatar
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        results_queue = queue.Queue()
        errors = []
        update_count = 0
        
        def update_avatar(thread_id: int):
            """Update avatar in a thread."""
            nonlocal update_count
            
            try:
                # Get current avatar
                current = test_database.get_avatar(avatar_id)
                if not current:
                    errors.append(f"Thread {thread_id}: Avatar not found")
                    return
                
                # Create updated collection with modified metadata
                updated_collection = create_test_avatar_collection(1)
                updated_collection.avatar.metadata[f'updated_by_thread_{thread_id}'] = str(time.time())
                
                # Save updated avatar
                start_time = time.time()
                updated_id = test_database.save_avatar(updated_collection.avatar, updated_collection.variants)
                execution_time = time.time() - start_time
                
                if updated_id == avatar_id:  # Should be same avatar (upsert)
                    update_count += 1
                    results_queue.put({
                        'thread_id': thread_id,
                        'avatar_id': updated_id,
                        'execution_time': execution_time,
                        'success': True
                    })
                else:
                    errors.append(f"Thread {thread_id}: Unexpected avatar ID {updated_id}")
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error updating avatar: {e}")
        
        # Launch concurrent update threads
        threads = []
        for i in range(8):
            thread = threading.Thread(target=update_avatar, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=10.0)
        
        # Collect results
        successful_updates = 0
        while not results_queue.empty():
            result = results_queue.get()
            successful_updates += 1
            print(f"Thread {result['thread_id']}: Updated avatar {result['avatar_id']} in {result['execution_time']:.4f}s")
        
        # Verify updates completed (some may fail due to conflicts, which is expected)
        assert successful_updates > 0  # At least some updates should succeed
        assert update_count == successful_updates
        
        # Verify final avatar state
        final_avatar = test_database.get_avatar(avatar_id)
        assert final_avatar is not None
        
        # Should have metadata from at least one thread
        assert len(final_avatar.avatar.metadata) > 0
        
        print(f"Concurrent avatar updates: {successful_updates} successful updates out of {len(threads)} attempts")


class TestConcurrentConnectionManagement:
    """Test concurrent connection management scenarios."""
    
    def test_connection_pool_concurrent_usage(self, connection_string: str):
        """Test connection pool with concurrent usage."""
        from tests.utils.connection_helpers import ConnectionPool
        
        pool = ConnectionPool(connection_string, min_connections=3, max_connections=10)
        
        results_queue = queue.Queue()
        errors = []
        
        def use_connection(thread_id: int, operations: int):
            """Use connection from pool in a thread."""
            try:
                connection = pool.get_connection()
                
                operation_times = []
                for i in range(operations):
                    start_time = time.time()
                    
                    # Perform various operations
                    if i % 3 == 0:
                        stats = connection.get_database_stats()
                    elif i % 3 == 1:
                        avatars = connection.list_avatars(limit=5)
                    else:
                        # Create a temporary avatar
                        generator = TestAvatarGenerator()
                        collection = create_test_avatar_collection(thread_id * 100 + i + 1)
                        connection.save_avatar(collection.avatar, collection.variants)
                    
                    operation_time = time.time() - start_time
                    operation_times.append(operation_time)
                
                # Return connection to pool
                pool.return_connection(connection)
                
                avg_time = sum(operation_times) / len(operation_times)
                results_queue.put({
                    'thread_id': thread_id,
                    'operations': operations,
                    'avg_operation_time': avg_time,
                    'success': True
                })
                
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error using connection: {e}")
        
        # Launch concurrent connection users
        threads = []
        for i in range(8):  # 8 threads using connections concurrently
            thread = threading.Thread(
                target=use_connection,
                args=(i, 5)  # thread_id, operations
            )
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=30.0)
        
        # Collect results
        successful_operations = 0
        while not results_queue.empty():
            result = results_queue.get()
            successful_operations += 1
            print(f"Thread {result['thread_id']}: {result['operations']} operations, "
                  f"{result['avg_operation_time']:.4f}s avg per operation")
        
        # Verify operations completed
        assert successful_operations == len(threads)
        assert len(errors) == 0
        
        # Clean up pool
        pool.close_all()
        
        print(f"Connection pool concurrent usage: {successful_operations} threads completed successfully")
    
    def test_concurrent_connection_establishment(self, connection_string: str):
        """Test concurrent connection establishment."""
        results_queue = queue.Queue()
        errors = []
        
        def establish_connection(thread_id: int):
            """Establish database connection in a thread."""
            try:
                start_time = time.time()
                adapter = PostgreSQLAdapter(connection_string)
                connected = adapter.connect()
                connection_time = time.time() - start_time
                
                if connected:
                    # Perform a simple operation to verify connection
                    stats = adapter.get_database_stats()
                    adapter.disconnect()
                    
                    results_queue.put({
                        'thread_id': thread_id,
                        'connection_time': connection_time,
                        'success': True
                    })
                else:
                    errors.append(f"Thread {thread_id}: Failed to establish connection")
            except Exception as e:
                errors.append(f"Thread {thread_id}: Error establishing connection: {e}")
        
        # Launch concurrent connection establishment
        threads = []
        for i in range(6):  # 6 concurrent connection attempts
            thread = threading.Thread(target=establish_connection, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=10.0)
        
        # Collect results
        successful_connections = 0
        while not results_queue.empty():
            result = results_queue.get()
            successful_connections += 1
            print(f"Thread {result['thread_id']}: Connection established in {result['connection_time']:.4f}s")
        
        # Verify connections were established
        assert successful_connections == len(threads)
        assert len(errors) == 0
        
        print(f"Concurrent connection establishment: {successful_connections} successful connections")


class TestConcurrencyStressTests:
    """Stress tests for concurrent database operations."""
    
    def test_high_concurrency_stress_test(self, test_database: PostgreSQLAdapter):
        """Stress test with high concurrency levels."""
        generator = TestAvatarGenerator()
        
        # Use ThreadPoolExecutor for better management of many threads
        with ThreadPoolExecutor(max_workers=16) as executor:
            futures = []
            
            # Submit mixed operations
            for i in range(50):  # 50 concurrent operations
                if i % 3 == 0:
                    # Read operation
                    future = executor.submit(
                        lambda: test_database.get_database_stats()
                    )
                elif i % 3 == 1:
                    # List operation
                    future = executor.submit(
                        lambda: test_database.list_avatars(limit=10)
                    )
                else:
                    # Write operation (if we have data)
                    collection = create_test_avatar_collection(1000 + i)
                    future = executor.submit(
                        lambda c=collection: test_database.save_avatar(c.avatar, c.variants)
                    )
                
                futures.append(future)
            
            # Wait for all operations to complete
            completed = 0
            errors = 0
            
            for future in as_completed(futures, timeout=30.0):
                try:
                    result = future.result()
                    completed += 1
                except Exception as e:
                    errors += 1
                    print(f"Operation failed: {e}")
            
            # Verify most operations completed successfully
            success_rate = completed / len(futures)
            assert success_rate >= 0.9  # At least 90% success rate
            print(f"High concurrency stress test: {completed}/{len(futures)} operations completed "
                  f"({success_rate:.1%} success rate), {errors} errors")
    
    def test_concurrent_data_integrity_verification(self, test_database: PostgreSQLAdapter):
        """Verify data integrity after concurrent operations."""
        generator = TestAvatarGenerator()
        
        # Create initial data
        initial_avatars = 20
        for i in range(initial_avatars):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
        
        # Run concurrent operations
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = []
            
            # Mixed operations
            for i in range(30):
                if i % 4 == 0:
                    # Read
                    futures.append(executor.submit(
                        lambda: test_database.get_database_stats()
                    ))
                elif i % 4 == 1:
                    # List
                    futures.append(executor.submit(
                        lambda: test_database.list_avatars(limit=15)
                    ))
                elif i % 4 == 2:
                    # Create new avatar
                    collection = create_test_avatar_collection(initial_avatars + i + 1)
                    futures.append(executor.submit(
                        lambda c=collection: test_database.save_avatar(c.avatar, c.variants)
                    ))
                else:
                    # Delete operation (delete some avatars)
                    avatar_id = random.randint(1, initial_avatars)
                    futures.append(executor.submit(
                        lambda aid=avatar_id: test_database.delete_avatar(aid)
                    ))
            
            # Wait for completion
            for future in as_completed(futures, timeout=20.0):
                try:
                    future.result()
                except Exception as e:
                    print(f"Concurrent operation failed: {e}")
        
        # Verify data integrity after all concurrent operations
        checker = DataIntegrityChecker(test_database)
        integrity_results = checker.run_full_integrity_check()
        
        assert integrity_results['overall_integrity']
        print("Data integrity maintained after concurrent operations")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])