"""
Database Integration Examples for Avatarize

This module demonstrates advanced database operations including
multi-database support, batch operations, and database migrations.
"""

import os
from pathlib import Path
from avatarize.core import AvatarCreator
from avatarize.database import DatabaseAdapterFactory
from avatarize.importers.file_importer import FileImporter
from avatarize.exporters.file_exporter import FileExporter
from avatarize.importers.db_importer import DatabaseImporter
from avatarize.exporters.db_exporter import DatabaseExporter


def example_sqlite_operations():
    """
    Example: SQLite database operations.
    
    Demonstrates basic SQLite integration.
    """
    print("=== Example: SQLite Database Operations ===")
    
    # Create SQLite database adapter
    db_path = "sqlite_example.db"
    db = DatabaseAdapterFactory.create_adapter(db_path)
    
    try:
        # Connect and ensure tables
        db.connect()
        db.ensure_tables()
        
        # Create avatar creator and importer
        creator = AvatarCreator()
        importer = FileImporter(creator, db)
        
        # Simulate importing some images (in real usage, provide actual image paths)
        print("SQLite database setup complete")
        print(f"Database file: {db_path}")
        
        # Get database statistics
        stats = db.get_database_stats()
        print(f"Database stats: {stats}")
        
    except Exception as e:
        print(f"Error with SQLite operations: {e}")
    
    finally:
        # Clean up
        if os.path.exists(db_path):
            os.remove(db_path)


def example_postgresql_operations():
    """
    Example: PostgreSQL database operations.
    
    Demonstrates PostgreSQL integration (requires PostgreSQL server).
    """
    print("\n=== Example: PostgreSQL Database Operations ===")
    
    # PostgreSQL connection string - use environment variables or replace with your actual connection details
    # Example: postgresql://username:password@localhost/avatarize
    postgres_connection = os.getenv(
        "AVATARIZE_POSTGRES_CONNECTION",
        "postgresql://username:password@localhost/avatarize"  # Replace with your actual connection
    )
    
    try:
        # Create PostgreSQL adapter
        db = DatabaseAdapterFactory.create_adapter(postgres_connection)
        db.connect()
        db.ensure_tables()
        
        print("PostgreSQL database setup complete")
        print(f"Connection: {postgres_connection}")
        print("Note: Using environment variable AVATARIZE_POSTGRES_CONNECTION or default placeholder")
        
        # PostgreSQL-specific operations can be performed here
        stats = db.get_database_stats()
        print(f"Database stats: {stats}")
        
    except ImportError:
        print("PostgreSQL support not available. Install psycopg[binary] to enable PostgreSQL support.")
    except Exception as e:
        print(f"Error with PostgreSQL operations: {e}")


def example_database_migration():
    """
    Example: Migrate data between databases.
    
    Demonstrates database-to-database migration.
    """
    print("\n=== Example: Database Migration ===")
    
    # Source and target databases
    source_db_path = "source_avatars.db"
    target_db_path = "target_avatars.db"
    
    try:
        # Setup source database with some data
        source_db = DatabaseAdapterFactory.create_adapter(source_db_path)
        source_db.connect()
        source_db.ensure_tables()
        
        # Setup target database
        target_db = DatabaseAdapterFactory.create_adapter(target_db_path)
        target_db.connect()
        target_db.ensure_tables()
        
        # Create database importer for migration
        importer = DatabaseImporter(target_db)
        
        # Perform migration
        source_params = {'connection_string': source_db_path}
        stats = importer.import_batch(source_params, batch_size=50)
        
        print("Database migration completed:")
        print(f"  Total processed: {stats['total_processed']}")
        print(f"  Imported: {stats['imported']}")
        print(f"  Duplicates skipped: {stats['duplicates_skipped']}")
        print(f"  Errors: {stats['errors']}")
        
    except Exception as e:
        print(f"Error during database migration: {e}")
    
    finally:
        # Clean up
        for db_path in [source_db_path, target_db_path]:
            if os.path.exists(db_path):
                os.remove(db_path)


def example_batch_operations():
    """
    Example: Batch operations for efficiency.
    
    Demonstrates batch processing of multiple avatars.
    """
    print("\n=== Example: Batch Operations ===")
    
    db_path = "batch_operations.db"
    db = DatabaseAdapterFactory.create_adapter(db_path)
    
    try:
        db.connect()
        db.ensure_tables()
        
        # Example of batch operations (in real usage, you'd have actual avatar data)
        from avatarize.database.models import Avatar, AvatarVariant, AvatarCollection
        
        # This is a conceptual example - in practice you'd create actual avatar collections
        print("Batch operations setup complete")
        print("In practice, you would:")
        print("  1. Create multiple AvatarCollection objects")
        print("  2. Use db.batch_save_avatars() to save them efficiently")
        print("  3. Use db.batch_delete_avatars() to delete multiple avatars")
        
        # Get batch operation statistics
        stats = db.get_database_stats()
        print(f"Database stats: {stats}")
        
    except Exception as e:
        print(f"Error with batch operations: {e}")
    
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)


def example_multi_database_scenarios():
    """
    Example: Working with multiple database types.
    
    Demonstrates using different database adapters in the same application.
    """
    print("\n=== Example: Multi-Database Scenarios ===")
    
    databases = {
        'sqlite_dev': 'development.db',
        'sqlite_test': 'test.db',
        # 'postgres_prod': 'postgresql://user:pass@localhost/production'
    }
    
    for db_name, connection_string in databases.items():
        try:
            db = DatabaseAdapterFactory.create_adapter(connection_string)
            db.connect()
            db.ensure_tables()
            
            print(f"✅ {db_name}: Connected successfully")
            
            # Perform operations specific to this database
            stats = db.get_database_stats()
            print(f"   Stats: {stats}")
            
        except Exception as e:
            print(f"❌ {db_name}: {e}")
        
        finally:
            # Clean up SQLite files
            if connection_string.endswith('.db') and os.path.exists(connection_string):
                os.remove(connection_string)


if __name__ == "__main__":
    # Run database integration examples
    example_sqlite_operations()
    example_postgresql_operations()
    example_database_migration()
    example_batch_operations()
    example_multi_database_scenarios()
    
    print("\n=== Database Integration Examples Completed ===")
    print("Note: PostgreSQL examples require a running PostgreSQL server and proper connection details.")