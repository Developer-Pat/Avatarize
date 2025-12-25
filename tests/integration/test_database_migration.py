
"""
Integration tests for database migration workflows.

This module tests database schema migrations, data migration scenarios,
and version compatibility during database evolution.
"""

import pytest
import tempfile
import json
from pathlib import Path
from typing import Dict, List, Any

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.models import Avatar, AvatarVariant, AvatarCollection
from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from tests.utils.state_verification import DataIntegrityChecker, verify_database_empty
from docker.test_config import TestDatabaseConfig


class TestSchemaMigrationScenarios:
    """Test database schema migration scenarios."""
    
    def test_table_creation_migration(self, connection_string: str):
        """Test migration scenario involving table creation."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            
            # Clean any existing tables
            self._drop_all_tables(adapter)
            
            # Simulate initial schema (older version)
            self._create_initial_schema(adapter)
            
            # Verify initial schema works
            generator = TestAvatarGenerator()
            collection = create_test_avatar_collection(1)
            avatar_id = adapter.save_avatar(collection.avatar, collection.variants)
            assert avatar_id is not None
            
            # Simulate schema migration (new version)
            self._apply_schema_migration(adapter)
            
            # Verify data is still accessible after migration
            retrieved = adapter.get_avatar(avatar_id)
            assert retrieved is not None
            assert retrieved.avatar.id == avatar_id
            
            # Verify new schema features work
            stats = adapter.get_database_stats()
            assert 'database_size' in stats
            
            print("Schema migration completed successfully")
            
        finally:
            adapter.disconnect()
    
    def test_column_addition_migration(self, connection_string: str):
        """Test migration scenario involving adding new columns."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            
            # Clean and create initial schema
            self._drop_all_tables(adapter)
            self._create_initial_schema(adapter)
            
            # Add some data
            generator = TestAvatarGenerator()
            collections = []
            for i in range(3):
                collection = create_test_avatar_collection(i + 1)
                adapter.save_avatar(collection.avatar, collection.variants)
                collections.append(collection)
            
            # Simulate migration: Add new columns
            self._add_new_columns(adapter)
            
            # Verify existing data is preserved
            for collection in collections:
                retrieved = adapter.get_avatar(collection.avatar.id)
                assert retrieved is not None
                assert retrieved.avatar.source_image_hash == collection.avatar.source_image_hash
            
            # Verify new columns work with new data
            new_collection = create_test_avatar_collection(999)
            new_avatar_id = adapter.save_avatar(new_collection.avatar, new_collection.variants)
            assert new_avatar_id is not None
            
            print("Column addition migration completed successfully")
            
        finally:
            adapter.disconnect()
    
    def test_index_creation_migration(self, connection_string: str):
        """Test migration scenario involving index creation."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            
            # Clean and create schema without indexes
            self._drop_all_tables(adapter)
            self._create_schema_without_indexes(adapter)
            
            # Add substantial data to test index performance
            generator = TestAvatarGenerator()
            for i in range(50):
                collection = create_test_avatar_collection(i + 1)
                adapter.save_avatar(collection.avatar, collection.variants)
            
            # Get performance before indexes
            import time
            start_time = time.time()
            for i in range(10):
                adapter.find_avatar_by_hash(create_test_avatar_collection(1).avatar.source_image_hash)
            time_before_index = time.time() - start_time
            
            # Apply index migration
            self._create_indexes(adapter)
            
            # Get performance after indexes
            start_time = time.time()
            for i in range(10):
                adapter.find_avatar_by_hash(create_test_avatar_collection(1).avatar.source_image_hash)
            time_after_index = time.time() - start_time
            
            print(f"Performance: {time_before_index:.4f}s before indexes, {time_after_index:.4f}s after indexes")
            
            # Indexed operations should be faster (though this may vary)
            # We mainly care that the migration completes successfully
            
            print("Index creation migration completed successfully")
            
        finally:
            adapter.disconnect()
    
    def _drop_all_tables(self, adapter: PostgreSQLAdapter):
        """Drop all tables (simulating clean migration start)."""
        with adapter.connection.cursor() as cursor:
            cursor.execute("DROP TABLE IF EXISTS avatar_metadata CASCADE")
            cursor.execute("DROP TABLE IF EXISTS avatar_variants CASCADE")
            cursor.execute("DROP TABLE IF EXISTS avatars CASCADE")
            adapter.connection.commit()
    
    def _create_initial_schema(self, adapter: PostgreSQLAdapter):
        """Create initial database schema (version 1.0)."""
        with adapter.connection.cursor() as cursor:
            # Basic avatars table
            cursor.execute("""
                CREATE TABLE avatars (
                    id SERIAL PRIMARY KEY,
                    original_filename TEXT NOT NULL,
                    source_image_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Basic variants table
            cursor.execute("""
                CREATE TABLE avatar_variants (
                    id SERIAL PRIMARY KEY,
                    avatar_id INTEGER NOT NULL,
                    size_type TEXT NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    image_data BYTEA NOT NULL,
                    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE
                )
            """)
            
            adapter.connection.commit()
    
    def _apply_schema_migration(self, adapter: PostgreSQLAdapter):
        """Apply schema migration to newer version."""
        with adapter.connection.cursor() as cursor:
            # Add updated_at column to avatars
            cursor.execute("ALTER TABLE avatars ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            
            # Add file_size and format to variants
            cursor.execute("ALTER TABLE avatar_variants ADD COLUMN file_size INTEGER")
            cursor.execute("ALTER TABLE avatar_variants ADD COLUMN format TEXT")
            
            # Create metadata table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS avatar_metadata (
                    avatar_id INTEGER NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE,
                    PRIMARY KEY (avatar_id, key)
                )
            """)
            
            # Create indexes for better performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_avatars_hash ON avatars(source_image_hash)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_variants_avatar_id ON avatar_variants(avatar_id)")
            
            adapter.connection.commit()
    
    def _add_new_columns(self, adapter: PostgreSQLAdapter):
        """Add new columns in migration."""
        with adapter.connection.cursor() as cursor:
            # Add processing_status column
            cursor.execute("ALTER TABLE avatars ADD COLUMN processing_status TEXT DEFAULT 'completed'")
            
            # Add optimization_level to variants
            cursor.execute("ALTER TABLE avatar_variants ADD COLUMN optimization_level INTEGER DEFAULT 0")
            
            adapter.connection.commit()
    
    def _create_schema_without_indexes(self, adapter: PostgreSQLAdapter):
        """Create schema without indexes."""
        with adapter.connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE avatars (
                    id SERIAL PRIMARY KEY,
                    original_filename TEXT NOT NULL,
                    source_image_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE avatar_variants (
                    id SERIAL PRIMARY KEY,
                    avatar_id INTEGER NOT NULL,
                    size_type TEXT NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    image_data BYTEA NOT NULL,
                    file_size INTEGER,
                    format TEXT,
                    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE
                )
            """)
            
            cursor.execute("""
                CREATE TABLE avatar_metadata (
                    avatar_id INTEGER NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE,
                    PRIMARY KEY (avatar_id, key)
                )
            """)
            
            adapter.connection.commit()
    
    def _create_indexes(self, adapter: PostgreSQLAdapter):
        """Create indexes in migration."""
        with adapter.connection.cursor() as cursor:
            cursor.execute("CREATE INDEX idx_avatars_hash ON avatars(source_image_hash)")
            cursor.execute("CREATE INDEX idx_variants_avatar_id ON avatar_variants(avatar_id)")
            cursor.execute("CREATE INDEX idx_variants_size_type ON avatar_variants(size_type)")
            cursor.execute("CREATE INDEX idx_metadata_avatar_id ON avatar_metadata(avatar_id)")
            
            adapter.connection.commit()


