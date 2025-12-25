Database Module
===============

The database module provides database-agnostic operations for storing and managing avatars.

Database Adapter Interface
--------------------------

.. autoclass:: avatarize.database.base.DatabaseAdapter
   :members:
   :undoc-members:
   :show-inheritance:
   :member-order: bysource

   .. automethod:: __init__
   .. automethod:: connect
   .. automethod:: disconnect
   .. automethod:: ensure_tables
   .. automethod:: save_avatar
   .. automethod:: get_avatar
   .. automethod:: get_avatar_variant
   .. automethod:: find_avatar_by_hash
   .. automethod:: delete_avatar
   .. automethod:: list_avatars
   .. automethod:: get_database_stats
   .. automethod:: batch_save_avatars
   .. automethod:: batch_delete_avatars

Database Adapter Factory
------------------------

.. autoclass:: avatarize.database.base.DatabaseAdapterFactory
   :members:
   :undoc-members:
   :show-inheritance:
   :member-order: bysource

   .. automethod:: create_adapter
   .. automethod:: create_adapter_by_type

SQLite Adapter
--------------

.. autoclass:: avatarize.database.sqlite_adapter.SQLiteAdapter
   :members:
   :undoc-members:
   :show-inheritance:
   :member-order: bysource

PostgreSQL Adapter
------------------

.. autoclass:: avatarize.database.postgres_adapter.PostgreSQLAdapter
   :members:
   :undoc-members:
   :show-inheritance:
   :member-order: bysource

Database Models
---------------

.. automodule:: avatarize.database.models
   :members:
   :undoc-members:
   :show-inheritance:

Database Operations
-------------------

.. automodule:: avatarize.database.operations
   :members:
   :undoc-members:
   :show-inheritance: