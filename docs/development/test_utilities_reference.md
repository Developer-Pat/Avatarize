# Test Utilities Reference Guide

**Last Updated:** 2025-11-07  
**Phase:** 3 - Enhanced Test Suite

## Overview

This guide provides a quick reference for all enhanced test utilities created during Phase 3. These utilities support comprehensive PostgreSQL testing including error scenarios, performance benchmarks, migration workflows, and concurrent operations.

## 🔗 Connection Helpers

**File:** [`tests/utils/connection_helpers.py`](../tests/utils/connection_helpers.py)

### Core Classes

#### `ConnectionRetry`
```python
@ConnectionRetry(max_attempts=5, delay=2.0)
def database_operation():
    # Your database operation
    pass
```

#### `DatabaseConnectionManager`
```python
with DatabaseConnectionManager(connection_string) as adapter:
    # Use adapter for database operations
    result = adapter.execute_query("SELECT 1")
```

#### `HealthChecker`
```python
checker = HealthChecker(adapter)
if checker.is_healthy():
    print("Database is healthy")
checker.wait_for_healthy(timeout=30)
```

#### `ConnectionPool`
```python
pool = ConnectionPool(connection_string, min_connections=2, max_connections=10)
adapter = pool.get_connection()
try:
    # Use connection
finally:
    pool.return_connection(adapter)
```

### Phase 3 Enhancements

#### `ConnectionErrorHandler`
```python
handler = ConnectionErrorHandler(adapter)
try:
    risky_operation()
except Exception as e:
    error_info = handler.handle_connection_error(e, "risky_operation")
    print(f"Recovery strategy: {error_info['recovery_strategy']}")
```

#### `MigrationConnectionManager`
```python
with MigrationConnectionManager(connection_string) as adapter:
    # Migration-specific connection with enhanced settings
    execute_migration(adapter)
```

#### `ConcurrentConnectionTester`
```python
tester = ConcurrentConnectionTester(connection_string)
results = tester.test_concurrent_operations(operations, timeout=30)
print(f"Throughput: {results['throughput']} ops/sec")
```

### Utility Functions

```python
# Test connection with timeout
success = test_connection(connection_string, timeout=30)

# Get detailed connection information
info = get_connection_info(adapter)

# Test concurrent connections
results = test_concurrent_connections(connection_string, num_connections=5)

# Get comprehensive connection metrics
metrics = get_detailed_connection_metrics(adapter)
```

## 📊 Performance Monitoring

**File:** [`tests/utils/performance_monitoring.py`](../tests/utils/performance_monitoring.py)

### Core Classes

#### `PerformanceMonitor`
```python
monitor = PerformanceMonitor()
monitor.start_monitoring()

# Your operations here
database_operation()

metrics = monitor.stop_monitoring()
print(f"Execution time: {metrics.execution_time:.2f}s")
```

#### `QueryProfiler`
```python
profiler = QueryProfiler(adapter)
with profiler.profile_query("complex_operation"):
    complex_database_operation()

stats = profiler.get_query_statistics()
```

#### `ResourceMonitor`
```python
monitor = ResourceMonitor(interval=1.0)
monitor.start_monitoring()

# Run your test
test_operation()

metrics = monitor.stop_monitoring()
summary = monitor.get_resource_summary()
```

### Phase 3 Enhancements

#### `AdvancedPerformanceAnalyzer`
```python
analyzer = AdvancedPerformanceAnalyzer(adapter)
trends = analyzer.analyze_performance_trends(historical_metrics)
print(f"Performance trend: {trends['trends']['execution_time']['direction']}")
```

#### `StressTestRunner`
```python
runner = StressTestRunner(adapter)
stress_results = runner.run_stress_test(
    operation=database_operation,
    operation_name="avatar_creation",
    load_levels=[1, 5, 10, 25, 50]
)
print(f"Max sustainable load: {stress_results['max_sustainable_load']}")
```

#### `DatabasePerformanceMonitor`
```python
monitor = DatabasePerformanceMonitor(adapter)
metrics = monitor.get_database_metrics()
print(f"Cache hit ratio: {metrics['cache_performance']['heap_hit_ratio']:.2%}")
```

