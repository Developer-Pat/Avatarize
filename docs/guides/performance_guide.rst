Performance Guide
=================

This guide covers performance optimization techniques for Avatarize.

Memory Optimization
-------------------

Optimize memory usage for large datasets:

.. code-block:: python

   from avatarize.core import AvatarCreator
   from avatarize.utils import MemoryMonitor

   def memory_efficient_processing(source_image, output_dir):
       monitor = MemoryMonitor()
       
       creator = AvatarCreator()
       
       # Process with memory monitoring
       with monitor.track():
           variants, source_hash = creator.create_variants(
               source_image, 
               output_dir,
               sizes=[64, 128, 256]
           )
       
       print(f"Memory usage: {monitor.peak_memory_mb} MB")
       return variants, source_hash

   # Force garbage collection
   import gc
   gc.collect()

Batch Processing Optimization
-----------------------------

Optimize batch operations:

.. code-block:: python

   from pathlib import Path
   import multiprocessing as mp

   def optimized_batch_processing(image_dir, output_dir, batch_size=50):
       creator = AvatarCreator()
       
       image_paths = list(Path(image_dir).glob("*.jpg"))
       total_images = len(image_paths)
       
       # Process in optimized batches
       for i in range(0, total_images, batch_size):
           batch = image_paths[i:i + batch_size]
           
           # Process batch
           for image_path in batch:
               creator.create_variants(str(image_path), output_dir)
           
           # Clear memory between batches
           gc.collect()
           
           print(f"Processed batch {i//batch_size + 1}/{(total_images + batch_size - 1)//batch_size}")

Database Performance
--------------------

Optimize database operations:

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory

   def optimized_database_operations():
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       # Use transactions for batch inserts
       db.begin_transaction()
       try:
           for avatar in large_avatar_list:
               db.insert_avatar(avatar)
           db.commit_transaction()
       except Exception as e:
           db.rollback_transaction()
           raise e
       
       # Use batch operations
       db.insert_avatars_batch(large_avatar_list)
       
       # Create indexes for frequent queries
       db.create_index("source_hash")
       db.create_index("created_at")

Image Processing Optimization
-----------------------------

Optimize image processing:

.. code-block:: python

   def optimized_image_processing(source_image, output_dir):
       creator = AvatarCreator()
       
       # Use optimized settings
       variants, source_hash = creator.create_variants(
           source_image,
           output_dir,
           sizes=[64, 128, 256],
           optimize=True,           # Enable optimization
           progressive=True,        # Progressive JPEG
           quality=85,             # Balanced quality/size
           subsampling=0           # No chroma subsampling
       )
       
       return variants, source_hash

Parallel Processing
-------------------

Use parallel processing for better performance:

.. code-block:: python

   import concurrent.futures

   def parallel_avatar_creation(image_paths, output_dir, max_workers=4):
       creator = AvatarCreator()
       
       def process_single(image_path):
           return creator.create_variants(str(image_path), output_dir)
       
       with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
           futures = {
               executor.submit(process_single, path): path 
               for path in image_paths
           }
           
           results = []
           for future in concurrent.futures.as_completed(futures):
               try:
                   result = future.result()
                   results.append(result)
               except Exception as e:
                   print(f"Error processing {futures[future]}: {e}")
       
       return results

Caching Strategies
------------------

Implement caching for better performance:

.. code-block:: python

   import hashlib
   import os
   from functools import lru_cache

   class CachedAvatarCreator:
       def __init__(self, cache_dir="./cache"):
           self.creator = AvatarCreator()
           self.cache_dir = cache_dir
           os.makedirs(cache_dir, exist_ok=True)
       
       @lru_cache(maxsize=1000)
       def get_image_hash(self, image_path):
           with open(image_path, 'rb') as f:
               return hashlib.md5(f.read()).hexdigest()
       
       def create_cached_variants(self, source_image, output_dir, sizes=[64, 128, 256]):
           image_hash = self.get_image_hash(source_image)
           cache_file = os.path.join(self.cache_dir, f"{image_hash}.json")
           
           # Check cache
           if os.path.exists(cache_file):
               with open(cache_file, 'r') as f:
                   import json
                   cached_data = json.load(f)
                   return cached_data['variants'], cached_data['source_hash']
           
           # Create new variants
           variants, source_hash = self.creator.create_variants(
               source_image, output_dir, sizes=sizes
           )
           
           # Update cache
           cache_data = {
               'variants': variants,
               'source_hash': source_hash
           }
           with open(cache_file, 'w') as f:
               json.dump(cache_data, f)
           
           return variants, source_hash

