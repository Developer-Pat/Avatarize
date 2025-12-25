"""
Integration tests for connection failure and recovery scenarios.

This module tests how the system handles database connection failures,
automatic reconnection, and recovery mechanisms.
"""

import pytest
import time
import threading
from unittest.mock import patch, MagicMock
from typing import Dict, Any, List

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from tests.utils.connection_helpers import (
    ConnectionRetry, HealthChecker, ConnectionPool, DatabaseConnectionManager
)
from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from docker.test_config import TestDatabaseConfig


class TestConnectionFailureRecovery:
    """Test connection failure detection and recovery mechanisms."""
    
    def test_automatic_reconnection_on_failure(self, test_database: PostgreSQLAdapter):
        """Test automatic reconnection when connection is lost."""
        # Ensure we have a working connection
        health_checker = HealthChecker(test_database)
        assert health_checker.is_healthy()
        
        # Simulate connection failure by closing it
        test_database.connection.close()
        
        # Try an operation - should reconnect automatically
        stats = test_database.get_database_stats()
        assert isinstance(stats, dict)
        
        # Verify connection is working again
        assert health_checker.is_healthy()
    
    def test_connection_retry_with_exponential_backoff(self, connection_string: str):
        """Test connection retry with exponential backoff strategy."""
        # Track retry attempts and timing
        retry_attempts = []
        original_sleep = time.sleep
        
        def mock_sleep(seconds):
            retry_attempts.append(seconds)
            original_sleep(0.01)  # Short sleep for testing
        
        # Mock connection to fail first few times
        original_connect = PostgreSQLAdapter.connect
        
        call_count = 0
        def mock_connect(self):
            nonlocal call_count
            call_count += 1
            if call_count <= 3:
                raise Exception(f"Connection failed attempt {call_count}")
            return original_connect(self)
        
        with patch.object(PostgreSQLAdapter, 'connect', mock_connect), \
             patch('time.sleep', mock_sleep):
            
            @ConnectionRetry(max_attempts=5, delay=0.1)
            def connect_with_retry():
                adapter = PostgreSQLAdapter(connection_string)
                return adapter.connect()
            
            result = connect_with_retry()
            assert result is True
            
            # Verify exponential backoff was used
            assert len(retry_attempts) == 3  # 3 failures, 3 retries
            assert retry_attempts[0] == 0.1  # First delay
            assert retry_attempts[1] == 0.2  # Second delay (2x)
            assert retry_attempts[2] == 0.4  # Third delay (4x)
    
    def test_health_checker_recovery_detection(self, test_database: PostgreSQLAdapter):
        """Test health checker's ability to detect recovery."""
        health_checker = HealthChecker(test_database)
        
        # Initially healthy
        assert health_checker.is_healthy()
        
        # Simulate temporary failure
        original_connection = test_database.connection
        test_database.connection = None
        
        # Should detect failure
        assert not health_checker.is_healthy()
        
        # Restore connection
        test_database.connection = original_connection
        
        # Should detect recovery
        assert health_checker.is_healthy()
        
        # Test wait_for_healthy with recovery
        test_database.connection = None  # Simulate failure again
        
        def restore_connection():
            time.sleep(0.5)
            test_database.connection = original_connection
        
        # Start thread to restore connection after delay
        recovery_thread = threading.Thread(target=restore_connection)
        recovery_thread.start()
        
        # Wait for recovery - should succeed
        assert health_checker.wait_for_healthy(timeout=2, interval=0.1)
        
        recovery_thread.join()
    
    def test_connection_pool_recovery(self, connection_string: str):
        """Test connection pool recovery from failed connections."""
        from tests.utils.connection_helpers import ConnectionPool
        
        pool = ConnectionPool(connection_string, min_connections=2, max_connections=5)
        
        # Get a connection
        adapter = pool.get_connection()
        
        # Simulate connection failure
        adapter.connection.close()
        
        # Return the failed connection
        pool.return_connection(adapter)
        
        # Get another connection - pool should provide a healthy one
        healthy_adapter = pool.get_connection()
        assert healthy_adapter.connection is not None
        
        # Verify it's working
        health_checker = HealthChecker(healthy_adapter)
        assert health_checker.is_healthy()
        
        # Return and clean up
        pool.return_connection(healthy_adapter)
        pool.close_all()
    
    def test_database_connection_manager_recovery(self, connection_string: str):
        """Test DatabaseConnectionManager recovery scenarios."""
        # Test normal operation
        with DatabaseConnectionManager(connection_string) as adapter:
            assert adapter.connection is not None
            stats = adapter.get_database_stats()
            assert isinstance(stats, dict)
        
        # Test with connection failure during operation
        call_count = 0
        
        def mock_connect_with_failure(self):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # First connect succeeds
                return PostgreSQLAdapter.connect(self)
            elif call_count == 2:
                # Second connect fails (simulating mid-operation failure)
                raise Exception("Connection lost during operation")
            else:
                # Subsequent connects should retry and succeed
                return PostgreSQLAdapter.connect(self)
        
        with patch.object(PostgreSQLAdapter, 'connect', mock_connect_with_failure):
            manager = DatabaseConnectionManager(connection_string, max_retries=3)
            
            # Enter context - should succeed
            adapter = manager.__enter__()
            assert adapter.connection is not None
            
            # Simulate connection loss during operation
            adapter.connection.close()
            
            # Try another operation - should recover
            stats = adapter.get_database_stats()
            assert isinstance(stats, dict)
            
            # Exit context
            manager.__exit__(None, None, None)


