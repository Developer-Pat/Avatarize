Batch Processing Examples
=========================

This guide demonstrates how to process large batches of images efficiently with Avatarize.

Basic Batch Processing
----------------------

Process multiple images in a directory:

.. code-block:: python

   from pathlib import Path
   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory
   from avatarize.utils import ProgressTracker

   def process_image_batch(image_dir, output_dir, sizes=[64, 128, 256]):
       creator = AvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       # Get all image files
       image_paths = list(Path(image_dir).glob("*.jpg")) + \
                    list(Path(image_dir).glob("*.png")) + \
                    list(Path(image_dir).glob("*.jpeg"))
       
       total_images = len(image_paths)
       tracker = ProgressTracker(total_images, "Processing images")
       
       processed_count = 0
       for image_path in image_paths:
           try:
               # Create avatar variants
               variants, source_hash = creator.create_variants(
                   str(image_path), 
                   output_dir,
                   sizes=sizes
               )
               
               # Store in database
               avatar_data = {
                   'source_hash': source_hash,
                   'variants': variants,
                   'original_path': str(image_path)
               }
               db.insert_avatar(avatar_data)
               
               processed_count += 1
               tracker.update(1)
               
           except Exception as e:
               print(f"Error processing {image_path}: {e}")
               tracker.update(1)  # Still count as processed
       
       tracker.complete()
       print(f"Successfully processed {processed_count}/{total_images} images")

Parallel Batch Processing
-------------------------

Use multiprocessing for faster batch processing:

.. code-block:: python

   import multiprocessing as mp
   from pathlib import Path

   def process_single_image(args):
       image_path, output_dir, sizes = args
       creator = AvatarCreator()
       
       try:
           variants, source_hash = creator.create_variants(
               str(image_path), output_dir, sizes=sizes
           )
           return {
               'success': True,
               'source_hash': source_hash,
               'variants': variants,
               'original_path': str(image_path)
           }
       except Exception as e:
           return {
               'success': False,
               'error': str(e),
               'original_path': str(image_path)
           }

   def parallel_batch_processing(image_dir, output_dir, sizes=[64, 128, 256], workers=4):
       image_paths = list(Path(image_dir).glob("*.*"))
       image_paths = [p for p in image_paths if p.suffix.lower() in ['.jpg', '.png', '.jpeg']]
       
       # Prepare arguments for each worker
       args = [(path, output_dir, sizes) for path in image_paths]
       
       print(f"Processing {len(image_paths)} images with {workers} workers...")
       
       with mp.Pool(workers) as pool:
           results = pool.map(process_single_image, args)
       
       # Store successful results in database
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       successful = [r for r in results if r['success']]
       failed = [r for r in results if not r['success']]
       
       for result in successful:
           avatar_data = {
               'source_hash': result['source_hash'],
               'variants': result['variants'],
               'original_path': result['original_path']
           }
           db.insert_avatar(avatar_data)
       
       print(f"Successfully processed {len(successful)} images")
       if failed:
           print(f"Failed to process {len(failed)} images")
           for fail in failed[:5]:  # Show first 5 failures
               print(f"  - {fail['original_path']}: {fail['error']}")

Incremental Batch Processing
----------------------------

Process batches incrementally with checkpointing:

.. code-block:: python

   import json
   import os
   from pathlib import Path

   def incremental_batch_processing(image_dir, output_dir, checkpoint_file="checkpoint.json"):
       creator = AvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       # Load checkpoint
       processed_files = set()
       if os.path.exists(checkpoint_file):
           with open(checkpoint_file, 'r') as f:
               checkpoint = json.load(f)
               processed_files = set(checkpoint.get('processed_files', []))
       
       # Get all image files
       image_paths = list(Path(image_dir).glob("*.*"))
       image_paths = [p for p in image_paths if p.suffix.lower() in ['.jpg', '.png', '.jpeg']]
       
       # Filter out already processed files
       remaining_files = [p for p in image_paths if str(p) not in processed_files]
       
       print(f"Found {len(remaining_files)} new files to process")
       
       for image_path in remaining_files:
           try:
               variants, source_hash = creator.create_variants(str(image_path), output_dir)
               
               avatar_data = {
                   'source_hash': source_hash,
                   'variants': variants,
                   'original_path': str(image_path)
               }
               db.insert_avatar(avatar_data)
               
               # Update checkpoint
               processed_files.add(str(image_path))
               with open(checkpoint_file, 'w') as f:
                   json.dump({'processed_files': list(processed_files)}, f)
               
               print(f"Processed: {image_path.name}")
               
           except Exception as e:
               print(f"Error processing {image_path}: {e}")