### Utility Functions

```python
# Context manager for performance measurement
with measure_performance("avatar_processing") as monitor:
    process_avatars()

# Run benchmark for database operation
results = benchmark_database_operation(adapter, operation, "operation_name")

# Monitor resources during test execution
@monitor_resources_during_test(interval=1.0)
def test_function():
    # Your test code
    pass

# Run stress test
stress_results = run_stress_test(adapter, operation, "operation_name")

# Analyze performance trends
trends = analyze_performance_trends(adapter, historical_data)

# Get database performance metrics
metrics = get_database_performance_metrics(adapter)
```

## ✅ State Verification

**File:** [`tests/utils/state_verification.py`](../tests/utils/state_verification.py)

### Core Classes

#### `DatabaseStateVerifier`
```python
verifier = DatabaseStateVerifier(adapter)

# Verify table counts
counts_ok = verifier.verify_table_counts({'avatars': 10, 'variants': 30})

# Verify avatar integrity
avatar_ok = verifier.verify_avatar_integrity(avatar_id)

# Check constraints
constraints_ok = verifier.verify_database_constraints()

# Verify data consistency
consistency_ok = verifier.verify_data_consistency()
```

#### `TableCleaner`
```python
cleaner = TableCleaner(adapter)

# Clean all tables
cleaner.clean_all_tables()

# Clean specific tables
cleaner.clean_specific_tables(['avatars', 'avatar_variants'])

# Clean by pattern
deleted_count = cleaner.clean_avatars_by_pattern('test_%')
```

#### `DataIntegrityChecker`
```python
checker = DataIntegrityChecker(adapter)

# Run full integrity check
integrity_report = checker.run_full_integrity_check()

# Verify test isolation
isolation_ok = checker.verify_test_isolation(expected_empty=True)
```

### Phase 3 Enhancements

#### `MigrationVerifier`
```python
verifier = MigrationVerifier(adapter)

# Verify schema migration
schema_ok = verifier.verify_schema_migration(
    expected_tables=['avatars', 'variants', 'metadata'],
    expected_columns={
        'avatars': ['id', 'filename', 'hash', 'created_at'],
        'variants': ['id', 'avatar_id', 'size_type', 'image_data']
    }
)

# Verify data migration
data_ok = verifier.verify_data_migration(source_adapter, table_mappings)
```

#### `ConcurrentOperationVerifier`
```python
verifier = ConcurrentOperationVerifier(adapter)

# Verify concurrent operations consistency
results = verifier.verify_concurrent_consistency(
    operations=concurrent_operations,
    verification_checks=[check_data_integrity, check_constraints]
)

# Test isolation levels
isolation_results = verifier.verify_isolation_levels('READ COMMITTED')
```

#### `AdvancedDataIntegrityChecker`
```python
checker = AdvancedDataIntegrityChecker(adapter)

# Comprehensive referential integrity check
ref_integrity = checker.verify_referential_integrity()

# Verify consistency across operations
consistency = checker.verify_data_consistency_across_operations(operations)
```

### Utility Functions

```python
# Verify database is empty
is_empty = verify_database_empty(adapter)

# Verify avatar completeness
avatar_complete = verify_avatar_completeness(adapter, avatar_id)

# Clean database for test
clean_success = clean_database_for_test(adapter)

# Verify migration integrity
migration_ok = verify_migration_integrity(adapter, expected_tables, expected_columns)

# Verify concurrent operations
concurrent_ok = verify_concurrent_operations(adapter, operations, verification_checks)

# Comprehensive referential integrity
ref_integrity = verify_referential_integrity_comprehensive(adapter)
```

## 🎲 Data Generators

**File:** [`tests/utils/data_generators.py`](../tests/utils/data_generators.py)

### Core Classes

#### `TestImageGenerator`
```python
generator = TestImageGenerator()

# Generate test image
image_data = generator.generate_test_image(width=100, height=100)

# Generate variant images
variants = generator.generate_variant_images(source_image, sizes=[64, 128, 256])

# Generate image sequence
images = generator.generate_random_image_sequence(count=10)
```