class TestNetworkFailureScenarios:
    """Test scenarios simulating network failures and interruptions."""
    
    def test_intermittent_network_failures(self, test_database: PostgreSQLAdapter):
        """Test handling of intermittent network failures."""
        health_checker = HealthChecker(test_database)
        
        # Simulate multiple intermittent failures
        for i in range(3):
            # Cause failure
            original_connection = test_database.connection
            test_database.connection = None
            
            # Verify failure detected
            assert not health_checker.is_healthy()
            
            # Restore connection
            test_database.connection = original_connection
            
            # Verify recovery detected
            assert health_checker.is_healthy()
            
            # Perform operations to ensure everything works
            stats = test_database.get_database_stats()
            assert isinstance(stats, dict)
    
    def test_long_network_outage_recovery(self, test_database: PostgreSQLAdapter):
        """Test recovery after prolonged network outage."""
        health_checker = HealthChecker(test_database)
        
        # Simulate long outage by closing connection
        test_database.connection.close()
        
        # Wait and then restore
        time.sleep(1)
        
        # System should recover when connection is restored
        stats = test_database.get_database_stats()  # This should trigger reconnection
        assert isinstance(stats, dict)
        assert health_checker.is_healthy()
    
    def test_partial_network_failure(self, connection_string: str):
        """Test handling of partial network failures (some operations fail)."""
        # Mock specific operations to fail while others succeed
        original_execute = PostgreSQLAdapter.save_avatar
        
        def mock_save_avatar_failing(self, avatar, variants):
            # Fail on first attempt, succeed on retry
            if not hasattr(self, '_retry_count'):
                self._retry_count = 0
            
            self._retry_count += 1
            if self._retry_count <= 2:
                raise Exception("Temporary network failure")
            
            return original_execute(self, avatar, variants)
        
        with patch.object(PostgreSQLAdapter, 'save_avatar', mock_save_avatar_failing):
            adapter = PostgreSQLAdapter(connection_string)
            adapter.connect()
            
            generator = TestAvatarGenerator()
            collection = create_test_avatar_collection(1)
            
            # Should eventually succeed after retries
            avatar_id = adapter.save_avatar(collection.avatar, collection.variants)
            assert avatar_id is not None
            
            adapter.disconnect()


class TestResourceExhaustionScenarios:
    """Test scenarios involving resource exhaustion."""
    
    def test_connection_limit_exhaustion(self, connection_string: str):
        """Test behavior when database connection limit is reached."""
        from tests.utils.connection_helpers import ConnectionPool
        
        # Create multiple pools to simulate high connection usage
        pools = []
        connections = []
        
        try:
            # Create multiple connections to simulate high load
            for i in range(8):  # PostgreSQL default max_connections is typically 100
                pool = ConnectionPool(connection_string, min_connections=1, max_connections=2)
                pools.append(pool)
                
                conn = pool.get_connection()
                connections.append(conn)
                
                # Verify connection works
                stats = conn.get_database_stats()
                assert isinstance(stats, dict)
            
            # All connections should be working
            for conn in connections:
                health_checker = HealthChecker(conn)
                assert health_checker.is_healthy()
                
        finally:
            # Clean up all connections and pools
            for conn, pool in zip(connections, pools):
                pool.return_connection(conn)
                pool.close_all()
    
    def test_memory_pressure_scenario(self, test_database: PostgreSQLAdapter):
        """Test operations under memory pressure conditions."""
        from tests.utils.performance_monitoring import ResourceMonitor
        
        monitor = ResourceMonitor(interval=0.1)
        monitor.start_monitoring()
        
        try:
            # Perform memory-intensive operations
            generator = TestAvatarGenerator()
            
            # Create multiple large avatars
            for i in range(10):
                collection = create_test_avatar_collection(i + 1)
                
                # Add large image data
                for variant in collection.variants:
                    variant.image_data = b"x" * (1024 * 1024)  # 1MB per variant
                    variant.file_size = len(variant.image_data)
                
                test_database.save_avatar(collection.avatar, collection.variants)
            
            # Verify operations completed
            stats = test_database.get_database_stats()
            assert stats['total_avatars'] == 10
            
        finally:
            metrics = monitor.stop_monitoring()
            
            # Log resource usage for analysis
            summary = monitor.get_resource_summary()
            assert 'process' in summary
            assert 'memory_mb' in summary['process']


