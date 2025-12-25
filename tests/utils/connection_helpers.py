"""
Database connection helpers for PostgreSQL testing.

This module provides utilities for managing database connections with
retry logic, connection pooling, health monitoring, and error handling
for Phase 3 test requirements.
"""

import time
import logging
import threading
import psutil
from contextlib import contextmanager
from typing import Dict, Any, Optional, Generator, List, Callable
from functools import wraps
from datetime import datetime

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.base import DatabaseAdapter
from docker.test_config import TestSettings


logger = logging.getLogger(__name__)


class ConnectionRetry:
    """
    Decorator for automatic connection retry with exponential backoff.
    """
    
    def __init__(self, max_attempts: int = 5, delay: float = 2.0):
        self.max_attempts = max_attempts
        self.delay = delay
    
    def __call__(self, func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(self.max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    logger.warning(f"Attempt {attempt + 1} failed: {e}")
                    if attempt < self.max_attempts - 1:
                        sleep_time = self.delay * (2 ** attempt)  # Exponential backoff
                        logger.info(f"Retrying in {sleep_time:.2f} seconds...")
                        time.sleep(sleep_time)
            
            logger.error(f"All {self.max_attempts} attempts failed")
            raise last_exception
        
        return wrapper


class DatabaseConnectionManager:
    """
    Context manager for database connections with automatic management.
    """
    
    def __init__(self, connection_string: str, max_retries: int = 5):
        self.connection_string = connection_string
        self.max_retries = max_retries
        self.adapter: Optional[PostgreSQLAdapter] = None
    
    def __enter__(self) -> PostgreSQLAdapter:
        """Enter context and establish connection."""
        self.adapter = PostgreSQLAdapter(self.connection_string)
        
        # Connect with retry logic
        for attempt in range(self.max_retries):
            try:
                if self.adapter.connect():
                    logger.info(f"Database connection established (attempt {attempt + 1})")
                    return self.adapter
            except Exception as e:
                logger.warning(f"Connection attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
        
        raise ConnectionError(f"Failed to connect to database after {self.max_retries} attempts")
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context and close connection."""
        if self.adapter:
            self.adapter.disconnect()
            logger.info("Database connection closed")


class HealthChecker:
    """
    Utility for checking database health and connection status.
    """
    
    def __init__(self, adapter: PostgreSQLAdapter):
        self.adapter = adapter
    
    def is_healthy(self) -> bool:
        """Check if database connection is healthy."""
        try:
            if not self.adapter.connection:
                return False
            
            # Execute a simple query to verify connection
            with self.adapter.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                return result[0] == 1
        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False
    
    def wait_for_healthy(self, timeout: int = 30, interval: int = 2) -> bool:
        """Wait for database to become healthy."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if self.is_healthy():
                logger.info("Database is healthy")
                return True
            logger.info("Waiting for database to become healthy...")
            time.sleep(interval)
        
        logger.error(f"Database did not become healthy within {timeout} seconds")
        return False


class ConnectionPool:
    """
    Simple connection pool for database connections.
    """
    
    def __init__(self, connection_string: str, min_connections: int = 1, max_connections: int = 10):
        self.connection_string = connection_string
        self.min_connections = min_connections
        self.max_connections = max_connections
        self.available_connections: List[PostgreSQLAdapter] = []
        self.in_use_connections: List[PostgreSQLAdapter] = []
        self.lock = threading.Lock()
        
        # Initialize minimum connections
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Initialize the connection pool with minimum connections."""
        for _ in range(self.min_connections):
            try:
                adapter = PostgreSQLAdapter(self.connection_string)
                if adapter.connect():
                    self.available_connections.append(adapter)
            except Exception as e:
                logger.warning(f"Failed to initialize connection: {e}")
    
    def get_connection(self) -> PostgreSQLAdapter:
        """Get a connection from the pool."""
        with self.lock:
            if self.available_connections:
                # Return an available connection
                adapter = self.available_connections.pop()
                self.in_use_connections.append(adapter)
                return adapter
            elif len(self.in_use_connections) < self.max_connections:
                # Create a new connection
                try:
                    adapter = PostgreSQLAdapter(self.connection_string)
                    if adapter.connect():
                        self.in_use_connections.append(adapter)
                        return adapter
                except Exception as e:
                    logger.error(f"Failed to create new connection: {e}")
                    raise ConnectionError("Failed to create database connection")
            else:
                # Wait for a connection to become available
                raise ConnectionError("Connection pool exhausted")
    
    def return_connection(self, adapter: PostgreSQLAdapter):
        """Return a connection to the pool."""
        with self.lock:
            if adapter in self.in_use_connections:
                self.in_use_connections.remove(adapter)
                
                # Check if connection is still healthy
                health_checker = HealthChecker(adapter)
                if health_checker.is_healthy() and len(self.available_connections) < self.max_connections:
                    self.available_connections.append(adapter)
                else:
                    # Close unhealthy connection
                    adapter.disconnect()
    
    def close_all(self):
        """Close all connections in the pool."""
        with self.lock:
            for adapter in self.available_connections + self.in_use_connections:
                try:
                    adapter.disconnect()
                except Exception as e:
                    logger.warning(f"Error closing connection: {e}")
            
            self.available_connections.clear()
            self.in_use_connections.clear()


@contextmanager
def managed_connection(connection_string: str, max_retries: int = 5) -> Generator[PostgreSQLAdapter, None, None]:
    """
    Context manager for managed database connections.
    
    Args:
        connection_string: Database connection string
        max_retries: Maximum number of connection retry attempts
    
    Yields:
        PostgreSQLAdapter: Connected database adapter
    
    Raises:
        ConnectionError: If connection fails after all retries
    """
    manager = DatabaseConnectionManager(connection_string, max_retries)
    adapter = manager.__enter__()
    try:
        yield adapter
    finally:
        manager.__exit__(None, None, None)


def test_connection(connection_string: str, timeout: int = 30) -> bool:
    """
    Test database connection with timeout.
    
    Args:
        connection_string: Database connection string
        timeout: Maximum time to wait for connection (seconds)
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        with DatabaseConnectionManager(connection_string) as adapter:
            health_checker = HealthChecker(adapter)
            return health_checker.wait_for_healthy(timeout)
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        return False


def get_connection_info(adapter: PostgreSQLAdapter) -> Dict[str, Any]:
    """
    Get detailed connection information.
    
    Args:
        adapter: Database adapter
    
    Returns:
        Dict with connection information
    """
    try:
        with adapter.connection.cursor() as cursor:
            # Get PostgreSQL version
            cursor.execute("SELECT version()")
            version = cursor.fetchone()[0]
            
            # Get database name
            cursor.execute("SELECT current_database()")
            database_name = cursor.fetchone()[0]
            
            # Get connection count
            cursor.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()")
            connection_count = cursor.fetchone()[0]
            
            return {
                "version": version,
                "database_name": database_name,
                "connection_count": connection_count,
                "connection_string": adapter.connection_string
            }
    except Exception as e:
        logger.error(f"Failed to get connection info: {e}")
        return {}


class ConnectionErrorHandler:
    """
    Enhanced error handling for database connections with detailed logging
    and recovery strategies.
    """
    
    def __init__(self, adapter: PostgreSQLAdapter):
        self.adapter = adapter
        self.error_count = 0
        self.last_error_time = None
        self.error_history: List[Dict[str, Any]] = []
    
    def handle_connection_error(self, error: Exception, operation: str = "unknown") -> Dict[str, Any]:
        """
        Handle connection errors with detailed logging and recovery analysis.
        
        Args:
            error: The exception that occurred
            operation: Name of the operation that failed
        
        Returns:
            Dictionary with error handling details
        """
        error_info = {
            'timestamp': datetime.now(),
            'operation': operation,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'connection_state': self._get_connection_state(),
            'system_resources': self._get_system_resources()
        }
        
        self.error_count += 1
        self.last_error_time = datetime.now()
        self.error_history.append(error_info)
        
        # Log detailed error information
        logger.error(f"Connection error in {operation}: {error}")
        logger.debug(f"Error details: {error_info}")
        
        # Determine recovery strategy
        recovery_strategy = self._determine_recovery_strategy(error)
        error_info['recovery_strategy'] = recovery_strategy
        
        return error_info
    
    def _get_connection_state(self) -> Dict[str, Any]:
        """Get current connection state information."""
        try:
            if not self.adapter.connection:
                return {'status': 'disconnected', 'details': 'No active connection'}
            
            with self.adapter.connection.cursor() as cursor:
                cursor.execute("SELECT pg_is_in_recovery(), pg_postmaster_start_time()")
                result = cursor.fetchone()
                
                return {
                    'status': 'connected',
                    'in_recovery': result[0],
                    'start_time': result[1],
                    'transaction_status': self.adapter.connection.get_transaction_status()
                }
        except Exception as e:
            return {'status': 'unknown', 'error': str(e)}
    
    def _get_system_resources(self) -> Dict[str, Any]:
        """Get system resource information."""
        try:
            return {
                'cpu_percent': psutil.cpu_percent(interval=0.1),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_usage': psutil.disk_usage('/').percent,
                'network_connections': len(psutil.net_connections())
            }
        except Exception as e:
            return {'error': str(e)}
    
    def _determine_recovery_strategy(self, error: Exception) -> str:
        """Determine appropriate recovery strategy based on error type."""
        error_str = str(error).lower()
        
        if 'connection' in error_str or 'timeout' in error_str:
            return 'reconnect'
        elif 'deadlock' in error_str:
            return 'retry_with_delay'
        elif 'constraint' in error_str:
            return 'validate_data'
        elif 'permission' in error_str:
            return 'check_permissions'
        elif 'syntax' in error_str:
            return 'validate_query'
        else:
            return 'unknown'
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of recent errors."""
        if not self.error_history:
            return {'total_errors': 0}
        
        recent_errors = self.error_history[-10:]  # Last 10 errors
        
        error_types = {}
        for error in recent_errors:
            error_type = error['error_type']
            error_types[error_type] = error_types.get(error_type, 0) + 1
        
        return {
            'total_errors': self.error_count,
            'recent_errors': len(recent_errors),
            'error_types': error_types,
            'last_error_time': self.last_error_time,
            'most_common_operation': max(
                [e['operation'] for e in recent_errors],
                key=lambda x: [e['operation'] for e in recent_errors].count(x)
            ) if recent_errors else None
        }


class MigrationConnectionManager:
    """
    Specialized connection manager for database migration operations
    with rollback support and version tracking.
    """
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.adapter: Optional[PostgreSQLAdapter] = None
        self.migration_version: Optional[str] = None
    
    def __enter__(self) -> PostgreSQLAdapter:
        """Enter migration context with enhanced connection management."""
        self.adapter = PostgreSQLAdapter(self.connection_string)
        
        if not self.adapter.connect():
            raise ConnectionError("Failed to establish migration connection")
        
        # Set connection parameters for migrations
        with self.adapter.connection.cursor() as cursor:
            cursor.execute("SET statement_timeout = 30000")  # 30 second timeout
            cursor.execute("SET lock_timeout = 10000")       # 10 second lock timeout
        
        logger.info("Migration connection established with enhanced settings")
        return self.adapter
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit migration context with proper cleanup."""
        if self.adapter:
            if exc_type is not None:
                logger.warning(f"Migration failed, rolling back: {exc_val}")
                self.adapter.connection.rollback()
            else:
                self.adapter.connection.commit()
            
            self.adapter.disconnect()
            logger.info("Migration connection closed")


class ConcurrentConnectionTester:
    """
    Utility for testing concurrent database connections and operations.
    """
    
    def __init__(self, connection_string: str, max_connections: int = 10):
        self.connection_string = connection_string
        self.max_connections = max_connections
        self.results: List[Dict[str, Any]] = []
        self.lock = threading.Lock()
    
    def test_concurrent_operations(self, operations: List[Callable],
                                 timeout: int = 30) -> Dict[str, Any]:
        """
        Test concurrent database operations.
        
        Args:
            operations: List of callable operations to execute concurrently
            timeout: Maximum execution time in seconds
        
        Returns:
            Dictionary with test results
        """
        threads = []
        start_time = time.time()
        
        def worker(operation: Callable, worker_id: int):
            try:
                with managed_connection(self.connection_string) as adapter:
                    operation_start = time.time()
                    result = operation(adapter)
                    operation_time = time.time() - operation_start
                    
                    with self.lock:
                        self.results.append({
                            'worker_id': worker_id,
                            'success': True,
                            'execution_time': operation_time,
                            'result': result,
                            'timestamp': datetime.now()
                        })
            except Exception as e:
                with self.lock:
                    self.results.append({
                        'worker_id': worker_id,
                        'success': False,
                        'error': str(e),
                        'timestamp': datetime.now()
                    })
        
        # Start worker threads
        for i, operation in enumerate(operations[:self.max_connections]):
            thread = threading.Thread(target=worker, args=(operation, i))
            thread.start()
            threads.append(thread)
        
        # Wait for completion or timeout
        for thread in threads:
            thread.join(timeout=timeout)
        
        total_time = time.time() - start_time
        
        # Analyze results
        successful_ops = [r for r in self.results if r['success']]
        failed_ops = [r for r in self.results if not r['success']]
        
        execution_times = [r['execution_time'] for r in successful_ops]
        
        return {
            'total_operations': len(operations),
            'successful_operations': len(successful_ops),
            'failed_operations': len(failed_ops),
            'total_execution_time': total_time,
            'avg_execution_time': sum(execution_times) / len(execution_times) if execution_times else 0,
            'max_execution_time': max(execution_times) if execution_times else 0,
            'min_execution_time': min(execution_times) if execution_times else 0,
            'errors': [r['error'] for r in failed_ops],
            'throughput': len(successful_ops) / total_time if total_time > 0 else 0
        }


# Enhanced utility functions for Phase 3 requirements
def create_migration_connection(connection_string: str) -> MigrationConnectionManager:
    """Create a specialized connection manager for migrations."""
    return MigrationConnectionManager(connection_string)


def test_concurrent_connections(connection_string: str, num_connections: int = 5,
                              timeout: int = 10) -> Dict[str, Any]:
    """
    Test multiple concurrent database connections.
    
    Args:
        connection_string: Database connection string
        num_connections: Number of concurrent connections to test
        timeout: Connection timeout in seconds
    
    Returns:
        Dictionary with connection test results
    """
    tester = ConcurrentConnectionTester(connection_string, num_connections)
    
    def connection_test(adapter):
        # Simple connection test operation
        with adapter.connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            return cursor.fetchone()[0]
    
    operations = [connection_test] * num_connections
    return tester.test_concurrent_operations(operations, timeout)


def get_detailed_connection_metrics(adapter: PostgreSQLAdapter) -> Dict[str, Any]:
    """
    Get detailed connection metrics including PostgreSQL statistics.
    
    Args:
        adapter: Database adapter
    
    Returns:
        Dictionary with detailed connection metrics
    """
    try:
        with adapter.connection.cursor() as cursor:
            # Connection statistics
            cursor.execute("""
                SELECT
                    count(*) as total_connections,
                    count(*) FILTER (WHERE state = 'active') as active_connections,
                    count(*) FILTER (WHERE state = 'idle') as idle_connections,
                    count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
                FROM pg_stat_activity
                WHERE datname = current_database()
            """)
            conn_stats = cursor.fetchone()
            
            # Database statistics
            cursor.execute("""
                SELECT
                    xact_commit, xact_rollback,
                    tup_inserted, tup_updated, tup_deleted,
                    tup_fetched, tup_returned
                FROM pg_stat_database
                WHERE datname = current_database()
            """)
            db_stats = cursor.fetchone()
            
            # Lock information
            cursor.execute("""
                SELECT
                    count(*) as total_locks,
                    count(*) FILTER (WHERE granted = true) as granted_locks,
                    count(*) FILTER (WHERE granted = false) as waiting_locks
                FROM pg_locks
                WHERE database = (SELECT oid FROM pg_database WHERE datname = current_database())
            """)
            lock_stats = cursor.fetchone()
            
            return {
                'connection_statistics': {
                    'total_connections': conn_stats[0],
                    'active_connections': conn_stats[1],
                    'idle_connections': conn_stats[2],
                    'idle_in_transaction': conn_stats[3]
                },
                'database_statistics': {
                    'transactions_committed': db_stats[0],
                    'transactions_rolled_back': db_stats[1],
                    'tuples_inserted': db_stats[2],
                    'tuples_updated': db_stats[3],
                    'tuples_deleted': db_stats[4],
                    'tuples_fetched': db_stats[5],
                    'tuples_returned': db_stats[6]
                },
                'lock_statistics': {
                    'total_locks': lock_stats[0],
                    'granted_locks': lock_stats[1],
                    'waiting_locks': lock_stats[2]
                },
                'timestamp': datetime.now()
            }
    except Exception as e:
        logger.error(f"Failed to get connection metrics: {e}")
        return {'error': str(e)}


# Export commonly used utilities
__all__ = [
    'ConnectionRetry',
    'DatabaseConnectionManager',
    'HealthChecker',
    'ConnectionPool',
    'ConnectionErrorHandler',
    'MigrationConnectionManager',
    'ConcurrentConnectionTester',
    'managed_connection',
    'test_connection',
    'get_connection_info',
    'create_migration_connection',
    'test_concurrent_connections',
    'get_detailed_connection_metrics'
]