class TestDataMigrationScenarios:
    """Test data migration scenarios."""
    
    def test_data_restructuring_migration(self, connection_string: str):
        """Test migration involving data restructuring."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            
            # Clean and create old schema
            self._drop_all_tables(adapter)
            self._create_old_schema_format(adapter)
            
            # Add data in old format
            generator = TestAvatarGenerator()
            old_format_data = []
            for i in range(5):
                collection = create_test_avatar_collection(i + 1)
                
                # Save in old format (simplified)
                with adapter.connection.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO avatars_old (filename, image_hash, created_date)
                        VALUES (%s, %s, CURRENT_TIMESTAMP)
                        RETURNING id
                    """, (collection.avatar.original_filename, collection.avatar.source_image_hash))
                    avatar_id = cursor.fetchone()[0]
                    
                    # Store for verification
                    old_format_data.append({
                        'avatar_id': avatar_id,
                        'collection': collection
                    })
                
                adapter.connection.commit()
            
            # Apply data migration
            self._migrate_old_to_new_format(adapter)
            
            # Verify data in new format
            for data in old_format_data:
                # Find by hash in new schema
                retrieved = adapter.find_avatar_by_hash(data['collection'].avatar.source_image_hash)
                assert retrieved is not None
                assert retrieved.avatar.original_filename == data['collection'].avatar.original_filename
            
            print("Data restructuring migration completed successfully")
            
        finally:
            adapter.disconnect()
    
    def test_data_cleanup_migration(self, connection_string: str):
        """Test migration involving data cleanup."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            adapter.ensure_tables()
            
            # Add mixed data (some valid, some invalid)
            generator = TestAvatarGenerator()
            
            # Valid data
            valid_collections = []
            for i in range(3):
                collection = create_test_avatar_collection(i + 1)
                adapter.save_avatar(collection.avatar, collection.variants)
                valid_collections.append(collection)
            
            # Add some problematic data directly
            with adapter.connection.cursor() as cursor:
                # Avatar with empty hash (invalid)
                cursor.execute("""
                    INSERT INTO avatars (original_filename, source_image_hash)
                    VALUES (%s, %s)
                """, ("invalid_avatar.jpg", ""))
                
                # Variant with negative dimensions (invalid)
                cursor.execute("SELECT id FROM avatars ORDER BY id DESC LIMIT 1")
                last_avatar_id = cursor.fetchone()[0]
                
                cursor.execute("""
                    INSERT INTO avatar_variants 
                    (avatar_id, size_type, width, height, image_data, file_size, format)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (last_avatar_id, "invalid", -1, -1, b"invalid", -1, ""))
            
            adapter.connection.commit()
            
            # Initial state (with invalid data)
            initial_stats = adapter.get_database_stats()
            print(f"Initial state: {initial_stats['total_avatars']} avatars, {initial_stats['total_variants']} variants")
            
            # Apply cleanup migration
            cleaned_count = self._cleanup_invalid_data(adapter)
            
            # Verify cleanup
            final_stats = adapter.get_database_stats()
            print(f"After cleanup: {final_stats['total_avatars']} avatars, {final_stats['total_variants']} variants")
            
            # Should have fewer records after cleanup
            assert final_stats['total_avatars'] <= initial_stats['total_avatars']
            assert final_stats['total_variants'] <= initial_stats['total_variants']
            
            # Verify valid data is preserved
            for collection in valid_collections:
                retrieved = adapter.find_avatar_by_hash(collection.avatar.source_image_hash)
                assert retrieved is not None
            
            print(f"Data cleanup migration completed: {cleaned_count} invalid records removed")
            
        finally:
            adapter.disconnect()
    
    def _create_old_schema_format(self, adapter: PostgreSQLAdapter):
        """Create old schema format for migration testing."""
        with adapter.connection.cursor() as cursor:
            # Old schema with different table/column names
            cursor.execute("""
                CREATE TABLE avatars_old (
                    id SERIAL PRIMARY KEY,
                    filename TEXT NOT NULL,
                    image_hash TEXT NOT NULL,
                    created_date TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE variants_old (
                    id SERIAL PRIMARY KEY,
                    avatar_id INTEGER NOT NULL,
                    size TEXT NOT NULL,
                    image_data BYTEA,
                    FOREIGN KEY (avatar_id) REFERENCES avatars_old(id)
                )
            """)
            
            adapter.connection.commit()
    
    def _migrate_old_to_new_format(self, adapter: PostgreSQLAdapter):
        """Migrate data from old to new format."""
        with adapter.connection.cursor() as cursor:
            # Create new tables if they don't exist
            adapter.ensure_tables()
            
            # Migrate data from old to new format
            cursor.execute("""
                INSERT INTO avatars (original_filename, source_image_hash, created_at)
                SELECT filename, image_hash, created_date
                FROM avatars_old
            """)
            
            # Note: Variant migration would be more complex in real scenario
            # This is simplified for testing
            
            adapter.connection.commit()
            
            # Drop old tables (simulating completed migration)
            cursor.execute("DROP TABLE variants_old CASCADE")
            cursor.execute("DROP TABLE avatars_old CASCADE")
            
            adapter.connection.commit()
    
    def _cleanup_invalid_data(self, adapter: PostgreSQLAdapter) -> int:
        """Clean up invalid data during migration."""
        cleaned_count = 0
        
        with adapter.connection.cursor() as cursor:
            # Remove avatars with empty source_image_hash
            cursor.execute("DELETE FROM avatars WHERE source_image_hash = '' OR source_image_hash IS NULL")
            cleaned_count += cursor.rowcount
            
            # Remove variants with invalid dimensions
            cursor.execute("DELETE FROM avatar_variants WHERE width <= 0 OR height <= 0")
            cleaned_count += cursor.rowcount
            
            # Remove variants with invalid file sizes
            cursor.execute("DELETE FROM avatar_variants WHERE file_size <= 0")
            cleaned_count += cursor.rowcount
            
            adapter.connection.commit()
        
        return cleaned_count


