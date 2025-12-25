"""
Performance Optimization Examples for Avatarize

This module demonstrates performance optimization techniques for
handling large datasets and improving processing efficiency.
"""

import time
import psutil
import os
from pathlib import Path
from avatarize.core import AvatarCreator
from avatarize.core.async_creator import AsyncAvatarCreator, create_avatar_variants_async
from avatarize.database import DatabaseAdapterFactory
from avatarize.importers.file_importer import FileImporter
from avatarize.utils.progress_tracker import ProgressTracker, AsyncProgressTracker


def monitor_memory_usage():
    """Monitor current memory usage."""
    process = psutil.Process()
    memory_info = process.memory_info()
    return memory_info.rss / 1024 / 1024  # Return MB


def example_batch_processing():
    """
    Example: Batch processing for multiple images.
    
    Demonstrates efficient batch processing to reduce overhead.
    """
    print("=== Example: Batch Processing Optimization ===")
    
    start_time = time.time()
    initial_memory = monitor_memory_usage()
    
    # Create database for batch operations
    db_path = "batch_performance.db"
    db = DatabaseAdapterFactory.create_adapter(db_path)
    db.connect()
    db.ensure_tables()
    
    creator = AvatarCreator()
    importer = FileImporter(creator, db)
    
    # Simulate processing multiple images (in real usage, provide actual image paths)
    # This demonstrates the batch processing concept
    
    try:
        # Example: Process images in batches
        batch_size = 10
        total_images = 50  # Simulate 50 images
        
        print(f"Processing {total_images} images in batches of {batch_size}")
        
        for batch_start in range(0, total_images, batch_size):
            batch_end = min(batch_start + batch_size, total_images)
            print(f"Processing batch {batch_start//batch_size + 1}: images {batch_start}-{batch_end}")
            
            # In real usage, you would process actual images here
            # For demonstration, we'll simulate processing time
            time.sleep(0.1)  # Simulate processing time
        
        end_time = time.time()
        final_memory = monitor_memory_usage()
        
        print(f"Batch processing completed in {end_time - start_time:.2f} seconds")
        print(f"Memory usage: {initial_memory:.1f}MB -> {final_memory:.1f}MB")
        print(f"Memory increase: {final_memory - initial_memory:.1f}MB")
        
    except Exception as e:
        print(f"Error during batch processing: {e}")
    
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)


def example_async_processing():
    """
    Example: Asynchronous processing for improved performance.
    
    Demonstrates using async operations for non-blocking processing.
    """
    print("\n=== Example: Asynchronous Processing ===")
    
    import asyncio
    
    async def process_single_image_async(image_path, output_dir):
        """Process a single image asynchronously."""
        async with AsyncAvatarCreator() as creator:
            variants, source_hash = await creator.create_variants_async(
                image_path, output_dir
            )
            return len(variants)
    
    async def process_multiple_images_async():
        """Process multiple images concurrently."""
        # Simulate multiple image processing
        tasks = []
        
        # In real usage, you would have actual image paths
        # For demonstration, we'll create some simulated tasks
        for i in range(5):
            # Simulate different image processing tasks
            task = asyncio.create_task(
                process_single_image_async(f"image_{i}.jpg", f"./async_output_{i}")
            )
            tasks.append(task)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        successful = sum(1 for r in results if not isinstance(r, Exception))
        print(f"Successfully processed {successful} out of {len(tasks)} images")
        
        return results
    
    try:
        start_time = time.time()
        initial_memory = monitor_memory_usage()
        
        # Run async processing
        results = asyncio.run(process_multiple_images_async())
        
        end_time = time.time()
        final_memory = monitor_memory_usage()
        
        print(f"Async processing completed in {end_time - start_time:.2f} seconds")
        print(f"Memory usage: {initial_memory:.1f}MB -> {final_memory:.1f}MB")
        
    except Exception as e:
        print(f"Error during async processing: {e}")


