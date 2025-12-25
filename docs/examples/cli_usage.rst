CLI Usage Examples
==================

This guide demonstrates how to use Avatarize from the command line.

Basic Commands
--------------

Create avatar variants from a source image:

.. code-block:: bash

   avatarize create source.jpg --output ./output

Create variants with specific sizes:

.. code-block:: bash

   avatarize create source.jpg --sizes 64,128,256 --output ./output

Database Operations
-------------------

Import images from a directory to database:

.. code-block:: bash

   avatarize import ./images --database avatars.db

Export avatars from database to files:

.. code-block:: bash

   avatarize export --database avatars.db --output ./exported

Batch Processing
----------------

Process multiple source images:

.. code-block:: bash

   avatarize batch ./sources --output ./batch_output

Advanced Options
----------------

Use custom configuration:

.. code-block:: bash

   avatarize create source.jpg --config config.json --output ./output

For a complete list of CLI options, see the :doc:`CLI Guide </guides/cli_guide>`.