#### `TestAvatarGenerator`
```python
generator = TestAvatarGenerator()

# Generate single avatar
avatar = generator.generate_avatar(name="test_user")

# Generate avatar with variants
avatar, variants = generator.generate_avatar_with_variants(avatar_id=1)

# Generate complete collection
collection = generator.generate_avatar_collection(avatar_id=1)

# Generate batch of avatars
collections = generator.generate_batch_avatars(count=50)
```

#### `TestMetadataGenerator`
```python
generator = TestMetadataGenerator()

# Generate metadata using template
user_metadata = generator.generate_metadata('user_profile', count=3)

# Generate avatar-specific metadata
avatar_metadata = generator.generate_avatar_specific_metadata(avatar_id=1)
```

### Phase 3 Enhancements

#### `LargeDatasetGenerator`
```python
generator = LargeDatasetGenerator()

# Generate large dataset with memory optimization
large_dataset = generator.generate_large_avatar_dataset(count=1000, batch_size=100)

# Generate migration test data
migration_data = generator.generate_migration_test_data(source_count=500, target_count=300)
```

#### `ConcurrentTestDataGenerator`
```python
generator = ConcurrentTestDataGenerator()

# Generate concurrent operations
operations = generator.generate_concurrent_operations(operation_count=50)

# Generate stress test scenarios
scenarios = generator.generate_stress_test_scenarios(scenario_count=10)
```

#### `PerformanceTestDataGenerator`
```python
generator = PerformanceTestDataGenerator()

# Generate performance test sets
test_sets = generator.generate_performance_test_sets(sizes=[10, 50, 100, 500])

# Generate query patterns
patterns = generator.generate_query_patterns(pattern_count=20)
```

### Utility Functions

```python
# Create test avatar with variants
avatar, variants = create_test_avatar_with_variants(avatar_id=1)

# Create complete test avatar collection
collection = create_test_avatar_collection(avatar_id=1)

# Generate test images
images = generate_test_images(count=5)

# Generate large dataset
large_data = generate_large_dataset(count=1000)

# Generate migration test dataset
migration_data = generate_migration_test_dataset(source_count=500, target_count=300)

# Generate concurrent test operations
operations = generate_concurrent_test_operations(operation_count=50)

# Generate performance test datasets
test_sets = generate_performance_test_datasets(sizes=[10, 50, 100, 500])
```

## 🎯 Common Usage Patterns

### Performance Testing
```python
from tests.utils.performance_monitoring import measure_performance, benchmark_database_operation

with measure_performance("avatar_creation") as monitor:
    create_avatars_batch(avatars)

results = benchmark_database_operation(adapter, query_operation, "complex_query")
```

### Error Scenario Testing
```python
from tests.utils.connection_helpers import ConnectionErrorHandler

handler = ConnectionErrorHandler(adapter)
try:
    risky_database_operation()
except Exception as e:
    error_info = handler.handle_connection_error(e, "risky_operation")
    # Implement recovery based on error_info['recovery_strategy']
```

### Migration Testing
```python
from tests.utils.state_verification import verify_migration_integrity

# Verify schema migration
schema_results = verify_migration_integrity(
    adapter,
    expected_tables=['avatars', 'variants', 'metadata'],
    expected_columns=expected_columns
)
```

### Concurrent Operation Testing
```python
from tests.utils.state_verification import verify_concurrent_operations

results = verify_concurrent_operations(
    adapter,
    operations=concurrent_operations,
    verification_checks=[check_constraints, check_data_integrity]
)
```

## 📝 Best Practices

1. **Use Context Managers**: Always use context managers for connections and performance monitoring
2. **Batch Large Operations**: Use batch processing for large datasets to manage memory
3. **Monitor Resources**: Always monitor system resources during performance tests
4. **Verify State**: Use state verification utilities to ensure data consistency
5. **Handle Errors Gracefully**: Use error handlers for comprehensive error recovery
6. **Profile Queries**: Use query profiling to identify performance bottlenecks

This reference guide provides quick access to all enhanced test utilities for comprehensive PostgreSQL testing scenarios.