# Phase 2: Database Integration Documentation

## Overview

Phase 2 of the Avatarize project introduces comprehensive multi-database support, allowing the system to work with both SQLite and PostgreSQL databases through a unified interface. This enables seamless database migrations, production deployments, and advanced data management capabilities.

## Database Adapter Architecture

### Core Components

#### DatabaseAdapter Interface
The [`DatabaseAdapter`](src/avatarize/database/base.py:15) abstract base class defines the common interface that all database adapters must implement:

```python
class DatabaseAdapter(ABC):
    @abstractmethod
    def connect(self) -> bool: ...
    @abstractmethod
    def save_avatar(self, avatar: Avatar, variants: List[AvatarVariant]) -> int: ...
    @abstractmethod
    def get_avatar(self, avatar_id: int) -> Optional[AvatarCollection]: ...
    @abstractmethod
    def batch_save_avatars(self, collections: List[AvatarCollection]) -> Dict[str, Any]: ...
    # ... and other methods
```

#### DatabaseAdapterFactory
The [`DatabaseAdapterFactory`](src/avatarize/database/base.py:172) creates appropriate database adapters based on connection strings or database types:

```python
# From connection string
adapter = DatabaseAdapterFactory.create_adapter("postgresql://user:pass@localhost/avatarize")

# By database type
adapter = DatabaseAdapterFactory.create_adapter_by_type(
    "sqlite", database_path="avatars.db"
)
```

## Supported Database Backends

### SQLite Adapter
- **File**: [`sqlite_adapter.py`](src/avatarize/database/sqlite_adapter.py)
- **Features**: File-based storage, zero configuration, perfect for development
- **Connection Strings**: `avatars.db`, `:memory:`, `./path/to/database.db`

### PostgreSQL Adapter
- **File**: [`postgres_adapter.py`](src/avatarize/database/postgres_adapter.py)
- **Features**: Production-ready, connection pooling, advanced indexing
- **Connection Strings**: `postgresql://user:pass@host:port/database`
- **Dependencies**: `psycopg[binary]>=3.1.0`

## Database-to-Database Operations

### DatabaseImporter
The [`DatabaseImporter`](src/avatarize/importers/db_importer.py:11) class handles importing avatars from one database to another:

```python
from avatarize.importers import DatabaseImporter

# Create importer with target database
importer = DatabaseImporter(target_adapter)

# Import all avatars from source database
stats = importer.import_from_database(
    source_db_params={'connection_string': 'source.db'}
)

# Import specific avatars
stats = importer.import_from_database(
    source_db_params={'connection_string': 'source.db'},
    avatar_ids=[1, 2, 3]
)

# Batch import with custom batch size
stats = importer.import_batch(
    source_db_params={'connection_string': 'source.db'},
    batch_size=100
)
```

### DatabaseExporter
The [`DatabaseExporter`](src/avatarize/exporters/db_exporter.py:11) class handles exporting avatars from one database to another:

```python
from avatarize.exporters import DatabaseExporter

# Create exporter with source database
exporter = DatabaseExporter(source_adapter)

# Export all avatars to target database
stats = exporter.export_to_database(
    target_db_params={'connection_string': 'target.db'}
)

# Export specific size variants only
stats = exporter.export_by_size(
    target_db_params={'connection_string': 'target.db'},
    size_type="small"
)

# Batch export with custom batch size
stats = exporter.export_batch(
    target_db_params={'connection_string': 'target.db'},
    batch_size=100
)
```

## CLI Commands for Database Integration

### New Commands

#### db-import
Import avatars from another database:

```bash
# Import from SQLite to PostgreSQL
avatarize db-import source.db postgresql://user:pass@localhost/avatarize

# Import with batch processing
avatarize db-import source.db target.db --batch-size=50

# Import specific avatars only
avatarize db-import source.db target.db --avatar-ids 1 2 3 4 5
```

#### db-export
Export avatars to another database:

```bash
# Export from PostgreSQL to SQLite
avatarize db-export postgresql://user:pass@localhost/avatarize target.db

# Export with batch processing
avatarize db-export source.db target.db --batch-size=50

# Export specific size only
avatarize db-export source.db target.db --size small
```

### Updated Commands

All existing CLI commands now support multiple database backends:

