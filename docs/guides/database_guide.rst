Database Guide
==============

This guide covers database operations and integration with Avatarize.

Supported Databases
-------------------

Avatarize supports multiple database systems:

- **SQLite**: Lightweight, file-based database (default)
- **PostgreSQL**: Advanced features, better performance
- **MySQL**: Popular relational database

Database Configuration
----------------------

Configure database connections:

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory

   # SQLite database
   sqlite_db = DatabaseAdapterFactory.create_adapter("avatars.db")

   # PostgreSQL database
   postgres_db = DatabaseAdapterFactory.create_adapter(
       "postgresql://user:password@localhost/avatars"
   )

   # MySQL database
   mysql_db = DatabaseAdapterFactory.create_adapter(
       "mysql://user:password@localhost/avatars"
   )

Basic Database Operations
-------------------------

Store and retrieve avatars:

.. code-block:: python

   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory

   # Create avatar variants
   creator = AvatarCreator()
   variants, source_hash = creator.create_variants("source.jpg", "./output")

   # Store in database
   db = DatabaseAdapterFactory.create_adapter("avatars.db")
   
   avatar_data = {
       'source_hash': source_hash,
       'variants': variants,
       'original_path': "source.jpg",
       'created_at': "2024-01-01 12:00:00"
   }
   
   db.insert_avatar(avatar_data)

   # Retrieve avatar by hash
   avatar = db.get_avatar_by_hash(source_hash)
   print(f"Found avatar with {len(avatar['variants'])} variants")

   # Check if avatar exists
   exists = db.avatar_exists(source_hash)
   print(f"Avatar exists: {exists}")

Batch Operations
----------------

Work with multiple avatars efficiently:

.. code-block:: python

   # Insert multiple avatars
   avatar_list = [avatar_data1, avatar_data2, avatar_data3]
   db.insert_avatars_batch(avatar_list)

   # Get avatars in batches
   avatars = db.get_avatars_batch(offset=0, limit=100)

   # Count total avatars
   total = db.count_avatars()
   print(f"Total avatars in database: {total}")

Database Schema
---------------

The default avatar table structure:

.. code-block:: sql

   CREATE TABLE avatars (
       id INTEGER PRIMARY KEY AUTOINCREMENT,
       source_hash TEXT UNIQUE NOT NULL,
       original_path TEXT,
       variants JSON,
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );

   CREATE INDEX idx_source_hash ON avatars(source_hash);
   CREATE INDEX idx_created_at ON avatars(created_at);

Custom Schema
-------------

Use custom database schema:

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory

   custom_schema = {
       'table_name': 'custom_avatars',
       'columns': {
           'id': 'INTEGER PRIMARY KEY AUTOINCREMENT',
           'avatar_hash': 'TEXT UNIQUE NOT NULL',
           'source_file': 'TEXT',
           'variant_data': 'JSON',
           'timestamp': 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP'
       }
   }

   db = DatabaseAdapterFactory.create_adapter(
       "avatars.db",
       schema_config=custom_schema
   )

Database Migration
------------------

Migrate between database systems:

.. code-block:: python

   def migrate_database(source_url, target_url):
       source_db = DatabaseAdapterFactory.create_adapter(source_url)
       target_db = DatabaseAdapterFactory.create_adapter(target_url)
       
       # Export all data from source
       avatars = source_db.export_all()
       
       # Import to target
       target_db.import_batch(avatars)
       
       print(f"Migrated {len(avatars)} avatars")

Performance Optimization
------------------------

Optimize database performance:

.. code-block:: python

   # Use transactions for batch operations
   db.begin_transaction()
   try:
       for avatar in large_avatar_list:
           db.insert_avatar(avatar)
       db.commit_transaction()
   except Exception as e:
       db.rollback_transaction()
       raise e

   # Use indexes for frequent queries
   db.create_index("source_hash")
   db.create_index("created_at")

   # Configure connection pooling (PostgreSQL/MySQL)
   db_config = {
       'pool_size': 10,
       'max_overflow': 20,
       'pool_recycle': 3600
   }
   db = DatabaseAdapterFactory.create_adapter(
       "postgresql://...",
       pool_config=db_config
   )

Error Handling
--------------

Handle database errors gracefully:

.. code-block:: python

   try:
       db.insert_avatar(avatar_data)
   except db.DuplicateError:
       print("Avatar already exists in database")
   except db.ConnectionError:
       print("Database connection failed")
   except Exception as e:
       print(f"Database error: {e}")

   # Check database health
   is_healthy = db.check_health()
   if not is_healthy:
       print("Database connection is unhealthy")

Backup and Recovery
-------------------

Backup and restore database:

.. code-block:: python

   # Export database to file
   backup_data = db.export_all()
   with open("backup.json", "w") as f:
       json.dump(backup_data, f)

   # Restore from backup
   with open("backup.json", "r") as f:
       backup_data = json.load(f)
   db.import_batch(backup_data)

Monitoring and Logging
----------------------

Monitor database operations:

.. code-block:: python

   # Enable query logging
   db.enable_query_logging()

   # Get performance metrics
   metrics = db.get_performance_metrics()
   print(f"Query count: {metrics['query_count']}")
   print(f"Average query time: {metrics['avg_query_time']}ms")

   # Monitor connection pool
   pool_stats = db.get_pool_stats()
   print(f"Active connections: {pool_stats['active']}")
   print(f"Available connections: {pool_stats['available']}")