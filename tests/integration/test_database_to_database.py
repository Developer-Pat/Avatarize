"""
Integration tests for database-to-database operations.

This module tests operations that involve multiple database instances,
data transfer between databases, and cross-database validation.
"""

import pytest
import tempfile
from pathlib import Path
from typing import Dict, Any, List

from src.avatarize.database.postgres_adapter import PostgreSQLAdapter
from src.avatarize.database.base import DatabaseAdapterFactory
from src.avatarize.database.models import Avatar, AvatarVariant, AvatarCollection
from tests.utils.data_generators import TestAvatarGenerator, create_test_avatar_collection
from tests.utils.state_verification import DataIntegrityChecker, verify_avatar_completeness
from docker.test_config import TestDatabaseConfig


class TestDatabaseToDatabaseOperations:
    """Test operations involving multiple database instances."""
    
    def test_data_migration_between_databases(self, connection_string: str):
        """Test migrating data from one database to another."""
        # Create source and target databases (using same connection for testing)
        source_db = PostgreSQLAdapter(connection_string)
        target_db = PostgreSQLAdapter(connection_string)
        
        try:
            source_db.connect()
            target_db.connect()
            
            # Clean both databases
            self._clean_database(source_db)
            self._clean_database(target_db)
            
            # Create test data in source database
            generator = TestAvatarGenerator()
            source_collections = []
            
            for i in range(5):
                collection = create_test_avatar_collection(i + 1)
                source_db.save_avatar(collection.avatar, collection.variants)
                source_collections.append(collection)
            
            # Verify source data
            source_stats = source_db.get_database_stats()
            assert source_stats['total_avatars'] == 5
            
            # Migrate data to target database
            migrated_count = 0
            for collection in source_collections:
                avatar_id = target_db.save_avatar(collection.avatar, collection.variants)
                if avatar_id:
                    migrated_count += 1
            
            # Verify target data
            target_stats = target_db.get_database_stats()
            assert target_stats['total_avatars'] == migrated_count
            
            # Verify data integrity in target
            checker = DataIntegrityChecker(target_db)
            integrity_results = checker.run_full_integrity_check()
            assert integrity_results['overall_integrity']
            
            print(f"Successfully migrated {migrated_count} avatars between databases")
            
        finally:
            source_db.disconnect()
            target_db.disconnect()
    
    def test_cross_database_data_consistency(self, connection_string: str):
        """Test data consistency across multiple database instances."""
        # Create multiple database adapters (simulating different databases)
        db1 = PostgreSQLAdapter(connection_string)
        db2 = PostgreSQLAdapter(connection_string)
        
        try:
            db1.connect()
            db2.connect()
            
            # Clean both databases
            self._clean_database(db1)
            self._clean_database(db2)
            
            generator = TestAvatarGenerator()
            
            # Create identical data in both databases
            collections = []
            for i in range(3):
                collection = create_test_avatar_collection(i + 1)
                collections.append(collection)
                
                # Save to both databases
                db1.save_avatar(collection.avatar, collection.variants)
                db2.save_avatar(collection.avatar, collection.variants)
            
            # Verify both databases have same data
            db1_stats = db1.get_database_stats()
            db2_stats = db2.get_database_stats()
            
            assert db1_stats['total_avatars'] == db2_stats['total_avatars']
            assert db1_stats['total_variants'] == db2_stats['total_variants']
            
            # Verify individual records match
            for collection in collections:
                # Find by hash in both databases
                db1_avatar = db1.find_avatar_by_hash(collection.avatar.source_image_hash)
                db2_avatar = db2.find_avatar_by_hash(collection.avatar.source_image_hash)
                
                assert db1_avatar is not None
                assert db2_avatar is not None
                assert db1_avatar.source_image_hash == db2_avatar.source_image_hash
                assert db1_avatar.original_filename == db2_avatar.original_filename
            
            print("Cross-database data consistency verified successfully")
            
        finally:
            db1.disconnect()
            db2.disconnect()
    
    def test_database_synchronization_scenario(self, connection_string: str):
        """Test database synchronization scenarios."""
        primary_db = PostgreSQLAdapter(connection_string)
        secondary_db = PostgreSQLAdapter(connection_string)
        
        try:
            primary_db.connect()
            secondary_db.connect()
            
            # Clean both databases
            self._clean_database(primary_db)
            self._clean_database(secondary_db)
            
            generator = TestAvatarGenerator()
            
            # Simulate primary database receiving updates
            primary_updates = []
            for i in range(4):
                collection = create_test_avatar_collection(i + 1)
                primary_db.save_avatar(collection.avatar, collection.variants)
                primary_updates.append(collection)
            
            # Simulate synchronization to secondary
            synced_count = 0
            for collection in primary_updates:
                # Check if already exists in secondary (by hash)
                existing = secondary_db.find_avatar_by_hash(collection.avatar.source_image_hash)
                if not existing:
                    avatar_id = secondary_db.save_avatar(collection.avatar, collection.variants)
                    if avatar_id:
                        synced_count += 1
            
            # Verify synchronization
            primary_stats = primary_db.get_database_stats()
            secondary_stats = secondary_db.get_database_stats()
            
            assert primary_stats['total_avatars'] == len(primary_updates)
            assert secondary_stats['total_avatars'] == synced_count
            
            # Add more updates to primary
            additional_updates = []
            for i in range(2):
                collection = create_test_avatar_collection(i + 5)  # Different IDs
                primary_db.save_avatar(collection.avatar, collection.variants)
                additional_updates.append(collection)
            
            # Sync additional updates
            for collection in additional_updates:
                existing = secondary_db.find_avatar_by_hash(collection.avatar.source_image_hash)
                if not existing:
                    secondary_db.save_avatar(collection.avatar, collection.variants)
            
            # Final verification
            final_primary_stats = primary_db.get_database_stats()
            final_secondary_stats = secondary_db.get_database_stats()
            
            assert final_primary_stats['total_avatars'] == len(primary_updates) + len(additional_updates)
            assert final_secondary_stats['total_avatars'] == len(primary_updates) + len(additional_updates)
            
            print("Database synchronization scenario completed successfully")
            
        finally:
            primary_db.disconnect()
            secondary_db.disconnect()
    
    def test_data_export_import_workflow(self, connection_string: str):
        """Test data export and import workflow between databases."""
        source_db = PostgreSQLAdapter(connection_string)
        target_db = PostgreSQLAdapter(connection_string)
        
        try:
            source_db.connect()
            target_db.connect()
            
            # Clean both databases
            self._clean_database(source_db)
            self._clean_database(target_db)
            
            generator = TestAvatarGenerator()
            
            # Create source data
            source_collections = []
            for i in range(3):
                collection = create_test_avatar_collection(i + 1)
                source_db.save_avatar(collection.avatar, collection.variants)
                source_collections.append(collection)
            
            # Export data from source (simulate export process)
            exported_data = []
            for collection in source_collections:
                # In a real scenario, this might involve serialization, file export, etc.
                exported_data.append({
                    'avatar': collection.avatar,
                    'variants': collection.variants,
                    'metadata': collection.metadata
                })
            
            # Import data to target
            imported_count = 0
            for data in exported_data:
                avatar_id = target_db.save_avatar(data['avatar'], data['variants'])
                if avatar_id:
                    imported_count += 1
            
            # Verify import
            source_stats = source_db.get_database_stats()
            target_stats = target_db.get_database_stats()
            
            assert source_stats['total_avatars'] == len(source_collections)
            assert target_stats['total_avatars'] == imported_count
            
            # Verify data integrity in target
            checker = DataIntegrityChecker(target_db)
            integrity_results = checker.run_full_integrity_check()
            assert integrity_results['overall_integrity']
            
            print(f"Export/import workflow completed: {imported_count} avatars imported")
            
        finally:
            source_db.disconnect()
            target_db.disconnect()
    
    def test_multi_database_batch_operations(self, connection_string: str):
        """Test batch operations across multiple databases."""
        databases = []
        
        try:
            # Create multiple database instances
            for i in range(3):
                db = PostgreSQLAdapter(connection_string)
                db.connect()
                self._clean_database(db)
                databases.append(db)
            
            generator = TestAvatarGenerator()
            
            # Create batch data to distribute
            batch_collections = [create_test_avatar_collection(i + 1) for i in range(9)]
            
            # Distribute data across databases (round-robin)
            distribution_stats = {}
            for i, collection in enumerate(batch_collections):
                db_index = i % len(databases)
                db = databases[db_index]
                
                avatar_id = db.save_avatar(collection.avatar, collection.variants)
                if avatar_id:
                    distribution_stats[db_index] = distribution_stats.get(db_index, 0) + 1
            
            # Verify distribution
            total_distributed = sum(distribution_stats.values())
            assert total_distributed == len(batch_collections)
            
            # Each database should have roughly equal distribution
            expected_per_db = len(batch_collections) // len(databases)
            for db_index, count in distribution_stats.items():
                assert count >= expected_per_db - 1  # Allow for rounding
            
            # Aggregate statistics from all databases
            total_avatars = 0
            total_variants = 0
            
            for db in databases:
                stats = db.get_database_stats()
                total_avatars += stats['total_avatars']
                total_variants += stats['total_variants']
            
            assert total_avatars == len(batch_collections)
            assert total_variants > 0
            
            print(f"Multi-database batch operations: {total_avatars} avatars distributed across {len(databases)} databases")
            
        finally:
            for db in databases:
                db.disconnect()
    
    def test_database_rollback_scenario(self, connection_string: str):
        """Test rollback scenarios involving multiple databases."""
        primary_db = PostgreSQLAdapter(connection_string)
        backup_db = PostgreSQLAdapter(connection_string)
        
        try:
            primary_db.connect()
            backup_db.connect()
            
            # Clean both databases
            self._clean_database(primary_db)
            self._clean_database(backup_db)
            
            generator = TestAvatarGenerator()
            
            # Initial state - backup current data
            initial_collections = []
            for i in range(2):
                collection = create_test_avatar_collection(i + 1)
                primary_db.save_avatar(collection.avatar, collection.variants)
                backup_db.save_avatar(collection.avatar, collection.variants)
                initial_collections.append(collection)
            
            # Simulate problematic update in primary
            problematic_collection = create_test_avatar_collection(999)
            
            try:
                # This might fail or cause issues
                primary_db.save_avatar(problematic_collection.avatar, problematic_collection.variants)
                
                # If we get here, the update was successful but we want to rollback
                # Simulate rollback by restoring from backup
                self._clean_database(primary_db)
                
                # Restore from backup
                for collection in initial_collections:
                    primary_db.save_avatar(collection.avatar, collection.variants)
                
            except Exception as e:
                # If the update failed, we're already in a good state
                print(f"Problematic update failed (expected): {e}")
            
            # Verify primary is back to initial state
            primary_stats = primary_db.get_database_stats()
            backup_stats = backup_db.get_database_stats()
            
            assert primary_stats['total_avatars'] == backup_stats['total_avatars']
            assert primary_stats['total_avatars'] == len(initial_collections)
            
            print("Database rollback scenario completed successfully")
            
        finally:
            primary_db.disconnect()
            backup_db.disconnect()
    
    def test_cross_database_query_validation(self, connection_string: str):
        """Validate queries work consistently across database instances."""
        databases = []
        
        try:
            # Create multiple database instances
            for i in range(2):
                db = PostgreSQLAdapter(connection_string)
                db.connect()
                self._clean_database(db)
                databases.append(db)
            
            generator = TestAvatarGenerator()
            
            # Create identical test data in all databases
            test_collections = []
            for i in range(4):
                collection = create_test_avatar_collection(i + 1)
                test_collections.append(collection)
                
                for db in databases:
                    db.save_avatar(collection.avatar, collection.variants)
            
            # Test various queries on all databases
            query_results = {}
            
            for db_index, db in enumerate(databases):
                db_results = {}
                
                # Test list_avatars
                avatars = db.list_avatars(limit=10)
                db_results['list_count'] = len(avatars)
                
                # Test get_database_stats
                stats = db.get_database_stats()
                db_results['stats_avatars'] = stats['total_avatars']
                db_results['stats_variants'] = stats['total_variants']
                
                # Test find by hash
                if test_collections:
                    found_avatar = db.find_avatar_by_hash(test_collections[0].avatar.source_image_hash)
                    db_results['found_avatar'] = found_avatar is not None
                
                query_results[db_index] = db_results
            
            # Validate consistency across databases
            first_db_results = query_results[0]
            
            for db_index, results in query_results.items():
                assert results['list_count'] == first_db_results['list_count']
                assert results['stats_avatars'] == first_db_results['stats_avatars']
                assert results['stats_variants'] == first_db_results['stats_variants']
                assert results.get('found_avatar', False) == first_db_results.get('found_avatar', False)
            
            print("Cross-database query validation passed: all databases return consistent results")
            
        finally:
            for db in databases:
                db.disconnect()
    
    def _clean_database(self, adapter: PostgreSQLAdapter):
        """Clean all data from the database."""
        try:
            with adapter.connection.cursor() as cursor:
                cursor.execute("DELETE FROM avatar_metadata")
                cursor.execute("DELETE FROM avatar_variants")
                cursor.execute("DELETE FROM avatars")
                adapter.connection.commit()
        except Exception as e:
            adapter.connection.rollback()
            print(f"Warning: Failed to clean database: {e}")


