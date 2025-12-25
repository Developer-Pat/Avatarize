CLI Guide
=========

This guide covers the command-line interface (CLI) for Avatarize.

Overview
--------

The Avatarize CLI provides a comprehensive set of commands for managing avatars from the command line. It supports all major operations including avatar creation, database management, import/export, and duplicate detection.

Basic Usage
-----------

### Command Structure

.. code-block:: bash

   avatarize <command> [options] [arguments]

### Getting Help

.. code-block:: bash

   # Show all available commands
   avatarize --help

   # Show help for specific command
   avatarize create --help
   avatarize import --help

Available Commands
------------------

### Core Commands

- **create** - Create avatar variants from source image
- **import** - Import images into avatar database
- **export** - Export avatars from database to files
- **detect-duplicates** - Detect duplicate images in directory
- **list** - List avatars in database
- **stats** - Show database statistics

### Database Integration Commands

- **db-import** - Import avatars from another database
- **db-export** - Export avatars to another database

Command Details
---------------

### create Command

Create avatar variants from a source image.

**Usage**:

.. code-block:: bash

   avatarize create SOURCE_IMAGE [OPTIONS]

**Options**:

- ``--output-dir, -o`` - Output directory (default: ``./output``)
- ``--format, -f`` - Output format: JPEG, PNG, WEBP (default: JPEG)
- ``--quality, -q`` - JPEG quality (1-100, default: 85)

**Examples**:

.. code-block:: bash

   # Basic usage
   avatarize create photo.jpg

   # Custom output directory and format
   avatarize create photo.jpg --output-dir ./avatars --format PNG

   # High quality JPEG
   avatarize create photo.jpg --quality 95

### import Command

Import images into avatar database.

**Usage**:

.. code-block:: bash

   avatarize import SOURCE [OPTIONS]

**Options**:

- ``--database, -d`` - Database connection string (default: ``avatars.db``)
- ``--skip-duplicates`` - Skip duplicate images
- ``--recursive, -r`` - Recursively scan directories

**Examples**:

.. code-block:: bash

   # Import single file
   avatarize import image.jpg --database avatars.db

   # Import directory
   avatarize import ./images --database avatars.db --recursive

   # Skip duplicates
   avatarize import ./images --skip-duplicates

### export Command

Export avatars from database to files.

**Usage**:

.. code-block:: bash

   avatarize export [OPTIONS]

**Options**:

- ``--database, -d`` - Database connection string (default: ``avatars.db``)
- ``--output-dir, -o`` - Output directory (default: ``./export``)
- ``--avatar-id`` - Export specific avatar by ID
- ``--size`` - Export specific size only

**Examples**:

.. code-block:: bash

   # Export all avatars
   avatarize export --database avatars.db --output-dir ./export

   # Export specific avatar
   avatarize export --avatar-id 123 --output-dir ./user_123

   # Export specific size
   avatarize export --size medium --output-dir ./medium_avatars

### detect-duplicates Command

Detect duplicate images in directory.

**Usage**:

.. code-block:: bash

   avatarize detect-duplicates DIRECTORY [OPTIONS]

**Options**:

- ``--method`` - Detection method: hash, perceptual (default: hash)
- ``--similarity`` - Similarity threshold for perceptual hashing (default: 0.95)

**Examples**:

.. code-block:: bash

   # Basic duplicate detection
   avatarize detect-duplicates ./images

   # Perceptual hashing with custom threshold
   avatarize detect-duplicates ./images --method perceptual --similarity 0.9

### list Command

List avatars in database.

**Usage**:

.. code-block:: bash

   avatarize list [OPTIONS]

**Options**:

- ``--database, -d`` - Database connection string (default: ``avatars.db``)
- ``--limit`` - Maximum number of avatars to list (default: 50)

**Examples**:

.. code-block:: bash

   # List all avatars
   avatarize list --database avatars.db

   # List with limit
   avatarize list --limit 10

### stats Command

Show database statistics.

**Usage**:

.. code-block:: bash

   avatarize stats [OPTIONS]

**Options**:

- ``--database, -d`` - Database connection string (default: ``avatars.db``)

**Examples**:

.. code-block:: bash

   avatarize stats --database avatars.db

### db-import Command

Import avatars from another database.

**Usage**:

.. code-block:: bash

   avatarize db-import SOURCE_DB TARGET_DB [OPTIONS]

**Options**:

- ``--batch-size`` - Batch size for import operations (default: 100)
- ``--avatar-ids`` - Specific avatar IDs to import

**Examples**:

.. code-block:: bash

   # Import all avatars
   avatarize db-import source.db target.db

   # Import specific avatars
   avatarize db-import source.db target.db --avatar-ids 1 2 3

   # Custom batch size
   avatarize db-import source.db target.db --batch-size 50

