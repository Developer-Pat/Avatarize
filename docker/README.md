# PostgreSQL Docker Test Environment

This directory contains the Docker infrastructure for PostgreSQL testing in the Avatarize project.

## Overview

The Docker test environment provides isolated, consistent PostgreSQL instances for testing database operations. It supports multiple PostgreSQL versions (13, 14, 15) and includes health checks, volume management, and initialization scripts.

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- Python 3.14+ with development dependencies

### Starting the Test Environment

1. **Using the management script (recommended):**
   ```bash
   # Start all services
   python docker/test_environment.py start
   
   # Start specific PostgreSQL version
   python docker/test_environment.py start --service postgres-test-14
   
   # Check status
   python docker/test_environment.py status
   ```

2. **Using Docker Compose directly:**
   ```bash
   # Start all services
   docker compose -f docker/docker-compose.test.yml up -d
   
   # Start specific service
   docker compose -f docker/docker-compose.test.yml up -d postgres-test-14
   
   # Check status
   docker compose -f docker/docker-compose.test.yml ps
   ```

### Stopping the Test Environment

```bash
# Stop all services
python docker/test_environment.py stop

# Or using Docker Compose
docker compose -f docker/docker-compose.test.yml down
```

## Services

| Service | PostgreSQL Version | Port | Description |
|---------|-------------------|------|-------------|
| `postgres-test` | 15 | 5433 | Primary test database |
| `postgres-test-14` | 14 | 5434 | PostgreSQL 14 test database |
| `postgres-test-13` | 13 | 5435 | PostgreSQL 13 test database |

## Database Configuration

### Connection Details

- **Database**: `avatarize_test`
- **User**: `test_user`
- **Password**: `test_password`
- **Default Connection String**: `postgresql://test_user:test_password@localhost:5433/avatarize_test`

### Using in Tests

```python
from docker.test_config import TestDatabaseConfig

# Get connection string for PostgreSQL 15
connection_string = TestDatabaseConfig.get_connection_string("15")

# Or use environment variables
from docker.test_config import build_test_connection_string
connection_string = build_test_connection_string("14")
```

### Environment Variables

You can override default settings using environment variables:

```bash
export AVATARIZE_TEST_DB_HOST=localhost
export AVATARIZE_TEST_DB_PORT=5433
export AVATARIZE_TEST_DB_NAME=avatarize_test
export AVATARIZE_TEST_DB_USER=test_user
export AVATARIZE_TEST_DB_PASSWORD=test_password
export AVATARIZE_TEST_DB_VERSION=15
```

## Health Checks

Each PostgreSQL container includes health checks that verify database readiness:

```bash
# Check health status
docker compose -f docker/docker-compose.test.yml ps

# View logs
python docker/test_environment.py logs
```

## Data Persistence

- Data is persisted in Docker volumes
- Volumes are named: `avatarize_postgres_test_data`, `avatarize_postgres_test_data_14`, `avatarize_postgres_test_data_13`
- To reset data, use: `python docker/test_environment.py cleanup`

## Initialization

The database is automatically initialized with:
- Required tables (avatars, avatar_variants, avatar_metadata)
- Indexes for performance
- Triggers for updated_at timestamps
- Test data (optional)

## Management Script

The `test_environment.py` script provides convenient commands:

```bash
# Start environment
python docker/test_environment.py start

# Stop environment
python docker/test_environment.py stop

# Restart environment
python docker/test_environment.py restart

# Check status
python docker/test_environment.py status

# View logs
python docker/test_environment.py logs

# Follow logs
python docker/test_environment.py logs --follow

# Clean up (remove containers and volumes)
python docker/test_environment.py cleanup

# Manage specific service
python docker/test_environment.py start --service postgres-test-14
```

## Testing with the Environment

### Basic Test Setup

```python
import pytest
from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from docker.test_config import TestDatabaseConfig

def test_postgres_operations():
    # Get test connection string
    connection_string = TestDatabaseConfig.get_connection_string("15")
    
    # Create adapter
    adapter = PostgreSQLAdapter(connection_string)
    
    # Test database operations
    assert adapter.connect()
    
    # Your test logic here
```

### Multi-Version Testing

```python
import pytest
from docker.test_config import TestDatabaseConfig

@pytest.mark.parametrize("pg_version", ["13", "14", "15"])
def test_multiple_postgres_versions(pg_version):
    connection_string = TestDatabaseConfig.get_connection_string(pg_version)
    adapter = PostgreSQLAdapter(connection_string)
    
    # Test that works across all versions
    assert adapter.connect()
```

## Troubleshooting

### Common Issues

1. **Port conflicts**: Change ports in `docker-compose.test.yml` if 5433-5435 are in use
2. **Container won't start**: Check Docker logs with `python docker/test_environment.py logs`
3. **Connection refused**: Ensure containers are running and healthy
4. **Permission denied**: Make sure Docker daemon is running

### Debug Commands

```bash
# Check container status
docker ps -a

# View detailed container info
docker inspect avatarize_postgres_test

# Check container logs
docker logs avatarize_postgres_test

# Check volume information
docker volume ls
```

## Development

### Adding New Services

1. Add service definition to `docker-compose.test.yml`
2. Update `TestDatabaseConfig` in `test_config.py`
3. Add initialization SQL if needed

### Modifying Database Schema

Update `docker/sql/init.sql` with schema changes. The script runs on container startup.

## Next Steps

After setting up the Docker infrastructure, proceed to:
- Phase 2: Test Infrastructure Integration (pytest fixtures)
- Phase 3: Test Suite Enhancement
- Phase 4: CI/CD Integration

## References

- [PostgreSQL Docker Image](https://hub.docker.com/_/postgres)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Avatarize Database Testing Plan](../docs/postgresql_docker_testing_plan.md)