```bash
# SQLite (default behavior)
avatarize list --database avatars.db

# PostgreSQL
avatarize list --database postgresql://user:pass@localhost/avatarize

# In-memory SQLite
avatarize import ./images --database :memory:
```

## Batch Processing

### Batch Save Operations
The [`batch_save_avatars()`](src/avatarize/database/base.py:146) method provides efficient bulk operations:

```python
# Save multiple avatars in batch
stats = adapter.batch_save_avatars(avatar_collections)

# Returns: {'total_processed': 100, 'successful': 95, 'failed': 5, 'errors': [...]}
```

### Batch Delete Operations
The [`batch_delete_avatars()`](src/avatarize/database/base.py:159) method provides efficient bulk deletion:

```python
# Delete multiple avatars in batch
stats = adapter.batch_delete_avatars([1, 2, 3, 4, 5])

# Returns: {'total_requested': 5, 'deleted': 5, 'failed': 0, 'errors': []}
```

## Error Handling & Logging

### Logging Configuration
The [`LoggingConfig`](src/avatarize/utils/logging_config.py:7) class provides centralized logging:

```python
from avatarize.utils.logging_config import LoggingConfig

# Set up logging
logger = LoggingConfig.setup_logging(
    level="INFO",
    log_file="avatarize.log",
    console_output=True
)
```

### Error Handling Decorators
The [`ErrorHandler`](src/avatarize/utils/logging_config.py:125) class provides decorators for consistent error handling:

```python
from avatarize.utils.logging_config import ErrorHandler

@ErrorHandler.handle_operation("avatar_processing", logger)
def process_avatar(image_path):
    # Operation automatically logged and errors handled
    pass
```

### Performance Monitoring
The [`PerformanceLogger`](src/avatarize/utils/logging_config.py:159) class provides performance tracking:

```python
from avatarize.utils.logging_config import PerformanceLogger

perf_logger = PerformanceLogger(logger)
perf_logger.start_timer("database_operation")
# ... perform operation ...
duration = perf_logger.stop_timer("database_operation")
```

## Database Schema

All database adapters use the same schema:

### Tables
- **avatars**: Stores avatar metadata
- **avatar_variants**: Stores image variants with BLOB data
- **avatar_metadata**: Stores key-value metadata

### Indexes
- `idx_avatars_hash` on `avatars(source_image_hash)`
- `idx_variants_avatar_id` on `avatar_variants(avatar_id)`
- `idx_variants_size_type` on `avatar_variants(size_type)`

## Migration Examples

### Development to Production
```bash
# Export from SQLite (development) to PostgreSQL (production)
avatarize db-export avatars.db postgresql://user:pass@prod-db/avatarize
```

### Database Upgrade
```bash
# Migrate from old SQLite to new SQLite with different schema
avatarize db-export old_avatars.db new_avatars.db
```

### Backup and Restore
```bash
# Create backup
avatarize db-export production.db backup.db

# Restore from backup
avatarize db-import backup.db production.db
```

## Performance Considerations

### SQLite
- **Best for**: Development, testing, small datasets
- **Limitations**: Single-writer, file-based
- **Optimizations**: Proper indexing, connection management

### PostgreSQL
- **Best for**: Production, large datasets, concurrent access
- **Features**: Connection pooling, advanced indexing, replication
- **Optimizations**: Connection pooling, prepared statements

### Batch Processing
- Use batch operations for large datasets (>100 avatars)
- Adjust batch size based on available memory
- Monitor performance with logging

## Troubleshooting

### Common Issues

#### PostgreSQL Connection Issues
```bash
# Check if PostgreSQL is running
psql -h localhost -U user -d avatarize

# Verify connection string format
avatarize list --database postgresql://user:pass@localhost:5432/avatarize
```

#### Missing Dependencies
```bash
# Install PostgreSQL support
pip install psycopg[binary]

# Or use SQLite only
avatarize list --database avatars.db
```

#### Database Lock Issues
- Use `--batch-size` parameter for large operations
- Ensure only one process writes to SQLite database
- Use PostgreSQL for concurrent access

### Debug Mode
Enable debug logging for troubleshooting:

```python
LoggingConfig.setup_logging(level="DEBUG")
```

## Testing

Run the database adapter tests:

```bash
python test_database_adapters.py
```

This tests:
- SQLite adapter functionality
- Database adapter factory
- Batch operations
- Error handling