### db-export Command

Export avatars to another database.

**Usage**:

.. code-block:: bash

   avatarize db-export SOURCE_DB TARGET_DB [OPTIONS]

**Options**:

- ``--batch-size`` - Batch size for export operations (default: 100)
- ``--avatar-ids`` - Specific avatar IDs to export
- ``--size`` - Export specific size only

**Examples**:

.. code-block:: bash

   # Export all avatars
   avatarize db-export source.db target.db

   # Export specific avatars
   avatarize db-export source.db target.db --avatar-ids 1 2 3

   # Export specific size
   avatarize db-export source.db target.db --size medium

Database Connection Examples
----------------------------

### SQLite Databases

.. code-block:: bash

   # File-based database
   avatarize list --database avatars.db

   # In-memory database
   avatarize list --database :memory:

   # Custom path
   avatarize list --database /path/to/avatars.db

### PostgreSQL Databases

.. code-block:: bash

   # Basic connection
   avatarize list --database postgresql://user:pass@localhost/avatarize

   # With port
   avatarize list --database postgresql://user@localhost:5432/avatarize

   # With SSL
   avatarize list --database postgresql://user:pass@localhost/avatarize?sslmode=require

Workflow Examples
-----------------

### Complete Avatar Management Workflow

1. **Create avatars from source images**:

   .. code-block:: bash

      avatarize create user_photo.jpg --output-dir ./avatars --format JPEG --quality 90

2. **Import into database**:

   .. code-block:: bash

      avatarize import ./avatars --database production.db --skip-duplicates

3. **Verify import**:

   .. code-block:: bash

      avatarize list --database production.db --limit 5
      avatarize stats --database production.db

4. **Export for web use**:

   .. code-block:: bash

      avatarize export --database production.db --output-dir ./web_avatars --size medium

### Database Migration Workflow

1. **Export from old database**:

   .. code-block:: bash

      avatarize db-export old.db new.db --batch-size 50

2. **Verify migration**:

   .. code-block:: bash

      avatarize stats --database old.db
      avatarize stats --database new.db

3. **Clean up old database** (optional):

   .. code-block:: bash

      rm old.db

### Batch Processing Workflow

1. **Process multiple images**:

   .. code-block:: bash

      # Create variants for multiple images
      for file in ./images/*.jpg; do
        avatarize create "$file" --output-dir ./processed
      done

2. **Import in batch**:

   .. code-block:: bash

      avatarize import ./processed --database batch.db --recursive

3. **Check for duplicates**:

   .. code-block:: bash

      avatarize detect-duplicates ./processed --method perceptual

Advanced Usage
--------------

### Environment Variables

You can use environment variables for common options:

.. code-block:: bash

   export AVATARIZE_DATABASE="postgresql://user:pass@localhost/avatarize"
   export AVATARIZE_OUTPUT_DIR="./output"

   # These will be used as defaults
   avatarize create image.jpg
   avatarize list

### Scripting Examples

**Bash script for batch processing**:

.. code-block:: bash

   #!/bin/bash
   DATABASE="avatars.db"
   INPUT_DIR="./input"
   OUTPUT_DIR="./output"

   # Process all images in input directory
   for image in "$INPUT_DIR"/*.{jpg,jpeg,png}; do
     if [ -f "$image" ]; then
       echo "Processing: $image"
       avatarize create "$image" --output-dir "$OUTPUT_DIR" --database "$DATABASE"
     fi
   done

   # Import processed avatars
   avatarize import "$OUTPUT_DIR" --database "$DATABASE" --recursive

**Python script with subprocess**:

.. code-block:: python

   import subprocess
   import os

   def process_avatars_batch(image_directory, database_path):
       for filename in os.listdir(image_directory):
           if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
               image_path = os.path.join(image_directory, filename)
               result = subprocess.run([
                   'avatarize', 'create', image_path,
                   '--database', database_path,
                   '--output-dir', './processed'
               ], capture_output=True, text=True)
               
               if result.returncode == 0:
                   print(f"✓ Processed: {filename}")
               else:
                   print(f"✗ Failed: {filename} - {result.stderr}")

Troubleshooting
---------------

### Common Issues

**Command not found**: Ensure Avatarize is installed and in PATH

**Database connection errors**: Verify connection string and database permissions

**Image processing errors**: Check image file format and permissions

**Memory issues**: Use smaller batch sizes for large datasets

### Debug Mode

For detailed debugging information:

.. code-block:: bash

   # Set debug environment variable
   export AVATARIZE_DEBUG=1
   avatarize create image.jpg

Next Steps
----------

- Check the :doc:`quick_start` guide for basic usage
- Review the :doc:`../api/index` for programmatic usage
- See the :doc:`../guides/index` for optimization tips
- Explore the examples in the ``examples/`` directory