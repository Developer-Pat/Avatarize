Examples and Tutorials
======================

This section contains practical examples and tutorials for using Avatarize.

Basic Usage
-----------

.. toctree::
   :maxdepth: 2

   cli_usage.rst

Advanced Usage
--------------

.. toctree::
   :maxdepth: 2

   migration_examples.rst
   async_operations.rst

Integration Examples
--------------------

.. toctree::
   :maxdepth: 2

   web_integration
   batch_processing
   custom_sizes

Quick Start
-----------

Here's a quick example to get you started:

.. code-block:: python

   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory

   # Create avatar variants
   creator = AvatarCreator()
   variants, source_hash = creator.create_variants("source.jpg", "./output")

   # Store in database
   db = DatabaseAdapterFactory.create_adapter("avatars.db")
   # ... database operations

For more detailed examples, see the individual tutorial pages.