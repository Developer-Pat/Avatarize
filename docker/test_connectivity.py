#!/usr/bin/env python3
"""
Test connectivity to PostgreSQL Docker containers.

This script verifies that the PostgreSQL adapters can connect to the
Docker containers and perform basic operations.
"""

import sys
import logging
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from docker.test_config import TestDatabaseConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_postgres_connectivity(version="15"):
    """Test connectivity to specific PostgreSQL version."""
    logger.info(f"Testing PostgreSQL {version} connectivity...")
    
    try:
        # Get connection string
        connection_string = TestDatabaseConfig.get_connection_string(version)
        logger.info(f"Connection string: {connection_string}")
        
        # Create adapter
        adapter = PostgreSQLAdapter(connection_string)
        
        # Test connection
        if adapter.connect():
            logger.info(f"✅ Successfully connected to PostgreSQL {version}")
            
            # Test basic operations
            stats = adapter.get_database_stats()
            logger.info(f"Database stats: {stats}")
            
            # Test table creation/verification
            adapter.ensure_tables()
            logger.info("✅ Tables verified/created successfully")
            
            adapter.disconnect()
            return True
        else:
            logger.error(f"❌ Failed to connect to PostgreSQL {version}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Error testing PostgreSQL {version}: {e}")
        return False


def test_all_versions():
    """Test connectivity to all PostgreSQL versions."""
    logger.info("Testing connectivity to all PostgreSQL versions...")
    
    results = {}
    for version in ["13", "14", "15"]:
        results[version] = test_postgres_connectivity(version)
    
    # Summary
    logger.info("\n" + "="*50)
    logger.info("CONNECTIVITY TEST SUMMARY")
    logger.info("="*50)
    
    all_successful = True
    for version, success in results.items():
        status = "✅ SUCCESS" if success else "❌ FAILED"
        logger.info(f"PostgreSQL {version}: {status}")
        if not success:
            all_successful = False
    
    if all_successful:
        logger.info("🎉 All PostgreSQL versions connected successfully!")
    else:
        logger.error("💥 Some PostgreSQL versions failed to connect")
    
    return all_successful


def test_basic_operations():
    """Test basic database operations."""
    logger.info("Testing basic database operations...")
    
    try:
        # Use PostgreSQL 15 for basic operations test
        connection_string = TestDatabaseConfig.get_connection_string("15")
        adapter = PostgreSQLAdapter(connection_string)
        
        if not adapter.connect():
            logger.error("❌ Failed to connect for basic operations test")
            return False
        
        # Test listing avatars (should be empty initially)
        avatars = adapter.list_avatars()
        logger.info(f"Found {len(avatars)} avatars in database")
        
        # Test database stats
        stats = adapter.get_database_stats()
        logger.info(f"Database statistics: {stats}")
        
        adapter.disconnect()
        logger.info("✅ Basic operations test completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error in basic operations test: {e}")
        return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test PostgreSQL Docker connectivity")
    parser.add_argument("--version", choices=["13", "14", "15", "all"], default="all",
                       help="PostgreSQL version to test (default: all)")
    parser.add_argument("--operations", action="store_true",
                       help="Test basic database operations")
    
    args = parser.parse_args()
    
    if args.version == "all":
        success = test_all_versions()
    else:
        success = test_postgres_connectivity(args.version)
    
    if args.operations and success:
        test_basic_operations()
    
    sys.exit(0 if success else 1)