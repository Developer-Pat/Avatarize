"""
Performance monitoring utilities for PostgreSQL testing.

This module provides utilities for tracking test execution times,
database performance metrics, resource monitoring, and advanced
benchmarking for Phase 3 requirements.
"""

import time
import logging
import threading
import psutil
import statistics
from contextlib import contextmanager
from typing import Dict, List, Any, Optional, Callable, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter


logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """Container for performance metrics."""
    execution_time: float
    memory_usage_mb: float
    cpu_percent: float
    query_count: int
    error_count: int
    timestamp: datetime


class PerformanceMonitor:
    """
    Monitor performance metrics during test execution.
    """
    
    def __init__(self):
        self.metrics: List[PerformanceMetrics] = []
        self.start_time: Optional[float] = None
        self.start_memory: Optional[float] = None
        self.query_count = 0
        self.error_count = 0
        self.process = psutil.Process()
    
    def start_monitoring(self):
        """Start performance monitoring."""
        self.start_time = time.time()
        self.start_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        self.query_count = 0
        self.error_count = 0
        logger.info("Performance monitoring started")
    
    def stop_monitoring(self) -> PerformanceMetrics:
        """
        Stop performance monitoring and return metrics.
        
        Returns:
            PerformanceMetrics object with collected metrics
        """
        if self.start_time is None:
            raise RuntimeError("Monitoring not started")
        
        end_time = time.time()
        execution_time = end_time - self.start_time
        
        end_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        memory_usage = end_memory - (self.start_memory or 0)
        
        cpu_percent = self.process.cpu_percent()
        
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=memory_usage,
            cpu_percent=cpu_percent,
            query_count=self.query_count,
            error_count=self.error_count,
            timestamp=datetime.now()
        )
        
        self.metrics.append(metrics)
        logger.info(f"Performance monitoring stopped: {metrics}")
        
        return metrics
    
    def increment_query_count(self):
        """Increment query counter."""
        self.query_count += 1
    
    def increment_error_count(self):
        """Increment error counter."""
        self.error_count += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get summary of all collected metrics.
        
        Returns:
            Dictionary with performance summary
        """
        if not self.metrics:
            return {}
        
        execution_times = [m.execution_time for m in self.metrics]
        memory_usages = [m.memory_usage_mb for m in self.metrics]
        cpu_percents = [m.cpu_percent for m in self.metrics]
        query_counts = [m.query_count for m in self.metrics]
        
        return {
            'total_tests': len(self.metrics),
            'avg_execution_time': sum(execution_times) / len(execution_times),
            'min_execution_time': min(execution_times),
            'max_execution_time': max(execution_times),
            'avg_memory_usage_mb': sum(memory_usages) / len(memory_usages),
            'max_memory_usage_mb': max(memory_usages),
            'avg_cpu_percent': sum(cpu_percents) / len(cpu_percents),
            'max_cpu_percent': max(cpu_percents),
            'total_queries': sum(query_counts),
            'total_errors': sum(m.error_count for m in self.metrics),
            'monitoring_period': {
                'start': self.metrics[0].timestamp,
                'end': self.metrics[-1].timestamp,
                'duration': (self.metrics[-1].timestamp - self.metrics[0].timestamp).total_seconds()
            }
        }


class QueryProfiler:
    """
    Profile database queries for performance analysis.
    """
    
    def __init__(self, adapter: PostgreSQLAdapter):
        self.adapter = adapter
        self.query_times: Dict[str, List[float]] = {}
        self.active_queries: Dict[str, float] = {}
    
    @contextmanager
    def profile_query(self, query_type: str = "unknown"):
        """
        Context manager for profiling query execution time.
        
        Args:
            query_type: Type of query for categorization
        
        Yields:
            None
        """
        start_time = time.time()
        
        try:
            yield
        finally:
            execution_time = time.time() - start_time
            
            # Store query time
            if query_type not in self.query_times:
                self.query_times[query_type] = []
            self.query_times[query_type].append(execution_time)
            
            logger.debug(f"Query '{query_type}' executed in {execution_time:.4f}s")
    
    def get_query_statistics(self) -> Dict[str, Dict[str, float]]:
        """
        Get statistics for all profiled queries.
        
        Returns:
            Dictionary with query statistics by type
        """
        statistics = {}
        
        for query_type, times in self.query_times.items():
            if times:
                statistics[query_type] = {
                    'count': len(times),
                    'total_time': sum(times),
                    'avg_time': sum(times) / len(times),
                    'min_time': min(times),
                    'max_time': max(times),
                    'p95_time': sorted(times)[int(len(times) * 0.95)] if len(times) > 1 else times[0]
                }
        
        return statistics
    
    def enable_postgres_query_logging(self):
        """Enable PostgreSQL query logging for detailed profiling."""
        try:
            with self.adapter.connection.cursor() as cursor:
                # Enable query timing
                cursor.execute("SET log_min_duration_statement = 0")
                cursor.execute("SET log_statement = 'all'")
                self.adapter.connection.commit()
                logger.info("PostgreSQL query logging enabled")
        except Exception as e:
            logger.warning(f"Failed to enable PostgreSQL query logging: {e}")


class ResourceMonitor:
    """
    Monitor system resources during test execution.
    """
    
    def __init__(self, interval: float = 1.0):
        self.interval = interval
        self.monitoring = False
        self.thread: Optional[threading.Thread] = None
        self.metrics: List[Dict[str, Any]] = []
        self.process = psutil.Process()
    
    def start_monitoring(self):
        """Start resource monitoring in background thread."""
        if self.monitoring:
            logger.warning("Resource monitoring already running")
            return
        
        self.monitoring = True
        self.metrics.clear()
        
        def monitor_loop():
            while self.monitoring:
                try:
                    # System metrics
                    cpu_percent = psutil.cpu_percent(interval=None)
                    memory = psutil.virtual_memory()
                    disk_io = psutil.disk_io_counters()
                    network_io = psutil.net_io_counters()
                    
                    # Process metrics
                    process_memory = self.process.memory_info().rss / 1024 / 1024  # MB
                    process_cpu = self.process.cpu_percent()
                    
                    metric = {
                        'timestamp': datetime.now(),
                        'system': {
                            'cpu_percent': cpu_percent,
                            'memory_percent': memory.percent,
                            'memory_available_gb': memory.available / 1024 / 1024 / 1024,
                            'disk_read_bytes': disk_io.read_bytes if disk_io else 0,
                            'disk_write_bytes': disk_io.write_bytes if disk_io else 0,
                            'network_sent_bytes': network_io.bytes_sent if network_io else 0,
                            'network_recv_bytes': network_io.bytes_recv if network_io else 0
                        },
                        'process': {
                            'memory_mb': process_memory,
                            'cpu_percent': process_cpu,
                            'threads': self.process.num_threads()
                        }
                    }
                    
                    self.metrics.append(metric)
                    
                except Exception as e:
                    logger.error(f"Error in resource monitoring: {e}")
                
                time.sleep(self.interval)
        
        self.thread = threading.Thread(target=monitor_loop, daemon=True)
        self.thread.start()
        logger.info("Resource monitoring started")
    
    def stop_monitoring(self) -> List[Dict[str, Any]]:
        """
        Stop resource monitoring and return collected metrics.
        
        Returns:
            List of collected resource metrics
        """
        self.monitoring = False
        if self.thread:
            self.thread.join(timeout=5.0)
        
        logger.info(f"Resource monitoring stopped. Collected {len(self.metrics)} samples")
        return self.metrics
    
    def get_resource_summary(self) -> Dict[str, Any]:
        """
        Get summary of resource usage.
        
        Returns:
            Dictionary with resource usage summary
        """
        if not self.metrics:
            return {}
        
        system_cpu = [m['system']['cpu_percent'] for m in self.metrics]
        system_memory = [m['system']['memory_percent'] for m in self.metrics]
        process_memory = [m['process']['memory_mb'] for m in self.metrics]
        process_cpu = [m['process']['cpu_percent'] for m in self.metrics]
        
        return {
            'monitoring_duration_seconds': len(self.metrics) * self.interval,
            'system': {
                'avg_cpu_percent': sum(system_cpu) / len(system_cpu),
                'max_cpu_percent': max(system_cpu),
                'avg_memory_percent': sum(system_memory) / len(system_memory),
                'max_memory_percent': max(system_memory)
            },
            'process': {
                'avg_memory_mb': sum(process_memory) / len(process_memory),
                'max_memory_mb': max(process_memory),
                'avg_cpu_percent': sum(process_cpu) / len(process_cpu),
                'max_cpu_percent': max(process_cpu)
            }
        }


class PerformanceBenchmark:
    """
    Run performance benchmarks for database operations.
    """
    
    def __init__(self, adapter: PostgreSQLAdapter):
        self.adapter = adapter
        self.monitor = PerformanceMonitor()
        self.profiler = QueryProfiler(adapter)
    
    def benchmark_operation(self, operation: Callable, operation_name: str, 
                          iterations: int = 10) -> Dict[str, Any]:
        """
        Benchmark a database operation.
        
        Args:
            operation: Callable to benchmark
            operation_name: Name of the operation
            iterations: Number of iterations to run
        
        Returns:
            Dictionary with benchmark results
        """
        execution_times = []
        
        for i in range(iterations):
            self.monitor.start_monitoring()
            
            start_time = time.time()
            try:
                with self.profiler.profile_query(operation_name):
                    operation()
                execution_times.append(time.time() - start_time)
            except Exception as e:
                logger.error(f"Benchmark iteration {i + 1} failed: {e}")
                self.monitor.increment_error_count()
            finally:
                self.monitor.stop_monitoring()
        
        if not execution_times:
            return {'error': 'All benchmark iterations failed'}
        
        # Calculate statistics
        avg_time = sum(execution_times) / len(execution_times)
        min_time = min(execution_times)
        max_time = max(execution_times)
        
        # Sort for percentile calculation
        sorted_times = sorted(execution_times)
        p95_time = sorted_times[int(len(sorted_times) * 0.95)]
        
        results = {
            'operation': operation_name,
            'iterations': iterations,
            'successful_iterations': len(execution_times),
            'execution_time': {
                'avg_seconds': avg_time,
                'min_seconds': min_time,
                'max_seconds': max_time,
                'p95_seconds': p95_time,
                'total_seconds': sum(execution_times)
            },
            'throughput': {
                'operations_per_second': 1 / avg_time if avg_time > 0 else 0,
                'total_operations_per_second': len(execution_times) / sum(execution_times) if sum(execution_times) > 0 else 0
            },
            'query_statistics': self.profiler.get_query_statistics()
        }
        
        logger.info(f"Benchmark completed for {operation_name}: {results}")
        return results


# Utility functions for common performance monitoring tasks
@contextmanager
def measure_performance(operation_name: str = "unknown"):
    """
    Context manager for measuring operation performance.
    
    Args:
        operation_name: Name of the operation being measured
    
    Yields:
        PerformanceMonitor instance
    """
    monitor = PerformanceMonitor()
    monitor.start_monitoring()
    
    try:
        yield monitor
    finally:
        metrics = monitor.stop_monitoring()
        logger.info(f"Performance for '{operation_name}': {metrics.execution_time:.4f}s")


def benchmark_database_operation(adapter: PostgreSQLAdapter, operation: Callable, 
                               operation_name: str, iterations: int = 10) -> Dict[str, Any]:
    """Run benchmark for database operation."""
    benchmark = PerformanceBenchmark(adapter)
    return benchmark.benchmark_operation(operation, operation_name, iterations)


def monitor_resources_during_test(interval: float = 1.0) -> Callable:
    """
    Decorator for monitoring resources during test execution.
    
    Args:
        interval: Monitoring interval in seconds
    
    Returns:
        Decorator function
    """
    def decorator(test_func):
        def wrapper(*args, **kwargs):
            monitor = ResourceMonitor(interval)
            monitor.start_monitoring()
            
            try:
                result = test_func(*args, **kwargs)
                metrics = monitor.stop_monitoring()
                
                # Log resource summary
                summary = monitor.get_resource_summary()
                logger.info(f"Resource usage during test: {summary}")
                
                return result
            except Exception as e:
                monitor.stop_monitoring()
                raise e
        
        return wrapper
    return decorator


class AdvancedPerformanceAnalyzer:
    """
    Advanced performance analysis with statistical analysis and trend detection.
    """
    
    def __init__(self, adapter: PostgreSQLAdapter):
        self.adapter = adapter
        self.performance_history: List[Dict[str, Any]] = []
    
    def analyze_performance_trends(self, metrics_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze performance trends from historical metrics.
        
        Args:
            metrics_history: List of performance metrics over time
        
        Returns:
            Dictionary with trend analysis
        """
        if len(metrics_history) < 2:
            return {'error': 'Insufficient data for trend analysis'}
        
        execution_times = [m.get('execution_time', 0) for m in metrics_history]
        memory_usages = [m.get('memory_usage_mb', 0) for m in metrics_history]
        query_counts = [m.get('query_count', 0) for m in metrics_history]
        
        # Calculate trends
        time_trend = self._calculate_trend(execution_times)
        memory_trend = self._calculate_trend(memory_usages)
        query_trend = self._calculate_trend(query_counts)
        
        # Detect anomalies
        time_anomalies = self._detect_anomalies(execution_times)
        memory_anomalies = self._detect_anomalies(memory_usages)
        
        return {
            'trends': {
                'execution_time': time_trend,
                'memory_usage': memory_trend,
                'query_count': query_trend
            },
            'anomalies': {
                'execution_time': time_anomalies,
                'memory_usage': memory_anomalies
            },
            'statistics': {
                'execution_time': self._calculate_statistics(execution_times),
                'memory_usage': self._calculate_statistics(memory_usages),
                'query_count': self._calculate_statistics(query_counts)
            }
        }
    
    def _calculate_trend(self, values: List[float]) -> Dict[str, Any]:
        """Calculate trend direction and strength."""
        if len(values) < 2:
            return {'direction': 'stable', 'strength': 0}
        
        # Simple linear regression for trend
        x = list(range(len(values)))
        y = values
        
        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y))
        sum_x2 = sum(xi * xi for xi in x)
        
        try:
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
        except ZeroDivisionError:
            slope = 0
        
        # Determine trend direction and strength
        if slope > 0.1:
            direction = 'increasing'
            strength = min(abs(slope) * 10, 1.0)
        elif slope < -0.1:
            direction = 'decreasing'
            strength = min(abs(slope) * 10, 1.0)
        else:
            direction = 'stable'
            strength = 0
        
        return {
            'direction': direction,
            'strength': strength,
            'slope': slope,
            'r_squared': self._calculate_r_squared(x, y, slope)
        }
    
    def _calculate_r_squared(self, x: List[int], y: List[float], slope: float) -> float:
        """Calculate R-squared value for trend line."""
        if len(x) < 2:
            return 0
        
        y_mean = statistics.mean(y)
        ss_total = sum((yi - y_mean) ** 2 for yi in y)
        
        # Calculate predicted values
        intercept = statistics.mean(y) - slope * statistics.mean(x)
        y_pred = [slope * xi + intercept for xi in x]
        ss_residual = sum((yi - y_pred_i) ** 2 for yi, y_pred_i in zip(y, y_pred))
        
        try:
            return 1 - (ss_residual / ss_total)
        except ZeroDivisionError:
            return 0
    
    def _detect_anomalies(self, values: List[float]) -> List[Tuple[int, float]]:
        """Detect anomalies using IQR method."""
        if len(values) < 4:
            return []
        
        q1 = statistics.quantiles(values, n=4)[0]
        q3 = statistics.quantiles(values, n=4)[2]
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        anomalies = []
        for i, value in enumerate(values):
            if value < lower_bound or value > upper_bound:
                anomalies.append((i, value))
        
        return anomalies
    
    def _calculate_statistics(self, values: List[float]) -> Dict[str, float]:
        """Calculate comprehensive statistics for values."""
        if not values:
            return {}
        
        return {
            'mean': statistics.mean(values),
            'median': statistics.median(values),
            'stdev': statistics.stdev(values) if len(values) > 1 else 0,
            'variance': statistics.variance(values) if len(values) > 1 else 0,
            'min': min(values),
            'max': max(values),
            'range': max(values) - min(values),
            'q1': statistics.quantiles(values, n=4)[0] if len(values) >= 4 else values[0],
            'q3': statistics.quantiles(values, n=4)[2] if len(values) >= 4 else values[-1]
        }


