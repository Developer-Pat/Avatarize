Troubleshooting Guide
=====================

This guide helps you resolve common issues when using Avatarize.

Installation Issues
-------------------

### Pillow Installation Fails

**Problem**: Error during Pillow installation about missing libraries.

**Solution**: Install system dependencies first.

**Linux (Ubuntu/Debian)**:

.. code-block:: bash

   sudo apt update
   sudo apt install python3-dev python3-pip libjpeg-dev zlib1g-dev

**macOS**:

.. code-block:: bash

   brew install jpeg zlib

**Windows**: Use pre-compiled wheels or install from conda-forge.

### PostgreSQL Adapter Not Available

**Problem**: Error about missing PostgreSQL adapter.

**Solution**: Install psycopg:

.. code-block:: bash

   pip install psycopg[binary]
   # or
   uv add psycopg[binary]

### Permission Errors

**Problem**: Permission denied errors during installation.

**Solution**: Use virtual environment:

.. code-block:: bash

   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   # venv\Scripts\activate  # Windows
   pip install avatarize

Image Processing Issues
-----------------------

### Invalid Image Format

**Problem**: "Invalid image file" error.

**Solution**: Check supported formats and image integrity.

.. code-block:: python

   from PIL import Image
   
   # Test if image is valid
   try:
       with Image.open("problematic.jpg") as img:
           img.verify()
       print("Image is valid")
   except Exception as e:
       print(f"Invalid image: {e}")

**Supported Formats**:
- JPEG (.jpg, .jpeg)
- PNG (.png) 
- WebP (.webp)

### Memory Issues with Large Images

**Problem**: Memory errors when processing large images.

**Solution**: Use smaller batch sizes and monitor memory.

.. code-block:: python

   from avatarize.core import AvatarCreator
   import psutil
   
   def monitor_memory():
       process = psutil.Process()
       return process.memory_info().rss / 1024 / 1024  # MB
   
   # Process in smaller batches
   creator = AvatarCreator()
   images = ["large1.jpg", "large2.jpg", "large3.jpg"]
   
   initial_memory = monitor_memory()
   for i in range(0, len(images), 2):  # Process 2 at a time
       batch = images[i:i+2]
       for image in batch:
           creator.create_variants(image, "./output")
       print(f"Memory usage: {monitor_memory():.1f}MB")

Database Issues
---------------

### SQLite Database Locked

**Problem**: Database is locked error.

**Solution**: Ensure proper connection management.

.. code-block:: python

   from avatarize.database import DatabaseAdapterFactory
   
   # Always use context managers or explicit disconnect
   db = DatabaseAdapterFactory.create_adapter("avatars.db")
   try:
       db.connect()
       # Perform operations
       db.ensure_tables()
   finally:
       db.disconnect()

### PostgreSQL Connection Issues

**Problem**: Cannot connect to PostgreSQL database.

**Solution**: Verify connection string and database permissions.

**Check Connection String**:

.. code-block:: python

   # Correct format
   connection_string = "postgresql://username:password@localhost:5432/database_name"
   
   # Test connection
   import psycopg2
   try:
       conn = psycopg2.connect(connection_string)
       print("Connection successful")
       conn.close()
   except Exception as e:
       print(f"Connection failed: {e}")

**Common Issues**:
- Incorrect username/password
- Database doesn't exist
- Network connectivity problems
- Firewall blocking port 5432

### Database Migration Failures

**Problem**: Database migration fails or times out.

**Solution**: Use smaller batch sizes and progress tracking.

.. code-block:: bash

   # Use smaller batch size
   avatarize db-import source.db target.db --batch-size 50
   
   # Check progress with verbose output
   avatarize db-import source.db target.db --batch-size 50 -v

CLI Issues
----------

### Command Not Found

**Problem**: "avatarize: command not found"

**Solution**: Ensure Avatarize is installed and in PATH.

.. code-block:: bash

   # Check installation
   python -c "import avatarize; print('Installed')"
   
   # Use Python module syntax
   python -m avatarize --help

### Permission Denied

**Problem**: Permission errors when accessing files or directories.

**Solution**: Check file permissions and use appropriate paths.

.. code-block:: bash

   # Check permissions
   ls -la image.jpg
   
   # Use absolute paths if needed
   avatarize create /full/path/to/image.jpg --output-dir /full/path/to/output

Performance Issues
------------------

### Slow Processing

**Problem**: Avatar creation is slow.

**Solution**: Use async operations and optimize settings.

.. code-block:: python

   from avatarize.core.async_creator import AsyncAvatarCreator
   import asyncio
   
   async def process_fast():
       async with AsyncAvatarCreator() as creator:
           # Process multiple images concurrently
           results = await creator.create_variants_batch_async([
               "img1.jpg", "img2.jpg", "img3.jpg"
           ])
           return results
   
   # Run async processing
   asyncio.run(process_fast())

### High Memory Usage

**Problem**: Memory usage spikes during batch processing.

**Solution**: Process in smaller batches and use garbage collection.

.. code-block:: python

   import gc
   from avatarize.core import AvatarCreator
   
   creator = AvatarCreator()
   images = ["img1.jpg", "img2.jpg", ...]  # Large list
   
   # Process in batches with garbage collection
   batch_size = 5
   for i in range(0, len(images), batch_size):
       batch = images[i:i+batch_size]
       for image in batch:
           creator.create_variants(image, "./output")
       gc.collect()  # Free memory

Debugging
---------

### Enable Debug Mode

**Solution**: Set environment variable for detailed logging.

.. code-block:: bash

   export AVATARIZE_DEBUG=1
   avatarize create image.jpg

### Check Logs

**Solution**: Examine detailed logs for error information.

.. code-block:: python

   import logging
   from avatarize.utils.logging_config import LoggingConfig
   
   # Set up detailed logging
   logger = LoggingConfig.setup_default_logging(level=logging.DEBUG)
   
   # Your code here
   # Check logs for detailed error information

Common Error Messages
---------------------

### "Source image not found"
- Check file path and permissions
- Use absolute paths if relative paths don't work

### "Unsupported image format"
- Verify file is a valid image
- Check supported formats (JPEG, PNG, WebP)

### "Database connection failed"
- Verify connection string
- Check database server status
- Confirm network connectivity

### "Duplicate image skipped"
- This is informational, not an error
- Image was skipped due to duplicate detection

Getting Help
------------

If you're still experiencing issues:

1. **Check Documentation**: Review the :doc:`installation guide <installation>` and :doc:`quick start guide <quick_start>`
2. **Search Issues**: Check existing issues on GitHub
3. **Create Issue**: Provide detailed information including:
   - Error message and stack trace
   - Avatarize version
   - Python version
   - Operating system
   - Steps to reproduce

Example Issue Report:

.. code-block:: text

   Avatarize Version: 0.1.0
   Python Version: 3.14.0
   OS: Ubuntu 22.04
   
   Error:
   Traceback (most recent call last):
     File "...", line ..., in ...
   ValueError: Invalid image file
   
   Steps to Reproduce:
   1. Run: avatarize create problematic.jpg
   2. Error occurs

Remember to include any relevant log output and system information.