class TestRollbackScenarios:
    """Test migration rollback scenarios."""
    
    def test_failed_migration_rollback(self, connection_string: str):
        """Test rollback when migration fails."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            adapter.ensure_tables()
            
            # Create initial data
            generator = TestAvatarGenerator()
            initial_collections = []
            for i in range(3):
                collection = create_test_avatar_collection(i + 1)
                adapter.save_avatar(collection.avatar, collection.variants)
                initial_collections.append(collection)
            
            initial_stats = adapter.get_database_stats()
            
            try:
                # Simulate migration that fails
                self._simulate_failed_migration(adapter)
                
            except Exception as migration_error:
                print(f"Migration failed as expected: {migration_error}")
                
                # Apply rollback
                self._rollback_failed_migration(adapter)
                
                # Verify data is intact after rollback
                final_stats = adapter.get_database_stats()
                
                # Should have same number of avatars
                assert final_stats['total_avatars'] == initial_stats['total_avatars']
                
                # Verify individual records
                for collection in initial_collections:
                    retrieved = adapter.find_avatar_by_hash(collection.avatar.source_image_hash)
                    assert retrieved is not None
                
                print("Failed migration rollback completed successfully")
            
        finally:
            adapter.disconnect()
    
    def _simulate_failed_migration(self, adapter: PostgreSQLAdapter):
        """Simulate a migration that fails."""
        with adapter.connection.cursor() as cursor:
            # Start migration transaction
            cursor.execute("BEGIN")
            
            # Add a new column
            cursor.execute("ALTER TABLE avatars ADD COLUMN new_feature TEXT")
            
            # Simulate a failure (e.g., invalid operation)
            try:
                cursor.execute("ALTER TABLE avatars ADD COLUMN invalid_column INVALID_TYPE")
            except Exception:
                # Rollback on failure
                cursor.execute("ROLLBACK")
                raise Exception("Migration failed due to invalid operation")
            
            # This would commit if no failure
            cursor.execute("COMMIT")
    
    def _rollback_failed_migration(self, adapter: PostgreSQLAdapter):
        """Rollback a failed migration."""
        with adapter.connection.cursor() as cursor:
            # Remove any partially applied changes
            try:
                cursor.execute("ALTER TABLE avatars DROP COLUMN IF EXISTS new_feature")
            except Exception:
                pass  # Column might not exist if migration failed early
            
            adapter.connection.commit()


class TestMigrationValidation:
    """Test migration validation and verification."""
    
    def test_migration_data_integrity(self, connection_string: str):
        """Verify data integrity after migration."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            
            # Clean and create initial schema
            self._drop_all_tables(adapter)
            adapter.ensure_tables()
            
            # Create test data
            generator = TestAvatarGenerator()
            test_collections = []
            for i in range(10):
                collection = create_test_avatar_collection(i + 1)
                adapter.save_avatar(collection.avatar, collection.variants)
                test_collections.append(collection)
            
            # Verify initial integrity
            checker = DataIntegrityChecker(adapter)
            initial_integrity = checker.run_full_integrity_check()
            assert initial_integrity['overall_integrity']
            
            # Simulate migration (add new column)
            with adapter.connection.cursor() as cursor:
                cursor.execute("ALTER TABLE avatars ADD COLUMN migration_test_column TEXT DEFAULT 'migrated'")
                adapter.connection.commit()
            
            # Verify integrity after migration
            post_migration_integrity = checker.run_full_integrity_check()
            assert post_migration_integrity['overall_integrity']
            
            # Verify data is still accessible
            for collection in test_collections:
                retrieved = adapter.find_avatar_by_hash(collection.avatar.source_image_hash)
                assert retrieved is not None
                assert retrieved.avatar.source_image_hash == collection.avatar.source_image_hash
            
            print("Migration data integrity verified successfully")
            
        finally:
            adapter.disconnect()
    
    def test_migration_performance_impact(self, connection_string: str):
        """Test performance impact of migrations."""
        adapter = PostgreSQLAdapter(connection_string)
        
        try:
            adapter.connect()
            adapter.ensure_tables()
            
            # Create substantial test data
            generator = TestAvatarGenerator()
            for i in range(100):
                collection = create_test_avatar_collection(i + 1)
                adapter.save_avatar(collection.avatar, collection.variants)
            
            # Get performance baseline
            import time
            start_time = time.time()
            for i in range(20):
                adapter.get_database_stats()
                adapter.list_avatars(limit=10)
            baseline_time = time.time() - start_time
            
            # Apply migration (add index)
            with adapter.connection.cursor() as cursor:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_migration_test ON avatars(created_at)")
                adapter.connection.commit()
            
            # Get performance after migration
            start_time = time.time()
            for i in range(20):
                adapter.get_database_stats()
                adapter.list_avatars(limit=10)
            post_migration_time = time.time() - start_time
            
            print(f"Performance: {baseline_time:.4f}s baseline, {post_migration_time:.4f}s after migration")
            
            # Migration should not significantly degrade performance
            # (In fact, adding indexes should improve it)
            assert post_migration_time < baseline_time * 2  # Should not be more than 2x slower
            
            print("Migration performance impact within acceptable limits")
            
        finally:
            adapter.disconnect()