Memory-Efficient Batch Processing
---------------------------------

Process large batches with memory management:

.. code-block:: python

   import gc
   from pathlib import Path

   def memory_efficient_batch(image_dir, output_dir, batch_size=100):
       creator = AvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       image_paths = list(Path(image_dir).glob("*.*"))
       image_paths = [p for p in image_paths if p.suffix.lower() in ['.jpg', '.png', '.jpeg']]
       
       total_batches = (len(image_paths) + batch_size - 1) // batch_size
       
       for batch_num in range(total_batches):
           start_idx = batch_num * batch_size
           end_idx = min((batch_num + 1) * batch_size, len(image_paths))
           batch_files = image_paths[start_idx:end_idx]
           
           print(f"Processing batch {batch_num + 1}/{total_batches} ({len(batch_files)} files)")
           
           batch_results = []
           for image_path in batch_files:
               try:
                   variants, source_hash = creator.create_variants(str(image_path), output_dir)
                   batch_results.append({
                       'source_hash': source_hash,
                       'variants': variants,
                       'original_path': str(image_path)
                   })
               except Exception as e:
                   print(f"Error processing {image_path}: {e}")
           
           # Store batch in database
           for result in batch_results:
               db.insert_avatar(result)
           
           # Force garbage collection
           del batch_results
           gc.collect()
           
           print(f"Completed batch {batch_num + 1}")

Database Batch Operations
-------------------------

Use database batch operations for efficiency:

.. code-block:: python

   def database_batch_processing(image_dir, output_dir):
       creator = AvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       image_paths = list(Path(image_dir).glob("*.*"))
       image_paths = [p for p in image_paths if p.suffix.lower() in ['.jpg', '.png', '.jpeg']]
       
       # Process all images first
       avatar_data_list = []
       for image_path in image_paths:
           try:
               variants, source_hash = creator.create_variants(str(image_path), output_dir)
               avatar_data_list.append({
                   'source_hash': source_hash,
                   'variants': variants,
                   'original_path': str(image_path)
               })
           except Exception as e:
               print(f"Error processing {image_path}: {e}")
       
       # Insert all at once using batch operation
       if avatar_data_list:
           db.insert_avatars_batch(avatar_data_list)
           print(f"Inserted {len(avatar_data_list)} avatars in batch")

Error Recovery in Batch Processing
----------------------------------

Handle failures and resume processing:

.. code-block:: python

   def robust_batch_processing(image_dir, output_dir, error_log="errors.log"):
       creator = AvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       image_paths = list(Path(image_dir).glob("*.*"))
       image_paths = [p for p in image_paths if p.suffix.lower() in ['.jpg', '.png', '.jpeg']]
       
       successful = 0
       failed = 0
       
       with open(error_log, 'w') as error_file:
           for image_path in image_paths:
               # Skip if already in database
               if db.avatar_exists_by_path(str(image_path)):
                   print(f"Skipping (already processed): {image_path}")
                   continue
               
               try:
                   variants, source_hash = creator.create_variants(str(image_path), output_dir)
                   
                   avatar_data = {
                       'source_hash': source_hash,
                       'variants': variants,
                       'original_path': str(image_path)
                   }
                   db.insert_avatar(avatar_data)
                   
                   successful += 1
                   print(f"✓ {image_path.name}")
                   
               except Exception as e:
                   failed += 1
                   error_msg = f"Failed: {image_path} - {e}\n"
                   print(f"✗ {image_path.name}")
                   error_file.write(error_msg)
       
       print(f"Batch processing complete: {successful} successful, {failed} failed")
       if failed > 0:
           print(f"See {error_log} for error details")