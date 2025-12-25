Core Module
===========

The core module contains the main avatar creation logic and classes.

AvatarCreator
-------------

.. autoclass:: avatarize.core.creator.AvatarCreator
   :members:
   :undoc-members:
   :show-inheritance:
   :member-order: bysource

   .. automethod:: __init__
   .. automethod:: create_variants
   .. automethod:: get_available_sizes
   .. automethod:: get_size_dimensions

AsyncAvatarCreator
------------------

.. autoclass:: avatarize.core.async_creator.AsyncAvatarCreator
   :members:
   :undoc-members:
   :show-inheritance:
   :member-order: bysource

   .. automethod:: __init__
   .. automethod:: create_variants_async
   .. automethod:: create_variants_batch_async

Image Processor
---------------

.. autoclass:: avatarize.core.processor.ImageProcessor
   :members:
   :undoc-members:
   :show-inheritance:

Variant Management
-----------------

.. automodule:: avatarize.core.variants
   :members:
   :undoc-members:
   :show-inheritance: