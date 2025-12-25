CLI Module
==========

The CLI module provides the command-line interface for Avatarize.

Command-Line Interface
----------------------

.. automodule:: avatarize.cli.commands
   :members:
   :undoc-members:
   :show-inheritance:
   :member-order: bysource

Available Commands
------------------

The Avatarize CLI provides the following commands:

- **create** - Create avatar variants from source image
- **import** - Import images into avatar database
- **export** - Export avatars from database to files
- **detect-duplicates** - Detect duplicate images in directory
- **list** - List avatars in database
- **stats** - Show database statistics
- **db-import** - Import avatars from another database
- **db-export** - Export avatars to another database

Usage Examples
--------------

.. code-block:: bash

   # Create avatar variants
   avatarize create image.jpg --output-dir ./avatars

   # Import images into database
   avatarize import ./images --database avatars.db

   # Export avatars from database
   avatarize export --database avatars.db --output-dir ./export

   # Detect duplicates
   avatarize detect-duplicates ./images --method perceptual

   # List avatars
   avatarize list --database avatars.db --limit 10

   # Show statistics
   avatarize stats --database avatars.db

   # Database import/export
   avatarize db-import source.db target.db
   avatarize db-export source.db target.db