File System Optimization
------------------------

Optimize file system operations:

.. code-block:: python

   import shutil
   from pathlib import Path

   def optimized_file_operations(output_dir):
       # Use efficient file copying
       output_path = Path(output_dir)
       output_path.mkdir(parents=True, exist_ok=True)
       
       # Use shutil for large files
       shutil.copy2("source.jpg", output_path / "avatar.jpg")
       
       # Use pathlib for path operations
       avatar_files = list(output_path.glob("*.jpg"))
       
       # Batch file operations
       for file in avatar_files:
           # Process file
           pass

Network Optimization
--------------------

Optimize network operations for remote databases:

.. code-block:: python

   def optimized_network_operations():
       # Use connection pooling
       db_config = {
           'pool_size': 10,
           'max_overflow': 20,
           'pool_recycle': 3600
       }
       
       db = DatabaseAdapterFactory.create_adapter(
           "postgresql://user:pass@remote-host/avatars",
           pool_config=db_config
       )
       
       # Use compression for large data transfers
       db.enable_compression()
       
       # Batch network requests
       avatars = db.get_avatars_batch(offset=0, limit=1000)

Monitoring and Profiling
------------------------

Monitor and profile performance:

.. code-block:: python

   import time
   import cProfile
   import pstats

   def profile_avatar_creation(source_image, output_dir):
       creator = AvatarCreator()
       
       # Time execution
       start_time = time.time()
       
       variants, source_hash = creator.create_variants(source_image, output_dir)
       
       end_time = time.time()
       execution_time = end_time - start_time
       print(f"Execution time: {execution_time:.2f} seconds")
       
       return variants, source_hash

   def detailed_profiling():
       profiler = cProfile.Profile()
       profiler.enable()
       
       # Run your code
       profile_avatar_creation("source.jpg", "./output")
       
       profiler.disable()
       stats = pstats.Stats(profiler)
       stats.sort_stats('cumulative')
       stats.print_stats(10)  # Top 10 functions

Resource Management
-------------------

Manage system resources effectively:

.. code-block:: python

   import psutil
   import resource

   def monitor_system_resources():
       # Monitor CPU usage
       cpu_percent = psutil.cpu_percent(interval=1)
       print(f"CPU usage: {cpu_percent}%")
       
       # Monitor memory usage
       memory = psutil.virtual_memory()
       print(f"Memory usage: {memory.percent}%")
       
       # Set memory limits (Unix-like systems)
       # resource.setrlimit(resource.RLIMIT_AS, (1024 * 1024 * 1024, 1024 * 1024 * 1024))

Performance Testing
-------------------

Test performance with different configurations:

.. code-block:: python

   def performance_test():
       test_cases = [
           {'sizes': [64], 'quality': 75},
           {'sizes': [64, 128], 'quality': 85},
           {'sizes': [64, 128, 256], 'quality': 95}
       ]
       
       for config in test_cases:
           start_time = time.time()
           
           creator = AvatarCreator()
           variants, source_hash = creator.create_variants(
               "test.jpg", "./test_output", **config
           )
           
           end_time = time.time()
           execution_time = end_time - start_time
           
           print(f"Config {config}: {execution_time:.2f}s, {len(variants)} variants")

Best Practices
--------------

Follow these best practices for optimal performance:

1. **Use appropriate batch sizes**: 50-100 images per batch
2. **Enable database indexes**: For frequent query fields
3. **Use connection pooling**: For database connections
4. **Implement caching**: For repeated operations
5. **Monitor memory usage**: Especially for large datasets
6. **Use appropriate image quality**: Balance quality and performance
7. **Profile regularly**: Identify bottlenecks
8. **Use async operations**: For I/O-bound tasks
9. **Optimize file system access**: Batch file operations
10. **Set resource limits**: Prevent system overload