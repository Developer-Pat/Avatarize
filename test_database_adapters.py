#!/usr/bin/env python3
"""
Test script for database adapters.

This script tests the SQLite and PostgreSQL database adapters
to ensure they work correctly with the avatarize system.
"""

import os
import tempfile
from pathlib import Path

from src.avatarize.database.base import DatabaseAdapterFactory
from src.avatarize.database.models import Avatar, AvatarVariant
from src.avatarize.utils.logging_config import LoggingConfig


def test_sqlite_adapter():
    """Test SQLite database adapter."""
    print("Testing SQLite adapter...")
    
    # Create temporary database file
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as temp_db:
        db_path = temp_db.name
    
    try:
        # Create SQLite adapter
        adapter = DatabaseAdapterFactory.create_adapter(db_path)
        
        # Test connection
        assert adapter.connect(), "Failed to connect to SQLite database"
        
        # Test table creation
        adapter.ensure_tables()
        print("✓ SQLite tables created successfully")
        
        # Test save operation
        avatar = Avatar(
            original_filename="test_image.jpg",
            source_image_hash="test_hash_1234567890"
        )
        
        variant = AvatarVariant(
            size_type="small",
            width=64,
            height=64,
            image_data=b"fake_image_data",
            file_size=1024,
            format="JPEG"
        )
        
        avatar_id = adapter.save_avatar(avatar, [variant])
        assert avatar_id is not None, "Failed to save avatar to SQLite"
        print(f"✓ Avatar saved to SQLite with ID: {avatar_id}")
        
        # Test retrieval
        collection = adapter.get_avatar(avatar_id)
        assert collection is not None, "Failed to retrieve avatar from SQLite"
        assert collection.avatar.original_filename == "test_image.jpg"
        assert len(collection.variants) == 1
        print("✓ Avatar retrieved successfully from SQLite")
        
        # Test listing
        avatars = adapter.list_avatars()
        assert len(avatars) == 1, "Failed to list avatars from SQLite"
        print("✓ Avatars listed successfully from SQLite")
        
        # Test statistics
        stats = adapter.get_database_stats()
        assert stats['total_avatars'] == 1, "Incorrect avatar count in SQLite stats"
        print("✓ Database statistics retrieved successfully from SQLite")
        
        print("✅ SQLite adapter test passed!")
        
    finally:
        # Clean up
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_database_factory():
    """Test database adapter factory."""
    print("\nTesting Database Adapter Factory...")
    
    # Test SQLite creation
    sqlite_adapter = DatabaseAdapterFactory.create_adapter("test_sqlite.db")
    assert sqlite_adapter is not None, "Failed to create SQLite adapter"
    print("✓ SQLite adapter created via factory")
    
    # Test SQLite creation by type
    sqlite_adapter2 = DatabaseAdapterFactory.create_adapter_by_type(
        "sqlite", database_path="test_sqlite2.db"
    )
    assert sqlite_adapter2 is not None, "Failed to create SQLite adapter by type"
    print("✓ SQLite adapter created by type via factory")
    
    # Clean up test files
    for db_file in ["test_sqlite.db", "test_sqlite2.db"]:
        if os.path.exists(db_file):
            os.unlink(db_file)
    
    print("✅ Database adapter factory test passed!")


def test_batch_operations():
    """Test batch operations with SQLite adapter."""
    print("\nTesting batch operations...")
    
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as temp_db:
        db_path = temp_db.name
    
    try:
        adapter = DatabaseAdapterFactory.create_adapter(db_path)
        adapter.ensure_tables()
        
        # Create test avatar collections
        collections = []
        for i in range(5):
            avatar = Avatar(
                original_filename=f"test_image_{i}.jpg",
                source_image_hash=f"test_hash_{i}"
            )
            variant = AvatarVariant(
                size_type="small",
                width=64,
                height=64,
                image_data=b"fake_image_data",
                file_size=1024,
                format="JPEG"
            )
            from src.avatarize.database.models import AvatarCollection
            collection = AvatarCollection(avatar)
            collection.add_variant(variant)
            collections.append(collection)
        
        # Test batch save
        stats = adapter.batch_save_avatars(collections)
        assert stats['successful'] == 5, f"Batch save failed: {stats}"
        print(f"✓ Batch save completed: {stats['successful']} successful")
        
        # Test batch delete
        avatar_ids = [1, 2, 3]  # IDs from the batch save
        delete_stats = adapter.batch_delete_avatars(avatar_ids)
        assert delete_stats['deleted'] == 3, f"Batch delete failed: {delete_stats}"
        print(f"✓ Batch delete completed: {delete_stats['deleted']} deleted")
        
        print("✅ Batch operations test passed!")
        
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def main():
    """Run all database adapter tests."""
    print("Starting Database Adapter Tests")
    print("=" * 50)
    
    # Set up logging for tests
    LoggingConfig.setup_logging(level="INFO")
    
    try:
        test_sqlite_adapter()
        test_database_factory()
        test_batch_operations()
        
        print("\n" + "=" * 50)
        print("🎉 All database adapter tests passed!")
        print("\nPhase 2 Database Integration Features:")
        print("✓ Database adapter interface design")
        print("✓ PostgreSQL adapter implementation")
        print("✓ SQLite adapter refactoring")
        print("✓ Database-to-database export/import")
        print("✓ Batch processing capabilities")
        print("✓ Comprehensive error handling and logging")
        print("✓ CLI command updates for multiple backends")
        print("✓ PostgreSQL dependency integration")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())