class TestRecoveryValidation:
    """Test validation that recovery mechanisms work correctly."""
    
    def test_data_integrity_after_recovery(self, test_database: PostgreSQLAdapter):
        """Verify data integrity is maintained after connection recovery."""
        from tests.utils.state_verification import DataIntegrityChecker
        
        # Create test data
        generator = TestAvatarGenerator()
        collections = []
        
        for i in range(5):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
            collections.append(collection)
        
        # Verify initial integrity
        checker = DataIntegrityChecker(test_database)
        initial_integrity = checker.run_full_integrity_check()
        assert initial_integrity['overall_integrity']
        
        # Simulate connection failure and recovery
        test_database.connection.close()
        
        # Perform operations that should trigger reconnection
        recovered_stats = test_database.get_database_stats()
        assert isinstance(recovered_stats, dict)
        
        # Verify integrity after recovery
        recovered_integrity = checker.run_full_integrity_check()
        assert recovered_integrity['overall_integrity']
        
        # Compare data
        assert initial_integrity['table_counts'] == recovered_integrity['table_counts']
    
    def test_transaction_recovery_scenario(self, test_database: PostgreSQLAdapter):
        """Test transaction recovery after connection failure."""
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        
        # Start a transaction
        with test_database.connection.cursor() as cursor:
            # Insert avatar
            cursor.execute("""
                INSERT INTO avatars (original_filename, source_image_hash)
                VALUES (%s, %s)
                RETURNING id
            """, (collection.avatar.original_filename, collection.avatar.source_image_hash))
            avatar_id = cursor.fetchone()[0]
            
            # Simulate connection failure before commit
            test_database.connection.close()
            
            # This should rollback the transaction
            try:
                test_database.connection.commit()
            except Exception:
                test_database.connection.rollback()
        
        # Verify transaction was rolled back (no data persisted)
        avatar = test_database.get_avatar(avatar_id)
        assert avatar is None
    
    def test_application_level_recovery_mechanisms(self, connection_string: str):
        """Test application-level recovery mechanisms."""
        from tests.utils.connection_helpers import managed_connection
        
        # Test managed_connection with failure scenarios
        attempts = []
        
        def mock_connect_with_failures(self):
            attempts.append(1)
            if len(attempts) <= 2:
                raise Exception("Connection failed")
            return PostgreSQLAdapter.connect(self)
        
        with patch.object(PostgreSQLAdapter, 'connect', mock_connect_with_failures):
            # Should eventually succeed after retries
            with managed_connection(connection_string, max_retries=3) as adapter:
                stats = adapter.get_database_stats()
                assert isinstance(stats, dict)
            
            assert len(attempts) == 3  # 2 failures + 1 success


class TestPerformanceUnderFailureConditions:
    """Test performance characteristics under failure conditions."""
    
    def test_performance_degradation_during_failures(self, test_database: PostgreSQLAdapter):
        """Measure performance impact during connection failures."""
        from tests.utils.performance_monitoring import PerformanceMonitor
        
        monitor = PerformanceMonitor()
        
        # Baseline performance
        monitor.start_monitoring()
        for i in range(10):
            test_database.get_database_stats()
        baseline_metrics = monitor.stop_monitoring()
        
        # Performance with simulated failures
        monitor.start_monitoring()
        
        failure_count = 0
        for i in range(10):
            try:
                if i % 3 == 0:  # Simulate intermittent failures
                    failure_count += 1
                    # Close connection to simulate failure
                    test_database.connection.close()
                
                test_database.get_database_stats()
            except Exception:
                # Operation will fail but system should recover
                pass
        
        failure_metrics = monitor.stop_monitoring()
        
        # With failures, we expect more errors and potentially longer execution time
        assert failure_metrics.error_count >= failure_count
        
        # Log performance comparison
        print(f"Baseline: {baseline_metrics.execution_time:.4f}s, "
              f"With failures: {failure_metrics.execution_time:.4f}s")
    
    def test_recovery_time_measurement(self, test_database: PostgreSQLAdapter):
        """Measure time taken for system recovery."""
        health_checker = HealthChecker(test_database)
        
        # Measure recovery time
        start_time = time.time()
        
        # Simulate failure
        test_database.connection.close()
        
        # Wait for recovery
        recovery_success = health_checker.wait_for_healthy(timeout=10, interval=0.1)
        recovery_time = time.time() - start_time
        
        assert recovery_success
        assert recovery_time < 5.0  # Should recover within 5 seconds
        
        print(f"Recovery time: {recovery_time:.4f}s")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])