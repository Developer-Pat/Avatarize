API Reference Guide
===================

This guide provides a comprehensive reference for Avatarize's API.

Core API
--------

AvatarCreator
~~~~~~~~~~~~~

The main class for creating avatar variants.

.. code-block:: python

   from avatarize.core import AvatarCreator

   # Initialize creator
   creator = AvatarCreator()

   # Create variants from source image
   variants, source_hash = creator.create_variants(
       source_image="path/to/image.jpg",
       output_dir="./output",
       sizes=[64, 128, 256],
       quality=85,
       format="JPEG"
   )

   # Create single variant
   variant = creator.create_variant(
       source_image="path/to/image.jpg",
       output_dir="./output",
       size=128,
       filename_prefix="avatar"
   )

Methods:

- ``create_variants(source_image, output_dir, sizes, **kwargs)``
- ``create_variant(source_image, output_dir, size, **kwargs)``
- ``calculate_hash(image_path)``

AsyncAvatarCreator
~~~~~~~~~~~~~~~~~~

Asynchronous version of AvatarCreator.

.. code-block:: python

   from avatarize.core import AsyncAvatarCreator
   import asyncio

   async def create_avatars_async():
       creator = AsyncAvatarCreator()
       variants, source_hash = await creator.create_variants(
           "source.jpg", "./output", sizes=[64, 128, 256]
       )
       return variants, source_hash

   # Usage
   variants, source_hash = asyncio.run(create_avatars_async())

Database API
------------

DatabaseAdapterFactory
~~~~~~~~~~~~~~~~~~~~~~

Factory for creating database adapters.

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory

   # SQLite adapter
   sqlite_db = DatabaseAdapterFactory.create_adapter("avatars.db")

   # PostgreSQL adapter
   postgres_db = DatabaseAdapterFactory.create_adapter(
       "postgresql://user:password@localhost/avatars"
   )

   # MySQL adapter
   mysql_db = DatabaseAdapterFactory.create_adapter(
       "mysql://user:password@localhost/avatars"
   )

BaseDatabaseAdapter
~~~~~~~~~~~~~~~~~~~

Base class for all database adapters.

.. code-block:: python

   # Common methods available on all adapters
   db.insert_avatar(avatar_data)
   db.get_avatar_by_hash(source_hash)
   db.avatar_exists(source_hash)
   db.update_avatar(source_hash, updates)
   db.delete_avatar(source_hash)
   db.count_avatars()
   db.get_avatars_batch(offset, limit)
   db.insert_avatars_batch(avatar_list)
   db.export_all()
   db.import_batch(avatars)
   db.clear_database()
   db.create_tables()
   db.table_exists(table_name)

SQLiteAdapter
~~~~~~~~~~~~~

SQLite-specific database operations.

.. code-block:: python

   from avatarize.database import SQLiteAdapter

   db = SQLiteAdapter("avatars.db")
   # Inherits all BaseDatabaseAdapter methods

PostgreSQLAdapter
~~~~~~~~~~~~~~~~~

PostgreSQL-specific database operations.

.. code-block:: python

   from avatarize.database import PostgreSQLAdapter

   db = PostgreSQLAdapter("postgresql://user:pass@localhost/avatars")
   # Additional PostgreSQL-specific methods
   db.enable_connection_pooling(pool_size=10)
   db.get_connection_stats()

Import/Export API
-----------------

FileImporter
~~~~~~~~~~~~

Import images from file system.

.. code-block:: python

   from avatarize.importers import FileImporter

   importer = FileImporter()
   images = importer.import_from_directory("./images")
   
   for image in images:
       print(f"Imported: {image['path']}")

DatabaseImporter
~~~~~~~~~~~~~~~~

Import data from database.

.. code-block:: python

   from avatarize.importers import DatabaseImporter
   from avatarize.database import DatabaseAdapterFactory

   source_db = DatabaseAdapterFactory.create_adapter("source.db")
   importer = DatabaseImporter(source_db)
   avatars = importer.import_all()

FileExporter
~~~~~~~~~~~~

Export avatars to file system.

.. code-block:: python

   from avatarize.exporters import FileExporter

   exporter = FileExporter()
   exported_files = exporter.export_to_directory(
       avatars, "./export", format="JPEG", quality=90
   )

DatabaseExporter
~~~~~~~~~~~~~~~~

Export data to database.

.. code-block:: python

   from avatarize.exporters import DatabaseExporter
   from avatarize.database import DatabaseAdapterFactory

   target_db = DatabaseAdapterFactory.create_adapter("target.db")
   exporter = DatabaseExporter(target_db)
   exporter.export_batch(avatars)

Utility API
-----------

HashUtils
~~~~~~~~~~