class StressTestRunner:
    """
    Run stress tests with increasing load to identify performance limits.
    """
    
    def __init__(self, adapter: PostgreSQLAdapter):
        self.adapter = adapter
        self.results: List[Dict[str, Any]] = []
    
    def run_stress_test(self, operation: Callable, operation_name: str,
                       load_levels: List[int] = [1, 5, 10, 25, 50, 100],
                       duration_per_level: int = 30) -> Dict[str, Any]:
        """
        Run stress test with increasing load levels.
        
        Args:
            operation: Operation to stress test
            operation_name: Name of the operation
            load_levels: List of concurrent operations per level
            duration_per_level: Duration per load level in seconds
        
        Returns:
            Dictionary with stress test results
        """
        stress_results = {}
        
        for load_level in load_levels:
            logger.info(f"Running stress test at load level {load_level}")
            
            level_result = self._run_load_level(
                operation, operation_name, load_level, duration_per_level
            )
            stress_results[load_level] = level_result
            
            # Check if we've hit performance limits
            if level_result.get('error_rate', 0) > 0.1:  # 10% error rate threshold
                logger.warning(f"High error rate at load level {load_level}, stopping test")
                break
        
        return {
            'operation': operation_name,
            'load_levels': stress_results,
            'max_sustainable_load': self._find_max_sustainable_load(stress_results),
            'performance_degradation': self._analyze_performance_degradation(stress_results)
        }
    
    def _run_load_level(self, operation: Callable, operation_name: str,
                       load_level: int, duration: int) -> Dict[str, Any]:
        """Run a single load level stress test."""
        from tests.utils.connection_helpers import ConcurrentConnectionTester
        
        tester = ConcurrentConnectionTester(str(self.adapter.connection_string), load_level)
        operations = [operation] * load_level
        
        # Run operations for specified duration
        start_time = time.time()
        operations_completed = 0
        
        def timed_operation(adapter):
            nonlocal operations_completed
            try:
                result = operation(adapter)
                operations_completed += 1
                return result
            except Exception as e:
                logger.error(f"Stress test operation failed: {e}")
                raise
        
        while time.time() - start_time < duration:
            # Run batch of operations
            batch_result = tester.test_concurrent_operations(
                [timed_operation] * min(load_level, 10),  # Batch size
                timeout=duration
            )
        
        total_time = time.time() - start_time
        
        return {
            'load_level': load_level,
            'duration_seconds': total_time,
            'operations_completed': operations_completed,
            'throughput_ops_sec': operations_completed / total_time if total_time > 0 else 0,
            'error_rate': batch_result.get('failed_operations', 0) / load_level if load_level > 0 else 0,
            'avg_response_time': batch_result.get('avg_execution_time', 0)
        }
    
    def _find_max_sustainable_load(self, stress_results: Dict[int, Dict[str, Any]]) -> int:
        """Find maximum sustainable load level."""
        max_load = 0
        for load_level, result in stress_results.items():
            if result.get('error_rate', 0) <= 0.05:  # 5% error rate threshold
                max_load = load_level
            else:
                break
        return max_load
    
    def _analyze_performance_degradation(self, stress_results: Dict[int, Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze performance degradation across load levels."""
        if len(stress_results) < 2:
            return {'degradation_rate': 0, 'critical_load': None}
        
        load_levels = sorted(stress_results.keys())
        throughputs = [stress_results[level].get('throughput_ops_sec', 0) for level in load_levels]
        response_times = [stress_results[level].get('avg_response_time', 0) for level in load_levels]
        
        # Calculate degradation rates
        throughput_degradation = self._calculate_degradation_rate(throughputs)
        response_time_increase = self._calculate_degradation_rate(response_times, increasing=True)
        
        # Find critical load (where degradation becomes significant)
        critical_load = None
        for i in range(1, len(load_levels)):
            if throughputs[i] < throughputs[i-1] * 0.8:  # 20% drop
                critical_load = load_levels[i]
                break
        
        return {
            'throughput_degradation_rate': throughput_degradation,
            'response_time_increase_rate': response_time_increase,
            'critical_load': critical_load
        }
    
    def _calculate_degradation_rate(self, values: List[float], increasing: bool = False) -> float:
        """Calculate degradation rate across values."""
        if len(values) < 2:
            return 0
        
        if increasing:
            # For response times, higher is worse
            return (values[-1] - values[0]) / values[0] if values[0] > 0 else 0
        else:
            # For throughput, lower is worse
            return (values[0] - values[-1]) / values[0] if values[0] > 0 else 0


class DatabasePerformanceMonitor:
    """
    Monitor PostgreSQL database performance metrics.
    """
    
    def __init__(self, adapter: PostgreSQLAdapter):
        self.adapter = adapter
    
    def get_database_metrics(self) -> Dict[str, Any]:
        """Get comprehensive database performance metrics."""
        try:
            with self.adapter.connection.cursor() as cursor:
                # Connection metrics
                cursor.execute("""
                    SELECT
                        count(*) as total_connections,
                        count(*) FILTER (WHERE state = 'active') as active_connections,
                        count(*) FILTER (WHERE state = 'idle') as idle_connections
                    FROM pg_stat_activity
                    WHERE datname = current_database()
                """)
                connection_metrics = cursor.fetchone()
                
                # Query performance
                cursor.execute("""
                    SELECT
                        calls, total_time, mean_time, stddev_time,
                        rows, shared_blks_hit, shared_blks_read
                    FROM pg_stat_statements
                    WHERE query LIKE 'SELECT%' OR query LIKE 'INSERT%' OR query LIKE 'UPDATE%'
                    ORDER BY total_time DESC
                    LIMIT 10
                """)
                query_metrics = cursor.fetchall()
                
                # Table statistics
                cursor.execute("""
                    SELECT
                        schemaname, tablename,
                        seq_scan, seq_tup_read,
                        idx_scan, idx_tup_fetch,
                        n_tup_ins, n_tup_upd, n_tup_del
                    FROM pg_stat_user_tables
                    ORDER BY n_tup_ins + n_tup_upd + n_tup_del DESC
                    LIMIT 10
                """)
                table_metrics = cursor.fetchall()
                
                # Cache hit ratio
                cursor.execute("""
                    SELECT
                        sum(heap_blks_read) as heap_read,
                        sum(heap_blks_hit) as heap_hit,
                        sum(idx_blks_read) as idx_read,
                        sum(idx_blks_hit) as idx_hit
                    FROM pg_statio_user_tables
                """)
                cache_metrics = cursor.fetchone()
                
                return {
                    'connection_metrics': {
                        'total_connections': connection_metrics[0],
                        'active_connections': connection_metrics[1],
                        'idle_connections': connection_metrics[2]
                    },
                    'top_queries': [
                        {
                            'calls': row[0],
                            'total_time': row[1],
                            'mean_time': row[2],
                            'stddev_time': row[3],
                            'rows': row[4],
                            'cache_hit_ratio': row[5] / (row[5] + row[6]) if (row[5] + row[6]) > 0 else 0
                        }
                        for row in query_metrics
                    ],
                    'table_activity': [
                        {
                            'schema': row[0],
                            'table': row[1],
                            'seq_scans': row[2],
                            'seq_tuples_read': row[3],
                            'index_scans': row[4],
                            'index_tuples_fetched': row[5],
                            'inserts': row[6],
                            'updates': row[7],
                            'deletes': row[8]
                        }
                        for row in table_metrics
                    ],
                    'cache_performance': {
                        'heap_hit_ratio': cache_metrics[1] / (cache_metrics[0] + cache_metrics[1]) if (cache_metrics[0] + cache_metrics[1]) > 0 else 0,
                        'index_hit_ratio': cache_metrics[3] / (cache_metrics[2] + cache_metrics[3]) if (cache_metrics[2] + cache_metrics[3]) > 0 else 0
                    },
                    'timestamp': datetime.now()
                }
        except Exception as e:
            logger.error(f"Failed to get database metrics: {e}")
            return {'error': str(e)}


# Enhanced utility functions for Phase 3 requirements
def run_stress_test(adapter: PostgreSQLAdapter, operation: Callable,
                   operation_name: str, load_levels: List[int] = None) -> Dict[str, Any]:
    """Run stress test on database operation."""
    if load_levels is None:
        load_levels = [1, 5, 10, 25, 50]
    
    runner = StressTestRunner(adapter)
    return runner.run_stress_test(operation, operation_name, load_levels)


def analyze_performance_trends(adapter: PostgreSQLAdapter,
                             metrics_history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze performance trends from historical data."""
    analyzer = AdvancedPerformanceAnalyzer(adapter)
    return analyzer.analyze_performance_trends(metrics_history)


def get_database_performance_metrics(adapter: PostgreSQLAdapter) -> Dict[str, Any]:
    """Get comprehensive database performance metrics."""
    monitor = DatabasePerformanceMonitor(adapter)
    return monitor.get_database_metrics()


# Export commonly used utilities
__all__ = [
    'PerformanceMonitor',
    'QueryProfiler',
    'ResourceMonitor',
    'PerformanceBenchmark',
    'AdvancedPerformanceAnalyzer',
    'StressTestRunner',
    'DatabasePerformanceMonitor',
    'measure_performance',
    'benchmark_database_operation',
    'monitor_resources_during_test',
    'run_stress_test',
    'analyze_performance_trends',
    'get_database_performance_metrics'
]