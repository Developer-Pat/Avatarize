Migration Guide
===============

This guide covers database migration and data transfer between different systems.

Migration Overview
------------------

Avatarize supports migration between:

- SQLite to PostgreSQL
- PostgreSQL to SQLite  
- SQLite to MySQL
- MySQL to PostgreSQL
- File-based to database
- Database to file-based export

Basic Migration
---------------

Simple migration between databases:

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory
   from avatarize.exporters import DatabaseExporter
   from avatarize.importers import DatabaseImporter

   def basic_migration(source_url, target_url):
       # Create source and target database adapters
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       # Export all data from source
       exporter = DatabaseExporter(source_db)
       avatars = exporter.export_all()
       
       # Import to target
       importer = DatabaseImporter(target_db)
       importer.import_batch(avatars)
       
       print(f"Migrated {len(avatars)} avatars")

Incremental Migration
---------------------

Migrate data incrementally:

.. code-block:: python

   def incremental_migration(source_url, target_url, batch_size=1000):
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       total_avatars = source_db.count_avatars()
       migrated_count = 0
       
       offset = 0
       while offset < total_avatars:
           # Get batch from source
           batch = source_db.get_avatars_batch(offset, batch_size)
           if not batch:
               break
           
           # Filter out duplicates
           new_avatars = []
           for avatar in batch:
               if not target_db.avatar_exists(avatar['source_hash']):
                   new_avatars.append(avatar)
           
           # Import batch to target
           if new_avatars:
               target_db.insert_avatars_batch(new_avatars)
               migrated_count += len(new_avatars)
           
           offset += len(batch)
           print(f"Progress: {offset}/{total_avatars}")
       
       print(f"Migration complete: {migrated_count} new avatars")

Schema Migration
----------------

Handle schema differences during migration:

.. code-block:: python

   def schema_migration(source_url, target_url, schema_mapping):
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       avatars = source_db.export_all()
       
       # Transform data according to schema mapping
       transformed_avatars = []
       for avatar in avatars:
           transformed = {}
           for source_key, target_key in schema_mapping.items():
               if source_key in avatar:
                   transformed[target_key] = avatar[source_key]
           transformed_avatars.append(transformed)
       
       # Import transformed data
       target_db.import_batch(transformed_avatars)
       
       print(f"Migrated {len(transformed_avatars)} avatars with schema transformation")

Data Validation Migration
-------------------------

Validate data during migration:

.. code-block:: python

   def validated_migration(source_url, target_url):
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       avatars = source_db.export_all()
       
       valid_avatars = []
       invalid_avatars = []
       
       for avatar in avatars:
           # Validate required fields
           if not all(key in avatar for key in ['source_hash', 'variants']):
               invalid_avatars.append(avatar)
               continue
           
           # Validate variant structure
           valid_variants = []
           for variant in avatar.get('variants', []):
               if 'path' in variant and 'size' in variant:
                   valid_variants.append(variant)
           
           if not valid_variants:
               invalid_avatars.append(avatar)
               continue
           
           # Update with valid variants only
           avatar['variants'] = valid_variants
           valid_avatars.append(avatar)
       
       # Import valid avatars
       target_db.import_batch(valid_avatars)
       
       print(f"Migrated {len(valid_avatars)} valid avatars")
       if invalid_avatars:
           print(f"Skipped {len(invalid_avatars)} invalid avatars")

Rollback Migration
------------------

Migration with rollback capability:

.. code-block:: python

   def rollback_migration(source_url, target_url):
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       # Create backup before migration
       backup_data = target_db.export_all()
       
       try:
           # Perform migration
           avatars = source_db.export_all()
           target_db.import_batch(avatars)
           
           # Verify migration
           target_count = target_db.count_avatars()
           source_count = source_db.count_avatars()
           
           if target_count >= source_count:
               print("Migration successful")
           else:
               raise Exception("Migration verification failed")
               
       except Exception as e:
           # Rollback on error
           print(f"Migration failed, rolling back: {e}")
           target_db.clear_database()
           target_db.import_batch(backup_data)
           raise

File to Database Migration
--------------------------

Migrate from file system to database:

