Migration Examples
==================

This guide demonstrates how to migrate data between different database systems.

SQLite to PostgreSQL Migration
------------------------------

Migrate from SQLite to PostgreSQL:

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory
   from avatarize.exporters import DatabaseExporter
   from avatarize.importers import DatabaseImporter

   # Source database (SQLite)
   source_db = DatabaseAdapterFactory.create_adapter("avatars.db")
   
   # Target database (PostgreSQL)
   target_db = DatabaseAdapterFactory.create_adapter("postgresql://user:pass@localhost/avatars")
   
   # Export from source and import to target
   exporter = DatabaseExporter(source_db)
   importer = DatabaseImporter(target_db)
   
   # Get all avatars from source
   avatars = exporter.export_all()
   
   # Import to target
   importer.import_batch(avatars)

Database Schema Migration
-------------------------

Handle schema changes during migration:

.. code-block:: python

   # Check if target database needs schema updates
   if not target_db.table_exists("avatars"):
       target_db.create_tables()
   
   # Migrate with data validation
   migrated_count = 0
   for avatar in avatars:
       if target_db.avatar_exists(avatar["hash"]):
           print(f"Skipping duplicate: {avatar['hash']}")
           continue
       target_db.insert_avatar(avatar)
       migrated_count += 1
   
   print(f"Migrated {migrated_count} avatars")

Batch Migration with Progress
-----------------------------

Large dataset migration with progress tracking:

.. code-block:: python

   from avatarize.utils import ProgressTracker
   
   def migrate_large_dataset(source_path, target_url, batch_size=1000):
       source_db = DatabaseAdapterFactory.create_adapter(source_path)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       total_avatars = source_db.count_avatars()
       tracker = ProgressTracker(total_avatars, "Migrating avatars")
       
       offset = 0
       while offset < total_avatars:
           batch = source_db.get_avatars_batch(offset, batch_size)
           if not batch:
               break
               
           target_db.insert_avatars_batch(batch)
           offset += len(batch)
           tracker.update(len(batch))
       
       tracker.complete()

Error Handling and Rollback
---------------------------

Safe migration with error handling:

.. code-block:: python

   import sqlite3
   import psycopg2
   
   def safe_migration(source_path, target_url):
       try:
           source_db = DatabaseAdapterFactory.create_adapter(source_path)
           target_db = DatabaseAdapterFactory.create_adapter(target_url)
           
           # Begin transaction
           target_db.begin_transaction()
           
           # Perform migration
           migrate_large_dataset(source_path, target_url)
           
           # Commit if successful
           target_db.commit_transaction()
           print("Migration completed successfully")
           
       except Exception as e:
           # Rollback on error
           target_db.rollback_transaction()
           print(f"Migration failed: {e}")
           raise