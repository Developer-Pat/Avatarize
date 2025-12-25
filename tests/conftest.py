"""
Pytest configuration and fixtures for PostgreSQL Docker testing.

This module provides pytest fixtures for managing PostgreSQL Docker containers,
database connections, and test data for the avatarize project.
"""

import pytest
import time
import logging
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Generator, Optional

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.base import DatabaseAdapterFactory
from docker.test_config import TestDatabaseConfig, TestSettings


# Configure logging for tests
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DockerContainerManager:
    """Manage Docker containers for testing."""
    
    def __init__(self, compose_file: str = "docker/docker-compose.test.yml"):
        self.compose_file = compose_file
        self.project_dir = project_root
        
    def is_docker_available(self) -> bool:
        """Check if Docker is available on the system."""
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def is_compose_available(self) -> bool:
        """Check if Docker Compose is available."""
        try:
            result = subprocess.run(
                ["docker", "compose", "version"],
                capture_output=True,
                text=True,
                check=True
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def start_containers(self, service: Optional[str] = None) -> bool:
        """Start Docker containers for testing."""
        try:
            cmd = ["docker", "compose", "-f", self.compose_file, "up", "-d"]
            if service:
                cmd.append(service)
                
            result = subprocess.run(
                cmd,
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                check=True
            )
            logger.info("Docker containers started successfully")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to start Docker containers: {e}")
            return False
    
    def stop_containers(self, service: Optional[str] = None) -> bool:
        """Stop Docker containers."""
        try:
            cmd = ["docker", "compose", "-f", self.compose_file, "down"]
            if service:
                cmd.extend([service])
                
            result = subprocess.run(
                cmd,
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                check=True
            )
            logger.info("Docker containers stopped successfully")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to stop Docker containers: {e}")
            return False
    
    def wait_for_services(self, timeout: int = 60) -> bool:
        """Wait for services to be ready."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                result = subprocess.run(
                    ["docker", "compose", "-f", self.compose_file, "ps", "--format", "json"],
                    cwd=self.project_dir,
                    capture_output=True,
                    text=True,
                    check=True
                )
                
                # Check if all services are running
                import json
                services = json.loads(result.stdout)
                all_running = all(
                    service.get('State', '').lower() == 'running'
                    for service in services
                )
                
                if all_running:
                    logger.info("All Docker services are running and ready")
                    return True
                    
            except (subprocess.CalledProcessError, json.JSONDecodeError):
                pass
            
            time.sleep(5)
            logger.info("Waiting for Docker services to be ready...")
        
        logger.error("Timeout waiting for Docker services to be ready")
        return False


class DatabaseConnectionManager:
    """Manage database connections with retry logic."""
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.adapter = None
    
    def connect_with_retry(self, max_attempts: int = 5, delay: float = 2.0) -> bool:
        """Connect to database with retry logic."""
        for attempt in range(max_attempts):
            try:
                self.adapter = PostgreSQLAdapter(self.connection_string)
                if self.adapter.connect():
                    logger.info(f"Successfully connected to database (attempt {attempt + 1})")
                    return True
            except Exception as e:
                logger.warning(f"Connection attempt {attempt + 1} failed: {e}")
                if attempt < max_attempts - 1:
                    time.sleep(delay * (2 ** attempt))  # Exponential backoff
        
        logger.error(f"Failed to connect to database after {max_attempts} attempts")
        return False
    
    def disconnect(self):
        """Disconnect from database."""
        if self.adapter:
            self.adapter.disconnect()
            self.adapter = None
            logger.info("Disconnected from database")


# Global container manager
container_manager = DockerContainerManager()


def pytest_configure(config):
    """Pytest configuration hook."""
    # Skip Docker tests if Docker is not available
    if not container_manager.is_docker_available():
        config.option.markexpr = "not docker"
        logger.warning("Docker not available - skipping Docker tests")


@pytest.fixture(scope="session")
def docker_available() -> bool:
    """Check if Docker is available for testing."""
    return container_manager.is_docker_available() and container_manager.is_compose_available()


@pytest.fixture(scope="session")
def postgres_container(docker_available: bool) -> Generator[Dict[str, Any], None, None]:
    """
    Session-scoped fixture to manage PostgreSQL Docker containers.
    
    This fixture starts PostgreSQL containers at the beginning of the test session
    and stops them at the end.
    """
    if not docker_available:
        pytest.skip("Docker not available - skipping PostgreSQL container tests")
    
    logger.info("Starting PostgreSQL Docker containers...")
    
    # Start containers
    if not container_manager.start_containers():
        pytest.skip("Failed to start PostgreSQL containers")
    
    # Wait for services to be ready
    if not container_manager.wait_for_services():
        pytest.skip("PostgreSQL containers failed to become ready")
    
    # Provide container information
    container_info = {
        "versions": ["13", "14", "15"],
        "configs": TestDatabaseConfig.get_all_versions()
    }
    
    yield container_info
    
    # Cleanup - stop containers
    logger.info("Stopping PostgreSQL Docker containers...")
    container_manager.stop_containers()


@pytest.fixture
def postgres_version(request) -> str:
    """
    Parameterized fixture for PostgreSQL version testing.
    
    Use with @pytest.mark.parametrize to test different PostgreSQL versions.
    """
    return getattr(request, "param", "15")  # Default to PostgreSQL 15


@pytest.fixture
def test_database(postgres_container: Dict[str, Any], postgres_version: str) -> Generator[PostgreSQLAdapter, None, None]:
    """
    Function-scoped fixture providing clean database connection.
    
    This fixture provides a fresh database connection for each test function
    and ensures the database is cleaned up after the test.
    """
    # Get connection string for the specified version
    connection_string = TestDatabaseConfig.get_connection_string(postgres_version)
    
    # Create connection manager
    connection_manager = DatabaseConnectionManager(connection_string)
    
    # Connect with retry logic
    if not connection_manager.connect_with_retry():
        pytest.skip(f"Failed to connect to PostgreSQL {postgres_version}")
    
    adapter = connection_manager.adapter
    
    # Ensure tables exist
    adapter.ensure_tables()
    
    # Clean database before test
    _clean_database(adapter)
    
    yield adapter
    
    # Clean database after test
    _clean_database(adapter)
    
    # Disconnect
    connection_manager.disconnect()


@pytest.fixture
def database_cleanup(test_database: PostgreSQLAdapter) -> Generator[None, None, None]:
    """
    Fixture for database cleanup operations.
    
    This fixture ensures the database is cleaned before and after each test.
    """
    # Database is already cleaned by test_database fixture
    yield
    
    # Additional cleanup if needed
    _clean_database(test_database)


def _clean_database(adapter: PostgreSQLAdapter):
    """Clean all test data from database."""
    try:
        with adapter.connection.cursor() as cursor:
            # Delete all data but keep schema
            cursor.execute("DELETE FROM avatar_metadata")
            cursor.execute("DELETE FROM avatar_variants")
            cursor.execute("DELETE FROM avatars")
            adapter.connection.commit()
            logger.debug("Database cleaned successfully")
    except Exception as e:
        logger.warning(f"Failed to clean database: {e}")
        adapter.connection.rollback()


@pytest.fixture
def connection_string(postgres_version: str) -> str:
    """Fixture providing connection string for specific PostgreSQL version."""
    return TestDatabaseConfig.get_connection_string(postgres_version)


@pytest.fixture
def database_adapter_factory() -> DatabaseAdapterFactory:
    """Fixture providing database adapter factory."""
    return DatabaseAdapterFactory


# Markers for test categorization
def pytest_collection_modifyitems(config, items):
    """Add custom markers to tests."""
    for item in items:
        # Mark tests that require Docker
        if "postgres_container" in getattr(item, 'fixturenames', []):
            item.add_marker(pytest.mark.docker)
        
        # Mark database tests
        if "test_database" in getattr(item, 'fixturenames', []):
            item.add_marker(pytest.mark.database)
        
        # Mark integration tests
        if "integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)


# Skip tests if Docker is not available
def pytest_runtest_setup(item):
    """Skip Docker tests if Docker is not available."""
    docker_marker = item.get_closest_marker("docker")
    if docker_marker and not container_manager.is_docker_available():
        pytest.skip("Docker not available - skipping Docker test")