.. code-block:: python

   from pathlib import Path
   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory

   def file_to_database_migration(image_dir, database_url):
       creator = AvatarCreator()
       db = DatabaseAdapterFactory.create_adapter(database_url)
       
       image_paths = list(Path(image_dir).glob("*.jpg"))
       
       migrated_count = 0
       for image_path in image_paths:
           try:
               # Check if already migrated
               image_hash = creator.calculate_hash(str(image_path))
               if db.avatar_exists(image_hash):
                   print(f"Skipping {image_path.name} - already in database")
                   continue
               
               # Create variants and store
               variants, source_hash = creator.create_variants(
                   str(image_path), "./output"
               )
               
               avatar_data = {
                   'source_hash': source_hash,
                   'variants': variants,
                   'original_path': str(image_path)
               }
               
               db.insert_avatar(avatar_data)
               migrated_count += 1
               print(f"Migrated {image_path.name}")
               
           except Exception as e:
               print(f"Failed to migrate {image_path.name}: {e}")
       
       print(f"File to database migration complete: {migrated_count} images")

Database to File Migration
--------------------------

Export database to file system:

.. code-block:: python

   def database_to_file_migration(database_url, output_dir):
       db = DatabaseAdapterFactory.create_adapter(database_url)
       output_path = Path(output_dir)
       output_path.mkdir(parents=True, exist_ok=True)
       
       avatars = db.export_all()
       
       exported_count = 0
       for avatar in avatars:
           try:
               # Export variants to files
               for variant in avatar.get('variants', []):
                   if 'path' in variant:
                       # Copy variant file to output directory
                       source_path = Path(variant['path'])
                       if source_path.exists():
                           target_path = output_path / source_path.name
                           shutil.copy2(source_path, target_path)
                           exported_count += 1
               
           except Exception as e:
               print(f"Failed to export avatar {avatar.get('source_hash', 'unknown')}: {e}")
       
       print(f"Database to file migration complete: {exported_count} files")

Performance Migration
---------------------

Optimized migration for large datasets:

.. code-block:: python

   import multiprocessing as mp

   def parallel_migration(source_url, target_url, workers=4):
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       total_avatars = source_db.count_avatars()
       batch_size = 1000
       
       def migrate_batch(batch_range):
           start, end = batch_range
           batch_avatars = source_db.get_avatars_range(start, end)
           
           # Filter duplicates
           new_avatars = []
           for avatar in batch_avatars:
               if not target_db.avatar_exists(avatar['source_hash']):
                   new_avatars.append(avatar)
           
           if new_avatars:
               target_db.insert_avatars_batch(new_avatars)
           
           return len(new_avatars)
       
       # Create batch ranges for parallel processing
       batch_ranges = []
       for i in range(0, total_avatars, batch_size):
           batch_ranges.append((i, min(i + batch_size, total_avatars)))
       
       # Process in parallel
       with mp.Pool(workers) as pool:
           results = pool.map(migrate_batch, batch_ranges)
       
       total_migrated = sum(results)
       print(f"Parallel migration complete: {total_migrated} avatars")

Migration Monitoring
--------------------

Monitor migration progress:

.. code-block:: python

   from avatarize.utils import ProgressTracker

   def monitored_migration(source_url, target_url):
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       total_avatars = source_db.count_avatars()
       tracker = ProgressTracker(total_avatars, "Migrating avatars")
       
       offset = 0
       batch_size = 500
       
       while offset < total_avatars:
           batch = source_db.get_avatars_batch(offset, batch_size)
           if not batch:
               break
           
           # Filter and migrate batch
           new_avatars = []
           for avatar in batch:
               if not target_db.avatar_exists(avatar['source_hash']):
                   new_avatars.append(avatar)
           
           if new_avatars:
               target_db.insert_avatars_batch(new_avatars)
           
           offset += len(batch)
           tracker.update(len(batch))
       
       tracker.complete()

Migration Best Practices
------------------------

Follow these best practices for successful migrations:

1. **Always backup** target database before migration
2. **Validate data** during migration process
3. **Use incremental migration** for large datasets
4. **Monitor progress** with progress tracking
5. **Handle schema differences** with transformation
6. **Test migration** with sample data first
7. **Plan for rollback** in case of failures
8. **Verify migration results** with counts and samples
9. **Use parallel processing** for performance
10. **Document migration process** for future reference

Common Migration Scenarios
--------------------------

**Scenario 1: Development to Production**
- Migrate from SQLite (development) to PostgreSQL (production)
- Use incremental migration with validation

**Scenario 2: Database Upgrade**
- Migrate from older schema to new schema
- Use schema migration with transformation

**Scenario 3: System Migration**
- Migrate from file-based to database system
- Use file to database migration

**Scenario 4: Backup and Restore**
- Export database to files for backup
- Use database to file migration