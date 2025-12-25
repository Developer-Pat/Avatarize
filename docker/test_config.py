"""
Test Database Configuration

This module provides configuration settings for the PostgreSQL Docker test environment.
It defines connection strings, database settings, and test-specific parameters.
"""

import os
from typing import Dict, Any


class TestDatabaseConfig:
    """Configuration for PostgreSQL test databases."""
    
    # Primary test database (PostgreSQL 15)
    POSTGRES_15 = {
        "host": "localhost",
        "port": 5433,
        "database": "avatarize_test",
        "user": "test_user",
        "password": os.getenv("AVATARIZE_TEST_DB_PASSWORD", "test_password"),
        "connection_string": "postgresql://test_user:{}@localhost:5433/avatarize_test".format(
            os.getenv("AVATARIZE_TEST_DB_PASSWORD", "test_password")
        )
    }
    
    # PostgreSQL 14 test database
    POSTGRES_14 = {
        "host": "localhost",
        "port": 5434,
        "database": "avatarize_test",
        "user": "test_user",
        "password": os.getenv("AVATARIZE_TEST_DB_PASSWORD", "test_password"),
        "connection_string": "postgresql://test_user:{}@localhost:5434/avatarize_test".format(
            os.getenv("AVATARIZE_TEST_DB_PASSWORD", "test_password")
        )
    }
    
    # PostgreSQL 13 test database
    POSTGRES_13 = {
        "host": "localhost",
        "port": 5435,
        "database": "avatarize_test",
        "user": "test_user",
        "password": os.getenv("AVATARIZE_TEST_DB_PASSWORD", "test_password"),
        "connection_string": "postgresql://test_user:{}@localhost:5435/avatarize_test".format(
            os.getenv("AVATARIZE_TEST_DB_PASSWORD", "test_password")
        )
    }
    
    # Default test database (PostgreSQL 15)
    DEFAULT = POSTGRES_15
    
    @classmethod
    def get_config(cls, version: str = "15") -> Dict[str, Any]:
        """Get configuration for specific PostgreSQL version."""
        version_map = {
            "15": cls.POSTGRES_15,
            "14": cls.POSTGRES_14,
            "13": cls.POSTGRES_13
        }
        return version_map.get(version, cls.DEFAULT)
    
    @classmethod
    def get_connection_string(cls, version: str = "15") -> str:
        """Get connection string for specific PostgreSQL version."""
        config = cls.get_config(version)
        return config["connection_string"]
    
    @classmethod
    def get_all_versions(cls) -> Dict[str, Dict[str, Any]]:
        """Get all available PostgreSQL version configurations."""
        return {
            "15": cls.POSTGRES_15,
            "14": cls.POSTGRES_14,
            "13": cls.POSTGRES_13
        }


class TestSettings:
    """Test-specific settings and constants."""
    
    # Test timeout settings
    DATABASE_CONNECTION_TIMEOUT = 30  # seconds
    HEALTH_CHECK_INTERVAL = 5  # seconds
    MAX_RETRY_ATTEMPTS = 5
    
    # Test data settings
    TEST_IMAGE_SIZES = [16, 32, 64, 128, 256, 512, 1024]
    TEST_FORMATS = ["JPEG", "PNG", "WEBP"]
    
    # Performance test settings
    BATCH_SIZE_SMALL = 10
    BATCH_SIZE_MEDIUM = 100
    BATCH_SIZE_LARGE = 1000
    
    # Connection pool settings
    MIN_CONNECTIONS = 1
    MAX_CONNECTIONS = 10
    CONNECTION_TIMEOUT = 30
    
    # Logging settings
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


def get_test_environment_variables() -> Dict[str, str]:
    """Get environment variables for test configuration."""
    return {
        "AVATARIZE_TEST_DB_HOST": os.getenv("AVATARIZE_TEST_DB_HOST", "localhost"),
        "AVATARIZE_TEST_DB_PORT": os.getenv("AVATARIZE_TEST_DB_PORT", "5433"),
        "AVATARIZE_TEST_DB_NAME": os.getenv("AVATARIZE_TEST_DB_NAME", "avatarize_test"),
        "AVATARIZE_TEST_DB_USER": os.getenv("AVATARIZE_TEST_DB_USER", "test_user"),
        "AVATARIZE_TEST_DB_PASSWORD": os.getenv("AVATARIZE_TEST_DB_PASSWORD", "test_password"),
        "AVATARIZE_TEST_DB_VERSION": os.getenv("AVATARIZE_TEST_DB_VERSION", "15"),
    }


def build_test_connection_string(version: str = None) -> str:
    """Build connection string from environment variables or defaults."""
    env_vars = get_test_environment_variables()
    
    if version:
        env_vars["AVATARIZE_TEST_DB_VERSION"] = version
    
    # Use environment variables if set, otherwise use default config
    host = env_vars["AVATARIZE_TEST_DB_HOST"]
    port = env_vars["AVATARIZE_TEST_DB_PORT"]
    database = env_vars["AVATARIZE_TEST_DB_NAME"]
    user = env_vars["AVATARIZE_TEST_DB_USER"]
    password = env_vars["AVATARIZE_TEST_DB_PASSWORD"]
    
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


# Export commonly used configurations
DEFAULT_TEST_CONFIG = TestDatabaseConfig.DEFAULT
POSTGRES_15_CONFIG = TestDatabaseConfig.POSTGRES_15
POSTGRES_14_CONFIG = TestDatabaseConfig.POSTGRES_14
POSTGRES_13_CONFIG = TestDatabaseConfig.POSTGRES_13

DEFAULT_CONNECTION_STRING = TestDatabaseConfig.get_connection_string("15")