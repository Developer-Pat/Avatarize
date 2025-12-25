Quick Start Guide
=================

This guide will help you get started with Avatarize quickly.

Overview
--------

Avatarize is a Python package for managing and generating avatars with multi-database support. It can:

- Create multiple avatar variants from source images
- Store avatars in databases (SQLite, PostgreSQL)
- Import/export avatars between different systems
- Detect duplicate images
- Handle batch operations efficiently

Basic Usage
-----------

### 1. Create Avatar Variants

The simplest way to use Avatarize is to create avatar variants from a source image:

.. code-block:: python

   from avatarize.core import AvatarCreator

   # Create avatar variants
   creator = AvatarCreator()
   variants, source_hash = creator.create_variants("source.jpg", "./output")

   print(f"Created {len(variants)} variants:")
   for size_name in variants.keys():
       print(f"  - {size_name}")

### 2. Store in Database

Store avatars in a database for later retrieval:

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory
   from avatarize.importers.file_importer import FileImporter

   # Create database adapter
   db = DatabaseAdapterFactory.create_adapter("avatars.db")
   db.ensure_tables()

   # Import images into database
   creator = AvatarCreator()
   importer = FileImporter(creator, db)
   importer.import_file("image.jpg")

### 3. Export from Database

Export avatars from database to files:

.. code-block:: python

   from avatarize.exporters.file_exporter import FileExporter

   exporter = FileExporter(db)
   exporter.export_all_avatars("./export")

CLI Quick Start
---------------

### Basic Commands

1. **Create avatar variants**:

   .. code-block:: bash

      avatarize create image.jpg --output-dir ./avatars

2. **Import images into database**:

   .. code-block:: bash

      avatarize import ./images --database avatars.db

3. **Export avatars from database**:

   .. code-block:: bash

      avatarize export --database avatars.db --output-dir ./export

4. **Detect duplicate images**:

   .. code-block:: bash

      avatarize detect-duplicates ./images --method perceptual

5. **List avatars in database**:

   .. code-block:: bash

      avatarize list --database avatars.db --limit 10

6. **Show database statistics**:

   .. code-block:: bash

      avatarize stats --database avatars.db

### Database Operations

1. **Import from another database**:

   .. code-block:: bash

      avatarize db-import source.db target.db

2. **Export to another database**:

   .. code-block:: bash

      avatarize db-export source.db target.db

Common Use Cases
----------------

### Use Case 1: User Profile Avatars

.. code-block:: python

   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory

   # Create profile avatars
   profile_sizes = {
       'tiny': (32, 32),      # Chat list
       'small': (64, 64),     # Comments
       'medium': (128, 128),  # Profile preview
       'large': (256, 256)    # Full profile
   }

   creator = AvatarCreator(sizes=profile_sizes, output_format='JPEG')
   variants, source_hash = creator.create_variants("user_photo.jpg", "./profiles")

   # Store in database
   db = DatabaseAdapterFactory.create_adapter("users.db")
   # ... database operations

### Use Case 2: Batch Processing

.. code-block:: python

   import os
   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory
   from avatarize.importers.file_importer import FileImporter

   # Process multiple images
   db = DatabaseAdapterFactory.create_adapter("batch_avatars.db")
   creator = AvatarCreator()
   importer = FileImporter(creator, db)

   image_directory = "./user_images"
   for filename in os.listdir(image_directory):
       if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
           image_path = os.path.join(image_directory, filename)
           importer.import_file(image_path, skip_duplicates=True)

### Use Case 3: Web Application Integration

.. code-block:: python

   from flask import Flask, request, send_file
   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory
   import io

   app = Flask(__name__)
   db = DatabaseAdapterFactory.create_adapter("web_avatars.db")

   @app.route('/upload', methods=['POST'])
   def upload_avatar():
       file = request.files['avatar']
       if file:
           # Save uploaded file temporarily
           temp_path = f"/tmp/{file.filename}"
           file.save(temp_path)

           # Create avatar variants
           creator = AvatarCreator()
           variants, source_hash = creator.create_variants(temp_path)

           # Store in database (implementation depends on your database setup)
           # ...

           return {"message": "Avatar created successfully", "hash": source_hash}

   @app.route('/avatar/<avatar_id>/<size>')
   def get_avatar(avatar_id, size):
       # Retrieve avatar from database
       avatar_variant = db.get_avatar_variant(int(avatar_id), size)
       if avatar_variant:
           return send_file(
               io.BytesIO(avatar_variant.image_data),
               mimetype=f'image/{avatar_variant.format.lower()}'
           )
       return {"error": "Avatar not found"}, 404

Configuration Examples
----------------------

### Custom Avatar Sizes

.. code-block:: python

   custom_sizes = {
       'favicon': (16, 16),
       'thumbnail': (50, 50),
       'profile': (150, 150),
       'banner': (300, 100),
       'highres': (512, 512)
   }

   creator = AvatarCreator(sizes=custom_sizes)

### Different Image Formats

.. code-block:: python

   # JPEG for photos
   jpeg_creator = AvatarCreator(output_format='JPEG', quality=85)

   # PNG for graphics with transparency
   png_creator = AvatarCreator(output_format='PNG')

   # WebP for modern web
   webp_creator = AvatarCreator(output_format='WEBP', quality=80)

### Database Configuration

.. code-block:: python

   # SQLite (default)
   sqlite_db = DatabaseAdapterFactory.create_adapter("avatars.db")

   # PostgreSQL
   postgres_db = DatabaseAdapterFactory.create_adapter(
       "postgresql://user:password@localhost/avatarize"
   )

   # In-memory database (for testing)
   memory_db = DatabaseAdapterFactory.create_adapter(":memory:")

Next Steps
----------

- Explore the :doc:`cli_guide` for detailed CLI usage
- Check the :doc:`../api/index` for complete API documentation
- Review the :doc:`../guides/index` for optimization tips
- See :doc:`troubleshooting_guide` for common issues and solutions

Examples
--------

For more detailed examples, see the ``examples/`` directory in the project repository:

- ``examples/basic_usage.py`` - Basic functionality
- ``examples/database_integration.py`` - Database operations
- ``examples/performance_optimization.py`` - Performance tips

Need Help?
----------

- Check the project documentation
- Open an issue on GitHub
- Review the troubleshooting guide