Utility functions for image hashing.

.. code-block:: python

   from avatarize.utils import HashUtils

   hash_utils = HashUtils()
   
   # Calculate hash for image
   image_hash = hash_utils.calculate_image_hash("image.jpg")
   
   # Compare two images
   similarity = hash_utils.compare_images("image1.jpg", "image2.jpg")

ProgressTracker
~~~~~~~~~~~~~~~

Track progress of long-running operations.

.. code-block:: python

   from avatarize.utils import ProgressTracker

   tracker = ProgressTracker(total_items=1000, description="Processing")
   
   for i in range(1000):
       # Process item
       tracker.update(1)
   
   tracker.complete()

ImageUtils
~~~~~~~~~~

Image processing utilities.

.. code-block:: python

   from avatarize.utils import ImageUtils

   image_utils = ImageUtils()
   
   # Resize image
   resized = image_utils.resize_image("source.jpg", 128, 128)
   
   # Convert format
   converted = image_utils.convert_format("source.jpg", "PNG")

DuplicateDetector
~~~~~~~~~~~~~~~~~

Detect duplicate images.

.. code-block:: python

   from avatarize.utils import DuplicateDetector

   detector = DuplicateDetector()
   
   # Find duplicates in directory
   duplicates = detector.find_duplicates("./images")
   
   # Check if two images are duplicates
   is_duplicate = detector.is_duplicate("img1.jpg", "img2.jpg")

CLI API
-------

Command Line Interface commands.

.. code-block:: python

   from avatarize.cli import commands

   # Create command
   commands.create(
       source="image.jpg",
       output="./output",
       sizes=[64, 128, 256],
       database="avatars.db"
   )

   # Import command
   commands.import_images(
       source_dir="./images",
       database="avatars.db"
   )

   # Export command
   commands.export_avatars(
       database="avatars.db",
       output_dir="./export"
   )

Configuration API
-----------------

Configuration management.

.. code-block:: python

   from avatarize.config import Config

   # Load configuration
   config = Config.load("config.json")
   
   # Get settings
   default_sizes = config.get("default_sizes", [64, 128, 256])
   database_url = config.get("database_url", "avatars.db")
   
   # Update configuration
   config.set("quality", 90)
   config.save()

Error Handling API
------------------

Custom exceptions and error handling.

.. code-block:: python

   from avatarize.exceptions import (
       AvatarizeError,
       ImageProcessingError,
       DatabaseError,
       DuplicateAvatarError,
       ConfigurationError
   )

   try:
       # Avatarize operations
       pass
   except ImageProcessingError as e:
       print(f"Image processing failed: {e}")
   except DatabaseError as e:
       print(f"Database operation failed: {e}")
   except AvatarizeError as e:
       print(f"Avatarize error: {e}")

Event API
---------

Event system for monitoring operations.

.. code-block:: python

   from avatarize.events import EventManager

   def on_avatar_created(event):
       print(f"Avatar created: {event.data['source_hash']}")

   def on_avatar_exported(event):
       print(f"Avatar exported: {event.data['file_path']}")

   # Register event handlers
   event_manager = EventManager()
   event_manager.register("avatar_created", on_avatar_created)
   event_manager.register("avatar_exported", on_avatar_exported)

   # Trigger events
   event_manager.trigger("avatar_created", {
       'source_hash': 'abc123',
       'variants_count': 3
   })

Common Parameters
-----------------

**Image Processing Parameters**
- ``source_image``: Path to source image file
- ``output_dir``: Directory for output files
- ``sizes``: List of sizes for variants (default: [64, 128, 256])
- ``quality``: Image quality (1-100, default: 85)
- ``format``: Output format ('JPEG', 'PNG', 'WEBP')
- ``preserve_aspect_ratio``: Maintain aspect ratio (default: True)

**Database Parameters**
- ``database_url``: Database connection URL
- ``schema_config``: Custom schema configuration
- ``pool_config``: Connection pool configuration

**CLI Parameters**
- ``--sizes``: Comma-separated list of sizes
- ``--quality``: Output quality
- ``--format``: Output format
- ``--database``: Database file/URL
- ``--config``: Configuration file

Return Values
-------------

**AvatarCreator Methods**
- Returns tuple: ``(variants, source_hash)``
- ``variants``: List of variant dictionaries
- ``source_hash``: Hash of source image

**Database Methods**
- ``insert_avatar()``: Returns inserted avatar ID
- ``get_avatar_by_hash()``: Returns avatar dictionary or None
- ``count_avatars()``: Returns integer count

**Import/Export Methods**
- Return lists of processed items
- Each item contains metadata about the operation

For detailed method signatures and additional parameters, see the full API documentation in the :doc:`API Reference </api/index>` section.