def example_memory_efficient_processing():
    """
    Example: Memory-efficient image processing.
    
    Demonstrates techniques to reduce memory usage during processing.
    """
    print("\n=== Example: Memory-Efficient Processing ===")
    
    start_time = time.time()
    initial_memory = monitor_memory_usage()
    
    try:
        # Use smaller batch sizes for memory-constrained environments
        small_batch_size = 5
        
        # Process images with explicit garbage collection
        import gc
        
        db_path = "memory_efficient.db"
        db = DatabaseAdapterFactory.create_adapter(db_path)
        db.connect()
        db.ensure_tables()
        
        creator = AvatarCreator()
        importer = FileImporter(creator, db)
        
        # Simulate memory-efficient processing
        total_processed = 0
        max_images = 20
        
        for i in range(0, max_images, small_batch_size):
            batch_size = min(small_batch_size, max_images - i)
            
            print(f"Processing batch of {batch_size} images...")
            
            # Process batch
            # In real usage: importer.import_files(image_paths)
            
            # Force garbage collection after each batch
            gc.collect()
            
            total_processed += batch_size
            
            current_memory = monitor_memory_usage()
            print(f"  Processed: {total_processed}, Memory: {current_memory:.1f}MB")
        
        end_time = time.time()
        final_memory = monitor_memory_usage()
        
        print(f"Memory-efficient processing completed in {end_time - start_time:.2f} seconds")
        print(f"Memory usage: {initial_memory:.1f}MB -> {final_memory:.1f}MB")
        print(f"Total memory increase: {final_memory - initial_memory:.1f}MB")
        
    except Exception as e:
        print(f"Error during memory-efficient processing: {e}")
    
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)


def example_progress_tracking_with_performance():
    """
    Example: Progress tracking with performance monitoring.
    
    Demonstrates combining progress tracking with performance metrics.
    """
    print("\n=== Example: Progress Tracking with Performance ===")
    
    def performance_callback(update):
        """Callback function that includes performance metrics."""
        current_memory = monitor_memory_usage()
        print(f"Progress: {update.current}/{update.total} "
              f"({update.percentage:.1f}%) - Memory: {current_memory:.1f}MB")
    
    # Simulate a long-running process with progress tracking
    total_steps = 10
    
    with ProgressTracker(total=total_steps, 
                        description="Processing with performance monitoring",
                        callback=performance_callback) as tracker:
        
        for i in range(total_steps):
            # Simulate processing work
            time.sleep(0.2)
            
            # Update progress
            tracker.update()
    
    print("Progress tracking with performance monitoring completed")


def example_optimization_recommendations():
    """
    Example: Performance optimization recommendations.
    
    Provides recommendations for optimizing Avatarize performance.
    """
    print("\n=== Example: Performance Optimization Recommendations ===")
    
    recommendations = [
        "Use batch processing for large datasets",
        "Enable async operations for I/O-bound tasks",
        "Use appropriate batch sizes (10-50 images per batch)",
        "Monitor memory usage and adjust batch sizes accordingly",
        "Use progress tracking for long-running operations",
        "Consider database connection pooling for high-throughput applications",
        "Use appropriate image formats (WebP for web, JPEG for storage)",
        "Implement caching for frequently accessed avatars",
        "Use database indexes for frequently queried fields",
        "Consider using PostgreSQL for production workloads with high concurrency"
    ]
    
    print("Performance Optimization Recommendations:")
    for i, recommendation in enumerate(recommendations, 1):
        print(f"  {i}. {recommendation}")


if __name__ == "__main__":
    # Run performance optimization examples
    example_batch_processing()
    example_async_processing()
    example_memory_efficient_processing()
    example_progress_tracking_with_performance()
    example_optimization_recommendations()
    
    print("\n=== Performance Optimization Examples Completed ===")
    print("These examples demonstrate various optimization techniques for handling large datasets.")