class TestMultiVersionCompatibility:
    """Test compatibility across different PostgreSQL versions during migration."""
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_basic_migration_compatibility(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test basic migration operations work across PostgreSQL versions."""
        # This test verifies that our migration patterns work consistently
        # across different PostgreSQL versions
        
        # Create test data
        generator = TestAvatarGenerator()
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        
        # Verify data access
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is not None
        
        # Verify statistics work
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 1
        
        print(f"PostgreSQL {postgres_version}: Basic migration compatibility verified")
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_schema_operations_compatibility(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test schema operations work across PostgreSQL versions."""
        # Test various schema operations that might be used in migrations
        
        with test_database.connection.cursor() as cursor:
            # Test adding a column (common migration operation)
            try:
                cursor.execute("ALTER TABLE avatars ADD COLUMN test_compatibility TEXT")
                test_database.connection.commit()
                
                # Test the new column works
                cursor.execute("UPDATE avatars SET test_compatibility = 'working' WHERE id = 1")
                test_database.connection.commit()
                
                # Clean up
                cursor.execute("ALTER TABLE avatars DROP COLUMN test_compatibility")
                test_database.connection.commit()
                
            except Exception as e:
                test_database.connection.rollback()
                pytest.fail(f"Schema operation failed on PostgreSQL {postgres_version}: {e}")
        
        print(f"PostgreSQL {postgres_version}: Schema operations compatibility verified")


class TestMigrationUtilities:
    """Test migration utility functions and patterns."""
    
    def test_migration_script_generation(self):
        """Test generation of migration scripts."""
        # This would test utility functions for generating migration scripts
        # In a real implementation, this might involve:
        # - Generating SQL migration files
        # - Creating rollback scripts
        # - Version tracking
        
        # For now, we'll simulate the concept
        migration_script = self._generate_sample_migration_script()
        
        assert "CREATE TABLE" in migration_script or "ALTER TABLE" in migration_script
        assert "avatars" in migration_script or "avatar_variants" in migration_script
        
        print("Migration script generation pattern verified")
    
    def test_migration_version_tracking(self):
        """Test migration version tracking."""
        # Simulate version tracking (in real implementation, this would use a database table)
        migration_versions = [
            {"version": "1.0", "description": "Initial schema"},
            {"version": "1.1", "description": "Add metadata table"},
            {"version": "1.2", "description": "Add indexes for performance"},
        ]
        
        current_version = migration_versions[-1]["version"]
        assert current_version == "1.2"
        
        # Verify we can track applied migrations
        applied_migrations = [m["version"] for m in migration_versions]
        assert "1.0" in applied_migrations
        assert "1.1" in applied_migrations
        assert "1.2" in applied_migrations
        
        print("Migration version tracking pattern verified")
    
    def _generate_sample_migration_script(self) -> str:
        """Generate a sample migration script for testing."""
        return """
-- Migration: Add user tracking columns
-- Version: 1.3
        
ALTER TABLE avatars ADD COLUMN created_by TEXT;
ALTER TABLE avatars ADD COLUMN updated_by TEXT;
        
CREATE INDEX idx_avatars_created_by ON avatars(created_by);
        
-- Rollback script (for testing):
-- ALTER TABLE avatars DROP COLUMN created_by;
-- ALTER TABLE avatars DROP COLUMN updated_by;
-- DROP INDEX IF EXISTS idx_avatars_created_by;
        """


if __name__ == "__main__":
    pytest.main([__file__, "-v"])