class TestMultiVersionDatabaseCompatibility:
    """Test compatibility across different PostgreSQL versions."""
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_basic_operations_across_versions(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test basic operations work consistently across PostgreSQL versions."""
        generator = TestAvatarGenerator()
        
        # Test save operation
        collection = create_test_avatar_collection(1)
        avatar_id = test_database.save_avatar(collection.avatar, collection.variants)
        assert avatar_id is not None
        
        # Test retrieval
        retrieved = test_database.get_avatar(avatar_id)
        assert retrieved is not None
        assert retrieved.avatar.id == avatar_id
        
        # Test statistics
        stats = test_database.get_database_stats()
        assert stats['total_avatars'] == 1
        assert stats['total_variants'] > 0
        
        # Test deletion
        deleted = test_database.delete_avatar(avatar_id)
        assert deleted is True
        
        print(f"PostgreSQL {postgres_version}: All basic operations completed successfully")
    
    @pytest.mark.parametrize("postgres_version", ["13", "14", "15"], indirect=True)
    def test_data_integrity_across_versions(self, test_database: PostgreSQLAdapter, postgres_version: str):
        """Test data integrity is maintained across PostgreSQL versions."""
        generator = TestAvatarGenerator()
        
        # Create multiple avatars
        collections = []
        for i in range(3):
            collection = create_test_avatar_collection(i + 1)
            test_database.save_avatar(collection.avatar, collection.variants)
            collections.append(collection)
        
        # Verify data integrity
        checker = DataIntegrityChecker(test_database)
        integrity_results = checker.run_full_integrity_check()
        
        assert integrity_results['overall_integrity']
        assert integrity_results['table_counts']['avatars'] == len(collections)
        
        print(f"PostgreSQL {postgres_version}: Data integrity verified")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])