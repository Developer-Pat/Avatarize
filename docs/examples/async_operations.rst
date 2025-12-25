Async Operations
================

This guide demonstrates how to use Avatarize with asynchronous operations for better performance.

Async Avatar Creation
---------------------

Create avatars asynchronously:

.. code-block:: python

   import asyncio
   from avatarize.core import AsyncAvatarCreator
   from avatarize.database import DatabaseAdapterFactory

   async def create_avatars_async():
       creator = AsyncAvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       # Create variants for multiple sources
       sources = ["source1.jpg", "source2.jpg", "source3.jpg"]
       
       tasks = []
       for source in sources:
           task = creator.create_variants(source, "./output")
           tasks.append(task)
       
       # Wait for all creations to complete
       results = await asyncio.gather(*tasks)
       
       # Store results in database
       for variants, source_hash in results:
           for variant in variants:
               await db.insert_avatar_async(variant)
       
       print(f"Created {len(results)} avatar sets")

   # Run the async function
   asyncio.run(create_avatars_async())

Batch Processing with Async
---------------------------

Process large batches asynchronously:

.. code-block:: python

   import aiofiles
   from pathlib import Path

   async def process_image_batch_async(image_dir, output_dir):
       creator = AsyncAvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       image_paths = list(Path(image_dir).glob("*.jpg"))
       
       semaphore = asyncio.Semaphore(10)  # Limit concurrent operations
       
       async def process_single_image(image_path):
           async with semaphore:
               try:
                   variants, source_hash = await creator.create_variants(
                       str(image_path), output_dir
                   )
                   
                   # Store in database
                   for variant in variants:
                       await db.insert_avatar_async(variant)
                   
                   return len(variants)
                   
               except Exception as e:
                   print(f"Error processing {image_path}: {e}")
                   return 0
       
       tasks = [process_single_image(path) for path in image_paths]
       results = await asyncio.gather(*tasks)
       
       total_variants = sum(results)
       print(f"Created {total_variants} variants from {len(image_paths)} images")

Async Database Operations
-------------------------

Perform database operations asynchronously:

.. code-block:: python

   async def async_database_operations():
       db = DatabaseAdapterFactory.create_adapter("postgresql://user:pass@localhost/avatars")
       
       # Query avatars asynchronously
       avatars = await db.get_avatars_async(limit=100)
       
       # Update avatars in batch
       update_tasks = []
       for avatar in avatars:
           if avatar["size"] < 128:
               task = db.update_avatar_async(avatar["hash"], {"size": 128})
               update_tasks.append(task)
       
       await asyncio.gather(*update_tasks)
       
       # Export avatars asynchronously
       export_data = await db.export_avatars_async()
       print(f"Exported {len(export_data)} avatars")

Error Handling in Async Operations
----------------------------------

Handle errors in asynchronous workflows:

.. code-block:: python

   async def robust_async_processing():
       creator = AsyncAvatarCreator()
       
       sources = ["good1.jpg", "bad2.jpg", "good3.jpg"]  # One will fail
       
       async def safe_create(source):
           try:
               return await creator.create_variants(source, "./output")
           except Exception as e:
               print(f"Failed to process {source}: {e}")
               return None
       
       tasks = [safe_create(source) for source in sources]
       results = await asyncio.gather(*tasks, return_exceptions=True)
       
       successful = [r for r in results if r is not None and not isinstance(r, Exception)]
       print(f"Successfully processed {len(successful)} of {len(sources)} sources")

Performance Comparison
----------------------

Compare synchronous vs asynchronous performance:

.. code-block:: python

   import time

   async def benchmark_async():
       creator = AsyncAvatarCreator()
       sources = [f"source{i}.jpg" for i in range(50)]
       
       start_time = time.time()
       
       tasks = [creator.create_variants(source, "./output") for source in sources]
       await asyncio.gather(*tasks)
       
       async_time = time.time() - start_time
       print(f"Async processing time: {async_time:.2f}s")
       return async_time

   def benchmark_sync():
       from avatarize.core import AvatarCreator
       creator = AvatarCreator()
       sources = [f"source{i}.jpg" for i in range(50)]
       
       start_time = time.time()
       
       for source in sources:
           creator.create_variants(source, "./output")
       
       sync_time = time.time() - start_time
       print(f"Sync processing time: {sync_time:.2f}s")
       return sync_time

   # Run benchmarks
   async_time = asyncio.run(benchmark_async())
   sync_time = benchmark_sync()
   
   improvement = (sync_time - async_time) / sync_time * 100
   print(f"Async is {improvement:.1f}% faster")